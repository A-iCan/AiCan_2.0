#!/usr/bin/env python
"""
MergeProof SaaS CU Module (FastAPI-optional)
===========================================

This module is a *drop-in* coordination unit (CU) to move MergeProof toward a
productionized SaaS **without assuming that FastAPI / SSL are always
available in the runtime**.

CRITICAL INTEGRATION NOTE (Added 2025-11-22):
---------------------------------------------
The harness integration in this module is a TEMPLATE and requires adaptation
to work with the existing MergeProof infrastructure at DevAge/scripts/.

Current Status:
- ✅ Module imports successfully (eprint() fix resolves SSL-less environments)
- ✅ DB schema and worker logic are functional
- ⚠️  Harness command template is EXAMPLE ONLY - does NOT match existing orchestrator
- ❌ Real DevAge/scripts/mergeproof_gate_orchestrator.py outputs TEXT not JSON
- ❌ Real orchestrator uses different CLI args than template shows

To use in production, you MUST either:
1. Create a JSON-outputting wrapper around mergeproof_gate_orchestrator.py, OR
2. Modify run_mergeproof_harness() to parse the text output format

See DevAge/scripts/mergeproof_gate_orchestrator.py for actual interface.

Key properties:

- When FastAPI (and its SSL-dependent stack) is available:
  - Exposes a multi-tenant HTTP API for
    - Tenant onboarding
    - Repository integration registration
    - Triggering MergeProof scans on PRs
    - Listing scan runs and their outcomes
- When FastAPI **is not** available (e.g. sandbox without `ssl`):
  - The import of this module still succeeds.
  - The worker / harness orchestration and DB schema remain usable.
  - The `api` CLI subcommand will fail fast with a clear error message,
    instead of a cryptic `ModuleNotFoundError: ssl`.

In all environments:

- State is persisted in a relational DB via SQLAlchemy (SQLite by default).
- MergeProof evaluation is delegated to an external harness command provided
  via environment.

Usage examples
--------------

Local development (API + worker)::

    # API (requires FastAPI + uvicorn + working SSL stack)
    # NOTE: This harness command is EXAMPLE ONLY - see CRITICAL NOTE above
    MERGEPROOF_HARNESS_CMD='python scripts/mergeproof_gate_orchestrator.py \
        --repo {repo_full_name} --pr {pr_number} --output-json -'
    uvicorn cu_mergeproof_saas:app --reload

    # Worker (does NOT require FastAPI / SSL)
    python cu_mergeproof_saas.py worker --interval 5

CLI entrypoints::

    python cu_mergeproof_saas.py api    # Run HTTP API (if FastAPI is available)
    python cu_mergeproof_saas.py worker # Run pull-queue worker

Self-test snippets (doctest-style)::

    >>> import os
    >>> from cu_mergeproof_saas import run_mergeproof_harness, HarnessResult
    >>> os.environ['MERGEPROOF_HARNESS_CMD'] = 'echo "{\\"ok\\": true}"'
    >>> # Harness should parse simple JSON OK
    >>> res = run_mergeproof_harness('org/repo', 1)
    >>> res.ok
    True
    >>> # Dataclass sanity check
    >>> HarnessResult(ok=True, reason="x", ev_usd=1.0, quality_status="PASSED", raw={}).ok
    True

"""

from __future__ import annotations

import argparse
import enum
import json
import os
import subprocess
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional

# ---------------------------------------------------------------------------
# Utility: stderr logging without relying on print(file=...)
# ---------------------------------------------------------------------------


def eprint(*args: Any) -> None:
    """Write a space-joined message to stderr.

    This avoids using ``print(..., file=sys.stderr)``, which is not supported in
    some constrained execution environments.
    """

    msg = " ".join(str(a) for a in args)
    sys.stderr.write(msg + "\n")


# ---------------------------------------------------------------------------
# FastAPI import (optional, guarded against ssl-less environments)
# ---------------------------------------------------------------------------

FASTAPI_AVAILABLE = False
FASTAPI_IMPORT_ERROR: Optional[BaseException] = None

try:  # pragma: no cover - environment dependent
    from fastapi import Depends, FastAPI, HTTPException, status
    from fastapi.middleware.cors import CORSMiddleware

    FASTAPI_AVAILABLE = True
except Exception as exc:  # noqa: BLE001 - we WANT to catch ssl errors as well
    # In some sandboxes Python is compiled without SSL, which breaks FastAPI's
    # dependency stack (anyio / starlette importing `ssl`). We treat that as a
    # *non-fatal* condition for the worker / orchestration logic.
    FASTAPI_IMPORT_ERROR = exc

    # Lightweight fallbacks so the rest of the module (DB / worker) can run.
    class HTTPException(Exception):  # type: ignore[override]
        def __init__(self, status_code: int, detail: str) -> None:  # noqa: D401 - obvious
            self.status_code = status_code
            self.detail = detail
            super().__init__(f"HTTP {status_code}: {detail}")

    class _StatusCodes:
        HTTP_404_NOT_FOUND = 404
        HTTP_400_BAD_REQUEST = 400
        HTTP_201_CREATED = 201

    status = _StatusCodes()  # type: ignore[assignment]

    def Depends(func: Any) -> Any:  # type: ignore[override]
        # No-op dependency wrapper used only for runtime compatibility when
        # FastAPI isn't present.
        return func

    # `FastAPI` / `CORSMiddleware` are only used when FASTAPI_AVAILABLE is True,
    # so we do not define functional fallbacks here.
    FastAPI = None  # type: ignore[assignment]
    CORSMiddleware = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# SQLAlchemy / Pydantic imports (do not depend on ssl)
# ---------------------------------------------------------------------------

from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker


# ---------------------------------------------------------------------------
# 0. Configuration
# ---------------------------------------------------------------------------


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./mergeproof_saas.db")

# Harness command template must contain "{repo_full_name}" and "{pr_number}".
# It should emit a single JSON object on stdout describing the MergeProof result.
MERGEPROOF_HARNESS_CMD = os.getenv("MERGEPROOF_HARNESS_CMD", "")

if not MERGEPROOF_HARNESS_CMD:
    # Intentionally loud: SaaS without a harness is useless.
    eprint(
        "WARNING: MERGEPROOF_HARNESS_CMD is not set.",
        "/scans/trigger will fail until you configure it.",
    )


engine = create_engine(
    DATABASE_URL,
    future=True,
    echo=False,  # Set to True during debugging
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


# ---------------------------------------------------------------------------
# 1. Domain enums
# ---------------------------------------------------------------------------


class ScanStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# 2. SQLAlchemy models (DB schema)
# ---------------------------------------------------------------------------


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    contact_email = Column(String, nullable=False)
    stripe_customer_id = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)

    repos = relationship("RepoIntegration", back_populates="tenant", cascade="all, delete-orphan")


class RepoIntegration(Base):
    __tablename__ = "repo_integrations"

    id = Column(String, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)

    # GitHub or other VCS metadata
    provider = Column(String, nullable=False, default="github")
    repo_full_name = Column(String, nullable=False, index=True)  # e.g. "org/repo"
    default_branch = Column(String, nullable=False, default="main")
    installation_id = Column(String, nullable=True)  # e.g. GitHub App installation id

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)

    tenant = relationship("Tenant", back_populates="repos")
    scans = relationship("ScanRun", back_populates="repo", cascade="all, delete-orphan")


class ScanRun(Base):
    __tablename__ = "scan_runs"

    id = Column(String, primary_key=True, index=True)
    repo_integration_id = Column(String, ForeignKey("repo_integrations.id"), nullable=False, index=True)

    pr_number = Column(Integer, nullable=False)
    status = Column(SAEnum(ScanStatus), nullable=False, index=True)
    status_reason = Column(Text, nullable=True)

    ev_usd = Column(Float, nullable=True)
    quality_status = Column(String, nullable=True)

    raw_result = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)

    repo = relationship("RepoIntegration", back_populates="scans")


# SQLite: create tables eagerly for MVP. In production, use migrations.
Base.metadata.create_all(bind=engine)


# ---------------------------------------------------------------------------
# 3. Pydantic schemas (API models)
# ---------------------------------------------------------------------------


class TenantCreate(BaseModel):
    name: str = Field(..., min_length=2)
    contact_email: EmailStr


class TenantRead(BaseModel):
    id: str
    name: str
    contact_email: EmailStr
    stripe_customer_id: Optional[str]
    is_active: bool

    class Config:
        orm_mode = True


class RepoCreate(BaseModel):
    tenant_id: str
    provider: str = Field("github", description="SCM provider, default github")
    repo_full_name: str = Field(..., description="e.g. org/repo")
    default_branch: str = Field("main")
    installation_id: Optional[str] = None


class RepoRead(BaseModel):
    id: str
    tenant_id: str
    provider: str
    repo_full_name: str
    default_branch: str
    installation_id: Optional[str]
    is_active: bool

    class Config:
        orm_mode = True


class ScanTriggerRequest(BaseModel):
    repo_integration_id: str
    pr_number: int
    async_mode: bool = False


class ScanRunRead(BaseModel):
    id: str
    repo_integration_id: str
    pr_number: int
    status: ScanStatus
    status_reason: Optional[str]
    ev_usd: Optional[float]
    quality_status: Optional[str]
    raw_result: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class HealthCheck(BaseModel):
    status: str
    time_utc: datetime
    database_ok: bool
    harness_configured: bool
    fastapi_available: bool
    fastapi_import_error: Optional[str]


# ---------------------------------------------------------------------------
# 4. DB session dependency (used by API, but safe without FastAPI)
# ---------------------------------------------------------------------------


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 5. Harness adapter (calls your existing MergeProof implementation)
# ---------------------------------------------------------------------------


@dataclass
class HarnessResult:
    ok: bool
    reason: str
    ev_usd: Optional[float]
    quality_status: Optional[str]
    raw: Dict[str, Any]


def run_mergeproof_harness(repo_full_name: str, pr_number: int) -> HarnessResult:
    """Run the external MergeProof harness (CLI) and parse its JSON output.

    The harness command is configured via MERGEPROOF_HARNESS_CMD and must accept
    placeholders:

    - ``{repo_full_name}``  → e.g. ``"A-iCan/AiCan_2.0"``
    - ``{pr_number}``       → e.g. ``2411``

    Example configuration (bash)::

        export MERGEPROOF_HARNESS_CMD='python scripts/mergeproof_gate_orchestrator.py \\
            --repo {repo_full_name} --pr {pr_number} --output-json -'

    The harness MUST emit a single JSON object to stdout, containing at least::

        {
          "ok": true,
          "reason": "...",
          "ev_usd": 123.45,
          "quality_status": "PASSED"
        }

    Anything else returned will be stored in ``raw_result`` for debugging.
    """

    cmd_template = MERGEPROOF_HARNESS_CMD
    if not cmd_template:
        raise RuntimeError("MERGEPROOF_HARNESS_CMD is not configured.")

    cmd = cmd_template.format(repo_full_name=repo_full_name, pr_number=pr_number)

    completed = subprocess.run(
        cmd,
        shell=True,
        check=False,
        capture_output=True,
        text=True,
    )

    stdout = completed.stdout.strip()
    stderr = completed.stderr.strip()

    if completed.returncode != 0:
        # Hardened: even if JSON is emitted, treat non-zero exit as failure
        reason = f"Harness exit code {completed.returncode}. stderr={stderr!r}"
        raw: Dict[str, Any] = {"stdout": stdout, "stderr": stderr}
        return HarnessResult(ok=False, reason=reason, ev_usd=None, quality_status=None, raw=raw)

    try:
        data = json.loads(stdout or "{}")
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive
        reason = f"Harness output was not valid JSON: {exc}. stdout={stdout!r}"
        raw = {"stdout": stdout, "stderr": stderr}
        return HarnessResult(ok=False, reason=reason, ev_usd=None, quality_status=None, raw=raw)

    ok = bool(data.get("ok", False))
    reason = str(data.get("reason", "no reason provided by harness"))
    ev_usd = data.get("ev_usd")
    quality_status = data.get("quality_status")

    if ev_usd is not None:
        try:
            ev_usd = float(ev_usd)
        except (ValueError, TypeError):  # pragma: no cover - defensive
            ev_usd = None

    return HarnessResult(
        ok=ok,
        reason=reason,
        ev_usd=ev_usd,
        quality_status=str(quality_status) if quality_status is not None else None,
        raw=data,
    )


# ---------------------------------------------------------------------------
# 6. Core CRUD helpers (tenants, repos, scans)
# ---------------------------------------------------------------------------


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_tenant(db: Session, payload: TenantCreate) -> Tenant:
    tenant = Tenant(
        id=str(uuid.uuid4()),
        name=payload.name,
        contact_email=str(payload.contact_email),
        stripe_customer_id=None,
        is_active=True,
        created_at=_utcnow(),
        updated_at=_utcnow(),
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


def get_tenant_or_404(db: Session, tenant_id: str) -> Tenant:
    tenant = db.get(Tenant, tenant_id)
    if tenant is None or not tenant.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return tenant


def create_repo_integration(db: Session, payload: RepoCreate) -> RepoIntegration:
    tenant = get_tenant_or_404(db, payload.tenant_id)
    if not tenant.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tenant inactive")

    repo = RepoIntegration(
        id=str(uuid.uuid4()),
        tenant_id=tenant.id,
        provider=payload.provider,
        repo_full_name=payload.repo_full_name,
        default_branch=payload.default_branch,
        installation_id=payload.installation_id,
        is_active=True,
        created_at=_utcnow(),
        updated_at=_utcnow(),
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)
    return repo


def get_repo_or_404(db: Session, repo_id: str) -> RepoIntegration:
    repo = db.get(RepoIntegration, repo_id)
    if repo is None or not repo.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository integration not found",
        )
    return repo


def create_scan_run(
    db: Session,
    repo: RepoIntegration,
    pr_number: int,
    status: ScanStatus = ScanStatus.QUEUED,
    status_reason: Optional[str] = None,
    ev_usd: Optional[float] = None,
    quality_status: Optional[str] = None,
    raw_result: Optional[Dict[str, Any]] = None,
) -> ScanRun:
    scan = ScanRun(
        id=str(uuid.uuid4()),
        repo_integration_id=repo.id,
        pr_number=pr_number,
        status=status,
        status_reason=status_reason,
        ev_usd=ev_usd,
        quality_status=quality_status,
        raw_result=raw_result,
        created_at=_utcnow(),
        updated_at=_utcnow(),
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


def update_scan_run(
    db: Session,
    scan: ScanRun,
    *,
    status: Optional[ScanStatus] = None,
    status_reason: Optional[str] = None,
    ev_usd: Optional[float] = None,
    quality_status: Optional[str] = None,
    raw_result: Optional[Dict[str, Any]] = None,
) -> ScanRun:
    if status is not None:
        scan.status = status
    if status_reason is not None:
        scan.status_reason = status_reason
    if ev_usd is not None:
        scan.ev_usd = ev_usd
    if quality_status is not None:
        scan.quality_status = quality_status
    if raw_result is not None:
        scan.raw_result = raw_result
    scan.updated_at = _utcnow()
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


# ---------------------------------------------------------------------------
# 7. FastAPI app & routes (defined ONLY if FastAPI is available)
# ---------------------------------------------------------------------------


if FASTAPI_AVAILABLE:
    app = FastAPI(title="MergeProof SaaS", version="0.1.0", docs_url="/docs", redoc_url="/redoc")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # tighten this for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthCheck)
    def healthcheck() -> HealthCheck:  # pragma: no cover - trivial endpoint
        # Minimal liveness / readiness
        db_ok = True
        try:
            with SessionLocal() as db:
                db.execute("SELECT 1")
        except Exception:  # noqa: BLE001 - defensive
            db_ok = False

        return HealthCheck(
            status="ok" if db_ok else "degraded",
            time_utc=_utcnow(),
            database_ok=db_ok,
            harness_configured=bool(MERGEPROOF_HARNESS_CMD),
            fastapi_available=FASTAPI_AVAILABLE,
            fastapi_import_error=None,
        )

    # --- Tenants ------------------------------------------------------------

    @app.post("/tenants", response_model=TenantRead, status_code=status.HTTP_201_CREATED)
    def api_create_tenant(payload: TenantCreate, db: Session = Depends(get_db)) -> Tenant:
        return create_tenant(db, payload)

    @app.get("/tenants/{tenant_id}", response_model=TenantRead)
    def api_get_tenant(tenant_id: str, db: Session = Depends(get_db)) -> Tenant:
        return get_tenant_or_404(db, tenant_id)

    # --- Repo integrations --------------------------------------------------

    @app.post("/repos", response_model=RepoRead, status_code=status.HTTP_201_CREATED)
    def api_create_repo(payload: RepoCreate, db: Session = Depends(get_db)) -> RepoIntegration:
        return create_repo_integration(db, payload)

    @app.get("/repos/{repo_id}", response_model=RepoRead)
    def api_get_repo(repo_id: str, db: Session = Depends(get_db)) -> RepoIntegration:
        return get_repo_or_404(db, repo_id)

    @app.get("/tenants/{tenant_id}/repos", response_model=List[RepoRead])
    def api_list_repos_for_tenant(tenant_id: str, db: Session = Depends(get_db)) -> List[RepoIntegration]:
        tenant = get_tenant_or_404(db, tenant_id)
        return tenant.repos

    # --- Scan runs ----------------------------------------------------------

    @app.post("/scans/trigger", response_model=ScanRunRead, status_code=status.HTTP_201_CREATED)
    def api_trigger_scan(req: ScanTriggerRequest, db: Session = Depends(get_db)) -> ScanRun:
        repo = get_repo_or_404(db, req.repo_integration_id)

        if not repo.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Repository integration is inactive",
            )

        # Create initial queued scan
        scan = create_scan_run(db, repo, pr_number=req.pr_number, status=ScanStatus.QUEUED)

        # For async mode, return queued status immediately; worker will process later.
        if req.async_mode:
            return scan

        # Synchronous execution path (simple but blocking):
        try:
            update_scan_run(db, scan, status=ScanStatus.RUNNING)
            harness_result = run_mergeproof_harness(repo.repo_full_name, req.pr_number)

            final_status = ScanStatus.SUCCEEDED if harness_result.ok else ScanStatus.FAILED
            update_scan_run(
                db,
                scan,
                status=final_status,
                status_reason=harness_result.reason,
                ev_usd=harness_result.ev_usd,
                quality_status=harness_result.quality_status,
                raw_result=harness_result.raw,
            )
        except Exception as exc:  # noqa: BLE001 - defensive
            update_scan_run(
                db,
                scan,
                status=ScanStatus.FAILED,
                status_reason=f"Harness invocation error: {exc}",
            )

        return scan

    @app.get("/scans/{scan_id}", response_model=ScanRunRead)
    def api_get_scan(scan_id: str, db: Session = Depends(get_db)) -> ScanRun:
        scan = db.get(ScanRun, scan_id)
        if scan is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan run not found")
        return scan

    @app.get("/repos/{repo_id}/scans", response_model=List[ScanRunRead])
    def api_list_scans_for_repo(repo_id: str, db: Session = Depends(get_db)) -> List[ScanRun]:
        repo = get_repo_or_404(db, repo_id)
        return repo.scans

else:
    # When FastAPI is not available we still expose a *logical* health status
    # via a helper, so tests / diagnostics can query readiness without HTTP.
    def healthcheck_offline() -> HealthCheck:
        db_ok = True
        try:
            with SessionLocal() as db:
                db.execute("SELECT 1")
        except Exception:  # noqa: BLE001 - defensive
            db_ok = False

        return HealthCheck(
            status="ok" if db_ok else "degraded",
            time_utc=_utcnow(),
            database_ok=db_ok,
            harness_configured=bool(MERGEPROOF_HARNESS_CMD),
            fastapi_available=False,
            fastapi_import_error=str(FASTAPI_IMPORT_ERROR) if FASTAPI_IMPORT_ERROR else None,
        )

    app = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# 8. Minimal worker (pull-queue style for async scans)
# ---------------------------------------------------------------------------


def worker_process_one(db: Session) -> Optional[ScanRun]:
    """Pick one queued scan and process it.

    This is intentionally simple: a real system would use a proper queue
    (Celery, Redis, SQS, etc.). This keeps the CU portable and drop-in.
    """

    scan = (
        db.query(ScanRun)
        .filter(ScanRun.status == ScanStatus.QUEUED)
        .order_by(ScanRun.created_at.asc())
        .first()
    )
    if scan is None:
        return None

    repo = scan.repo
    update_scan_run(db, scan, status=ScanStatus.RUNNING)

    try:
        result = run_mergeproof_harness(repo.repo_full_name, scan.pr_number)
        final_status = ScanStatus.SUCCEEDED if result.ok else ScanStatus.FAILED
        update_scan_run(
            db,
            scan,
            status=final_status,
            status_reason=result.reason,
            ev_usd=result.ev_usd,
            quality_status=result.quality_status,
            raw_result=result.raw,
        )
    except Exception as exc:  # noqa: BLE001 - defensive
        update_scan_run(
            db,
            scan,
            status=ScanStatus.FAILED,
            status_reason=f"Worker error: {exc}",
        )

    return scan


def run_worker_loop(interval_seconds: int = 5) -> None:
    import time

    eprint("MergeProof worker starting...")
    while True:
        with SessionLocal() as db:
            processed = worker_process_one(db)
        if processed is None:
            time.sleep(interval_seconds)
        # If there was work, loop again immediately to drain queue faster.


# ---------------------------------------------------------------------------
# 9. CLI entrypoints (api / worker)
# ---------------------------------------------------------------------------


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="MergeProof SaaS CU entrypoint")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_api = sub.add_parser("api", help="Run FastAPI app with uvicorn (if available)")
    p_api.add_argument("--host", default="0.0.0.0")
    p_api.add_argument("--port", type=int, default=8000)

    p_worker = sub.add_parser("worker", help="Run simple pull-queue worker")
    p_worker.add_argument("--interval", type=int, default=5)

    args = parser.parse_args(argv)

    if args.cmd == "api":
        if not FASTAPI_AVAILABLE:
            msg = (
                "FastAPI stack is not available in this environment. "
                "Import error was: "
                f"{FASTAPI_IMPORT_ERROR!r}. "
                "You can still run the worker: `python cu_mergeproof_saas.py worker`."
            )
            eprint(msg)
            return 1

        # Lazy import to avoid uvicorn being mandatory in pure-library contexts.
        try:  # pragma: no cover - environment dependent
            import uvicorn
        except Exception as exc:  # noqa: BLE001
            eprint(f"Failed to import uvicorn: {exc!r}")
            return 1

        uvicorn.run("cu_mergeproof_saas:app", host=args.host, port=args.port, reload=False)
        return 0

    if args.cmd == "worker":
        run_worker_loop(interval_seconds=args.interval)
        return 0

    parser.error(f"Unknown command: {args.cmd}")
    return 1


if __name__ == "__main__":  # pragma: no cover - CLI path
    raise SystemExit(main())
