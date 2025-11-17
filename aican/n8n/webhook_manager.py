"""
N8N Webhook Management

Centralized webhook URL management and request handling.
"""

import logging
import os
from typing import Any, Dict, Optional
import requests


logger = logging.getLogger(__name__)


class WebhookManager:
    """
    Centralized webhook management for N8N integrations.

    Features:
    - URL management from environment variables
    - Request retry logic
    - Response validation
    - Error handling

    Industry Pattern:
    - Zapier: Webhook-based automation
    - Make.com: HTTP request nodes
    - N8N: Webhook triggers
    """

    TIMEOUT_SECONDS = 30

    def __init__(self):
        """Initialize webhook manager."""
        self.webhooks: Dict[str, str] = {}
        self._load_webhooks_from_env()

    def _load_webhooks_from_env(self):
        """Load webhook URLs from environment variables."""
        # Standard webhook prefixes
        for key, value in os.environ.items():
            if key.startswith("N8N_") and key.endswith("_WEBHOOK_URL"):
                webhook_name = key[4:-12].lower()  # Remove N8N_ and _WEBHOOK_URL
                self.webhooks[webhook_name] = value
                logger.debug(f"Loaded webhook: {webhook_name}")

    def post(
        self,
        webhook_name: str,
        payload: Dict[str, Any],
        timeout: Optional[int] = None,
        retries: int = 2
    ) -> Dict[str, Any]:
        """
        Post data to N8N webhook.

        Args:
            webhook_name: Webhook identifier (e.g., "facebook", "instagram")
            payload: JSON payload to send
            timeout: Request timeout in seconds (default: 30)
            retries: Number of retry attempts (default: 2)

        Returns:
            Response JSON

        Raises:
            ValueError: If webhook not found
            requests.RequestException: If request fails after retries

        Example:
            >>> manager = WebhookManager()
            >>> result = manager.post("facebook", {"message": "Hello"})
        """
        if webhook_name not in self.webhooks:
            raise ValueError(
                f"Webhook '{webhook_name}' not found. "
                f"Available: {list(self.webhooks.keys())}"
            )

        url = self.webhooks[webhook_name]
        timeout = timeout or self.TIMEOUT_SECONDS

        last_exception = None
        for attempt in range(retries + 1):
            try:
                response = requests.post(
                    url,
                    json=payload,
                    timeout=timeout,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()

                logger.info(f"Webhook {webhook_name} succeeded (attempt {attempt + 1})")
                return response.json()

            except requests.RequestException as e:
                last_exception = e
                logger.warning(
                    f"Webhook {webhook_name} failed (attempt {attempt + 1}/{retries + 1}): {e}"
                )
                if attempt < retries:
                    # Simple retry without backoff for now
                    continue

        # All retries failed
        logger.error(f"Webhook {webhook_name} failed after {retries + 1} attempts")
        raise last_exception

    def register_webhook(self, name: str, url: str):
        """
        Register a webhook URL programmatically.

        Args:
            name: Webhook identifier
            url: Webhook URL

        Example:
            >>> manager = WebhookManager()
            >>> manager.register_webhook("custom", "https://n8n.example.com/webhook/custom")
        """
        self.webhooks[name] = url
        logger.info(f"Registered webhook: {name}")

    def list_webhooks(self) -> Dict[str, str]:
        """
        List all registered webhooks.

        Returns:
            Dict of {name: url}
        """
        return self.webhooks.copy()


# Singleton instance
_webhook_manager_instance: Optional[WebhookManager] = None


def get_webhook_manager() -> WebhookManager:
    """
    Get singleton webhook manager instance.

    Returns:
        WebhookManager instance
    """
    global _webhook_manager_instance
    if _webhook_manager_instance is None:
        _webhook_manager_instance = WebhookManager()
    return _webhook_manager_instance
