#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import time
from typing import Any, Dict


def serialize(obj: Any) -> Any:
	try:
		return json.loads(json.dumps(obj, default=str))
	except Exception:
		# best-effort attribute snapshot
		data: Dict[str, Any] = {}
		for name in dir(obj):
			if name.startswith("_"):
				continue
			try:
				val = getattr(obj, name)
				if callable(val):
					continue
				data[name] = val
			except Exception:
				pass
		return data


def run_fb_ig(dry_run: bool = True) -> Dict[str, Any]:
	from aican.agents.social.facebook_agent import FacebookAgent, SocialPost, SocialChannel
	from aican.agents.social.instagram_agent import InstagramAgent, SocialPost as IGPost, SocialChannel as IGChannel

	fb = FacebookAgent(dry_run=dry_run)
	ig = InstagramAgent(dry_run=dry_run)

	fb_post = SocialPost(campaign_id="H64-PROBE", channel=SocialChannel.FACEBOOK_PAGE, caption="probe")
	ig_post = IGPost(campaign_id="H65-PROBE", channel=IGChannel.INSTAGRAM_BUSINESS, caption="probe")

	t0 = time.time()
	fb_res = fb.publish(fb_post)
	t1 = time.time()
	ig_res = ig.publish(ig_post)
	t2 = time.time()

	return {
		"fb": {"result": serialize(fb_res), "latency_ms": int((t1 - t0) * 1000)},
		"ig": {"result": serialize(ig_res), "latency_ms": int((t2 - t1) * 1000)},
	}


def run_truth_probe() -> Dict[str, Any]:
	# Lightweight import checks
	from aican.domain.models import LeadRecord, OpportunityRecord  # type: ignore
	from aican.monetization.offer_slots import OfferSlotEngine  # type: ignore
	_ = LeadRecord  # type: ignore
	_ = OpportunityRecord  # type: ignore
	_ = OfferSlotEngine  # type: ignore
	return {"imports_ok": True}


def main() -> None:
	report: Dict[str, Any] = {"env": {}, "checks": {}}
	report["env"]["N8N_SOCIAL_WEBHOOK"] = os.environ.get("N8N_SOCIAL_WEBHOOK")
	report["checks"]["truth"] = run_truth_probe()
	report["checks"]["agents_dry_run"] = run_fb_ig(dry_run=True)
	print(json.dumps(report, indent=2))


if __name__ == "__main__":
	main()


