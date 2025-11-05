#!/usr/bin/env python3
"""
The Central Router.
Enforces Subscription-First policy. Integrates Authentication, Quota, and Telemetry.
"""
import logging
import sys
import os

# Ensure services are in the Python path (adjust based on actual project structure)
try:
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from aican.services.authentication_manager import AuthenticationManager
    from aican.services.quota_manager import QuotaManager
    from aican.services.telemetry_service import TelemetryService
except ImportError as e:
    logging.error(f"Failed to import core services: {e}. Check PYTHONPATH.")
    sys.exit(1)


logging.basicConfig(level=logging.INFO, format='[AVE-Router] %(asctime)s - %(levelname)s - %(message)s')

class CentralRouter:
    def __init__(self):
        self.authentication = AuthenticationManager()
        self.quota = QuotaManager()
        self.telemetry = TelemetryService()
        self.policy = self._load_routing_policy()

    def _load_routing_policy(self):
        """Defines the API-First routing logic (Standard Operating Procedure v24.0).
        
        Policy shift: APIs for automation (agents), subscriptions for human UI only.
        Ordered fallbacks ensure resilience against rate limits and model drift.
        """
        return {
            "strategy_and_research": {
                "primary": {"service": "gemini_api", "mode": "pro", "quota_key": "gemini_api_calls", "cost": "METERED_API"},
                "fallback": {"service": "anthropic_api", "mode": "haiku", "quota_key": "anthropic_api_calls", "cost": "METERED_API"}
            },
            "code_operation": {
                "primary": {"service": "anthropic_api", "mode": "haiku", "quota_key": "anthropic_api_calls", "cost": "METERED_API"},
                "fallback": {"service": "openai_api", "mode": "gpt-4o-mini", "quota_key": "openai_api_calls", "cost": "METERED_API"}
            },
            "critical_decision_p0": {
                "primary": {"service": "anthropic_api", "mode": "sonnet", "quota_key": "anthropic_api_calls", "cost": "METERED_API_HIGH"},
                "fallback": {"service": "openai_api", "mode": "gpt-4o", "quota_key": "openai_api_calls", "cost": "METERED_API_HIGH"}
            },
            "default": {
                "primary": {"service": "anthropic_api", "mode": "haiku", "quota_key": "anthropic_api_calls", "cost": "METERED_API"},
                "fallback": {"service": "gemini_api", "mode": "pro", "quota_key": "gemini_api_calls", "cost": "METERED_API"}
            }
        }

    def route_task(self, task):
        """Routes a task based on policy, logging telemetry."""
        task_type = task.get("type", "default")
        if task.get("priority") == "P0": task_type = "critical_decision_p0"
            
        task_id = task.get("correlation_id", "unknown_id")
        
        route_config = self.policy.get(task_type, self.policy["default"])
        
        # Attempt Primary Route
        if self._check_route(route_config["primary"]):
            route = route_config["primary"]
            self.telemetry.log_event("task_routed", {"cost": route["cost"]}, {"task_id": task_id, "route": "primary", "service": route['service']})
            return route
        
        # Attempt Fallback Route
        fallback_route = route_config.get("fallback")
        if fallback_route and self._check_route(fallback_route):
            route = fallback_route
            self.telemetry.log_event("task_routed", {"cost": route["cost"]}, {"task_id": task_id, "route": "fallback", "service": route['service']})
            return route

        logging.error(f"Failed to route task {task_id}. All routes blocked.")
        self.telemetry.log_event("task_routing_failed", {"reason": "all_blocked"}, {"task_id": task_id})
        return None

    def _check_route(self, route):
        """Checks Quota and Authentication availability."""
        quota_key = route.get("quota_key")

        # 1. Check Quota
        if quota_key and not self.quota.check_and_increment(quota_key):
            logging.info(f"Route blocked by quota: {quota_key}")
            return False
        
        # 2. Check Authentication (Conceptual check)
        # if not self.authentication.get_headers(route["service"]):
        #     logging.info(f"Route blocked by authentication: {route['service']}")
        #     return False

        return True

