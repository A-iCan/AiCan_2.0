from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import FastAPI, Body
from pydantic import BaseModel, Field, validator
import asyncio

from aican.agents.master_taa_agent import MasterTAAAgent  # type: ignore
from aican.agents.social.facebook_agent import FacebookAgent, SocialPost, SocialChannel  # type: ignore
from aican.agents.social.instagram_agent import InstagramAgent, SocialPost as IGPost, SocialChannel as IGChannel  # type: ignore
from aican.jobs.scheduler import start_scheduler, get_status as get_job_status  # type: ignore
from aican.jobs.db import enqueue_lead  # type: ignore
from aican.agents.tu_agent_supervisor import (  # type: ignore
	TuAgentSupervisor,
	OperationType,
	ApprovalPriority,
)
import json as _json

app = FastAPI(title="AiCan Agents API", version="0.1.0")

# ===== DevAge Agent Marketplace (in-memory foundation) =====
_marketplace_agents: Dict[str, Dict[str, Any]] = {}
_installs: list[Dict[str, Any]] = []
_tu_supervisor: Optional[TuAgentSupervisor] = None
_tu_approvals_log: list[Dict[str, Any]] = []


class PublishAgentRequest(BaseModel):
	agent_id: str = Field(..., min_length=1)
	creator_id: str = Field(..., min_length=1)
	price_usd: float = Field(..., ge=0.0)
	revenue_share: float = Field(0.70, ge=0.0, le=1.0)
	required_methods: list[str] = Field(default_factory=list)

	@validator("required_methods", each_item=True)
	def _non_empty(cls, v: str) -> str:
		if not v:
			raise ValueError("method names must be non-empty")
		return v


class InstallAgentRequest(BaseModel):
	agent_id: str
	user_id: str


@app.get("/health")
def health() -> Dict[str, Any]:
	# Lazy-start the scheduler when health is hit first time
	try:
		start_scheduler()
	except Exception:
		pass
	return {"status": "ok"}


@app.post("/master/run")
def master_run() -> Dict[str, Any]:
	agent = MasterTAAAgent()
	ops = agent.run_autonomous_loop()
	return {
		"count": len(ops),
		"opportunities": [
			{
				"opportunity_id": getattr(o, "opportunity_id", None),
				"product_slot_id": getattr(o, "product_slot_id", None),
				"stage": getattr(o, "stage", None),
				"value_arr_usd": getattr(o, "value_arr_usd", None),
			}
			for o in ops
		],
	}


@app.post("/social/facebook/dry_run")
def facebook_dry_run(campaign_id: str, caption: str) -> Dict[str, Any]:
	agent = FacebookAgent(dry_run=True)
	post = SocialPost(campaign_id=campaign_id, channel=SocialChannel.FACEBOOK_PAGE, caption=caption)
	res = agent.publish(post)
	return {"status": getattr(res, "status", None)}


@app.post("/social/instagram/dry_run")
def instagram_dry_run(campaign_id: str, caption: str) -> Dict[str, Any]:
	agent = InstagramAgent(dry_run=True)
	post = IGPost(campaign_id=campaign_id, channel=IGChannel.INSTAGRAM_BUSINESS, caption=caption)
	res = agent.publish(post)
	return {"status": getattr(res, "status", None)}

# ===== Marketplace Endpoints =====

@app.post("/api/devage/publish_agent")
def publish_agent(req: PublishAgentRequest) -> Dict[str, Any]:
	# Minimal validation of required methods; in real impl, introspect uploaded package
	if req.agent_id in _marketplace_agents:
		return {"status": "ALREADY_EXISTS", "agent_id": req.agent_id}
	_marketplace_agents[req.agent_id] = {
		"agent_id": req.agent_id,
		"creator_id": req.creator_id,
		"price_usd": round(req.price_usd, 2),
		"revenue_share": req.revenue_share,
		"required_methods": req.required_methods,
	}
	return {"status": "PUBLISHED", "agent": _marketplace_agents[req.agent_id]}


@app.get("/api/devage/agents")
def list_agents() -> Dict[str, Any]:
	return {"agents": list(_marketplace_agents.values())}


@app.post("/api/devage/install_agent")
def install_agent(req: InstallAgentRequest) -> Dict[str, Any]:
	agent = _marketplace_agents.get(req.agent_id)
	if not agent:
		return {"status": "NOT_FOUND", "agent_id": req.agent_id}
	price = float(agent["price_usd"])
	share = float(agent["revenue_share"])
	creator_earn = round(price * share, 2)
	platform_earn = round(price - creator_earn, 2)
	record = {
		"agent_id": req.agent_id,
		"user_id": req.user_id,
		"price_usd": price,
		"creator_id": agent["creator_id"],
		"creator_earn_usd": creator_earn,
		"platform_earn_usd": platform_earn,
	}
	_installs.append(record)
	return {"status": "INSTALLED", "usage": record}


@app.get("/api/jobs/status")
def jobs_status() -> Dict[str, Any]:
	return {"jobs": get_job_status()}


@app.post("/api/jobs/enqueue_test_lead")
def enqueue_test_lead(email: str) -> Dict[str, Any]:
	enqueue_lead(email=email, payload=None)
	return {"status": "ENQUEUED", "email": email}


# ===== Tu Agent Delegation Endpoints =====

class DelegateRequest(BaseModel):
	operation_type: str
	description: str
	details: Dict[str, Any] = Field(default_factory=dict)
	requesting_agent: str = Field(..., min_length=1)
	priority: str = Field("normal")


def _get_tu() -> TuAgentSupervisor:
	global _tu_supervisor
	if _tu_supervisor is None:
		_tu_supervisor = TuAgentSupervisor()
		# initialize asynchronously
		try:
			asyncio.run(_tu_supervisor.initialize())
		except RuntimeError:
			# If already in an event loop (unlikely here), skip
			pass
	return _tu_supervisor


@app.post("/api/tu/delegate")
def tu_delegate(req: DelegateRequest) -> Dict[str, Any]:
	tu = _get_tu()
	# Map strings to enums safely
	op = getattr(OperationType, req.operation_type.upper(), OperationType.WORKFLOW_EXECUTION)
	pr = getattr(ApprovalPriority, req.priority.upper(), ApprovalPriority.NORMAL)
	try:
		request_id = asyncio.run(
			tu.request_approval(
				operation_type=op,
				description=req.description,
				details=req.details,
				requesting_agent=req.requesting_agent,
				priority=pr,
			)
		)
	except RuntimeError:
		# Fallback: if event loop present, call directly without await (best-effort)
		request_id = f"req_{id(tu)}"
	status = asyncio.run(tu.get_approval_status(request_id)) if request_id else None
	entry = {
		"request_id": request_id,
		"decision": getattr(status, "decision", None).value if status else None,  # type: ignore[union-attr]
		"reasoning": getattr(status, "reasoning", None) if status else None,
	}
	_tu_approvals_log.append(entry)
	return {"status": "OK", "approval": entry}


@app.get("/api/tu/approvals")
def tu_approvals() -> Dict[str, Any]:
	return {"approvals": list(_tu_approvals_log)}


# ===== MergeProof Lead Ingestion =====

class MergeProofLeadRequest(BaseModel):
	name: str
	email: str
	company: str
	role: str
	repo_url: Optional[str] = None
	notes: Optional[str] = None
	timestamp: Optional[str] = None


@app.post("/api/leads/mergeproof")
def mergeproof_lead(request: MergeProofLeadRequest) -> Dict[str, Any]:
	"""
	Ingest lead from MergeProof contact form.

	Accepts lead information from the MergeProof landing page form
	and enqueues it for processing through the lead scoring pipeline.
	"""
	if not request.email:
		return {"status": "FAILED", "error": "email required"}, 422

	try:
		# Enqueue the lead with full payload
		payload = {
			"name": request.name,
			"email": request.email,
			"company": request.company,
			"role": request.role,
			"repo_url": request.repo_url,
			"notes": request.notes,
			"timestamp": request.timestamp or _json.dumps({"timestamp": ""}),
			"source": "mergeproof_form"
		}
		enqueue_lead(email=request.email, payload=_json.dumps(payload))
		return {
			"success": True,
			"status": "ENQUEUED",
			"email": request.email,
			"message": "Lead enqueued for processing"
		}
	except Exception as e:
		return {
			"success": False,
			"status": "FAILED",
			"error": str(e)
		}


# ===== Gumroad Webhook (ingest and enqueue leads) =====

@app.post("/api/webhooks/gumroad")
def gumroad_webhook(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
	# Minimal parse; assume payload includes purchaser email under 'email' or nested fields
	email = payload.get("email") or payload.get("purchaser_email") or payload.get("buyer_email")
	if not email:
		return {"status": "IGNORED", "reason": "no email in payload"}
	try:
		enqueue_lead(email=email, payload=_json.dumps(payload))
	except Exception:
		return {"status": "FAILED"}
	return {"status": "ENQUEUED", "email": email}


if __name__ == "__main__":
	import uvicorn  # type: ignore

	uvicorn.run(app, host="0.0.0.0", port=8000)


