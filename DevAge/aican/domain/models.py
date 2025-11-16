from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, replace, field, asdict
from datetime import datetime
from typing import Dict, List, Optional, Any

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(email: str) -> None:
	if not _EMAIL_RE.match(email or ""):
		raise ValueError(f"Invalid email: {email!r}")


def _now_iso() -> str:
	return datetime.utcnow().isoformat()


@dataclass(frozen=True)
class LeadRecord:
	"""
	Canonical, immutable lead record.
	"""
	id: str
	email: str
	name: Optional[str] = None
	source: Optional[str] = None
	tags: List[str] = field(default_factory=list)
	metadata: Dict[str, Any] = field(default_factory=dict)
	created_at: str = field(default_factory=_now_iso)

	def __post_init__(self) -> None:
		_validate_email(self.email)
		if not self.id:
			raise ValueError("LeadRecord.id must be non-empty")

	def with_tag(self, tag: str) -> "LeadRecord":
		tag_list = list(self.tags)
		if tag not in tag_list:
			tag_list.append(tag)
		return replace(self, tags=tag_list)

	def with_metadata(self, key: str, value: Any) -> "LeadRecord":
		new_meta = dict(self.metadata)
		new_meta[key] = value
		return replace(self, metadata=new_meta)

	def serialize(self) -> Dict[str, Any]:
		return asdict(self)


@dataclass(frozen=True)
class OpportunityRecord:
	"""
	Sales opportunity tracking with simple stage management.
	"""
	id: str
	lead_id: str
	stage: str
	product_sku: Optional[str] = None
	probability: float = 0.0
	notes: List[Dict[str, Any]] = field(default_factory=list)
	created_at: str = field(default_factory=_now_iso)
	updated_at: Optional[str] = None
	closed_at: Optional[str] = None

	_VALID_STAGES = {
		"new",
		"qualified",
		"proposal",
		"negotiation",
		"closed_won",
		"closed_lost",
	}

	def __post_init__(self) -> None:
		if not self.id:
			raise ValueError("OpportunityRecord.id must be non-empty")
		if not self.lead_id:
			raise ValueError("OpportunityRecord.lead_id must be non-empty")
		if self.stage not in self._VALID_STAGES:
			raise ValueError(f"Invalid stage: {self.stage!r}")
		if not (0.0 <= float(self.probability) <= 1.0):
			raise ValueError("probability must be between 0.0 and 1.0")
		if self.stage.startswith("closed") and not self.closed_at:
			# auto-close timestamp if closed but not set
			object.__setattr__(self, "closed_at", _now_iso())

	def advance_stage(self, new_stage: str, *, probability: Optional[float] = None) -> "OpportunityRecord":
		if new_stage not in self._VALID_STAGES:
			raise ValueError(f"Invalid stage: {new_stage!r}")
		new_closed = self.closed_at
		if new_stage.startswith("closed"):
			new_closed = _now_iso()
		return replace(
			self,
			stage=new_stage,
			probability=float(self.probability if probability is None else probability),
			updated_at=_now_iso(),
			closed_at=new_closed,
		)

	def add_note(self, text: str) -> "OpportunityRecord":
		note_list = list(self.notes)
		note_list.append({"timestamp": _now_iso(), "text": text})
		return replace(self, notes=note_list, updated_at=_now_iso())

	def serialize(self) -> Dict[str, Any]:
		return asdict(self)


def new_lead(email: str, *, name: Optional[str] = None, source: Optional[str] = None, tags: Optional[List[str]] = None, metadata: Optional[Dict[str, Any]] = None) -> LeadRecord:
	_validate_email(email)
	return LeadRecord(
		id=str(uuid.uuid4()),
		email=email,
		name=name,
		source=source,
		tags=list(tags or []),
		metadata=dict(metadata or {}),
	)


def new_opportunity(lead_id: str, *, stage: str = "new", product_sku: Optional[str] = None, probability: float = 0.0) -> OpportunityRecord:
	return OpportunityRecord(
		id=str(uuid.uuid4()),
		lead_id=lead_id,
		stage=stage,
		product_sku=product_sku,
		probability=float(probability),
	)


