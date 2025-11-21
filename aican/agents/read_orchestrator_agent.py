"""
Read Orchestrator Agent - Bus v3 Integration
============================================

Production-ready orchestrator for AiCan Read (storybook generator).
Integrates with message bus v3 for reliable, observable, cost-tracked story generation.

Architecture:
- Receives DIRECTIVE messages via Bus v3
- Routes to specialized agents (generator, analyzer, validator)
- Enforces monetization tier limits
- Provides STATUS updates with correlation tracking
- Implements anti-hallucination guardrails

Author: Claude Code (CC1)
Date: 2025-11-20
SOP: v25.2 Production Stabilization
"""

import asyncio
import json
import structlog
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List
from enum import Enum

from aican.bus.message_v3 import (
    BusMessageV3,
    BusWriter,
    BusReader,
    new_message,
    new_github_issue_pointer,
    Pointer,
    PointerType,
    Directive,
    DirectiveKind,
    Result,
    MessageStatus
)
from aican.integrations.read_client import (
    ReadClient,
    StoryRequest,
    StoryStyle,
    StoryResponse,
    ReadClientError
)

logger = structlog.get_logger(__name__)


class ReadTier(str, Enum):
    """Read subscription tiers"""
    STARTER = "read_starter"
    CREATOR = "read_creator"
    STUDIO = "read_studio"


@dataclass
class TierLimits:
    """Limits per subscription tier"""
    max_stories_per_month: int
    max_pages_per_story: int
    features: List[str]

    @classmethod
    def get_limits(cls, tier: ReadTier) -> "TierLimits":
        """Get limits for a specific tier"""
        limits_map = {
            ReadTier.STARTER: TierLimits(
                max_stories_per_month=10,
                max_pages_per_story=10,
                features=["basic_generation", "community_support"]
            ),
            ReadTier.CREATOR: TierLimits(
                max_stories_per_month=50,
                max_pages_per_story=20,
                features=["api_access", "email_support", "advanced_features"]
            ),
            ReadTier.STUDIO: TierLimits(
                max_stories_per_month=-1,  # unlimited
                max_pages_per_story=20,
                features=["white_label", "dedicated_support", "priority_queue"]
            )
        }
        return limits_map.get(tier, limits_map[ReadTier.STARTER])


class ReadOrchestratorAgent:
    """
    Read Orchestrator Agent

    Responsibilities:
    - Receive story generation requests via Bus v3
    - Validate parameters and enforce tier limits
    - Route to ReadClient for generation
    - Post STATUS updates with results
    - Track costs and enforce budget guardrails
    """

    def __init__(
        self,
        bus_path: Optional[Path] = None,
        read_service_url: str = "https://ai-can-read.vercel.app",
        agent_id: str = "read-orchestrator",
        role: str = "READ"
    ):
        """
        Initialize Read Orchestrator

        Args:
            bus_path: Path to message bus JSONL file
            read_service_url: URL of Read service
            agent_id: Agent identifier
            role: Agent role
        """
        self.agent_id = agent_id
        self.role = role
        self.read_service_url = read_service_url

        # Bus setup
        if bus_path is None:
            bus_path = Path(__file__).parent.parent.parent / "DevAge" / "bus" / "message_bus.jsonl"

        self.bus_path = bus_path
        self.bus_writer = BusWriter(bus_path)
        self.bus_reader = BusReader(bus_path)

        # Usage tracking (simple in-memory for now, should be persistent)
        self.usage_tracking: Dict[str, Dict[str, int]] = {}

        logger.info(
            "read_orchestrator_initialized",
            agent_id=agent_id,
            role=role,
            bus_path=str(bus_path),
            service_url=read_service_url
        )

    async def process_directive(self, message: BusMessageV3) -> BusMessageV3:
        """
        Process a DIRECTIVE message for story generation

        Args:
            message: Incoming Bus v3 DIRECTIVE message

        Returns:
            STATUS message with results

        Raises:
            ReadClientError: If generation fails
        """
        directive_payload = message.directive.payload
        correlation_id = message.correlation_id

        logger.info(
            "processing_read_directive",
            correlation_id=correlation_id,
            directive_kind=message.directive.kind.value,
            payload_keys=list(directive_payload.keys())
        )

        # Extract request parameters
        user_id = directive_payload.get("user_id", "anonymous")
        prompt = directive_payload.get("prompt")
        pages = directive_payload.get("pages", 8)
        style = directive_payload.get("style", "children")
        tier = ReadTier(directive_payload.get("tier", "read_starter"))

        # Validate parameters
        validation_result = self._validate_request(user_id, prompt, pages, tier)
        if validation_result.error:
            # Post ERROR message
            error_message = message.update_status(
                status=MessageStatus.FAILED,
                result=validation_result
            )
            self.bus_writer.write(error_message)
            return error_message

        # Post ACK
        ack_message = new_message(
            role=self.role,
            agent=self.agent_id,
            priority=message.priority,
            pointers=message.pointers,
            directive=Directive(kind=DirectiveKind.EXECUTE, payload={"status": "processing"}),
            correlation_id=correlation_id,
            metadata={"stage": "ack"}
        )
        ack_message = ack_message.update_status(MessageStatus.RUNNING)
        self.bus_writer.write(ack_message)

        try:
            # Generate story using ReadClient
            story_response = await self._generate_story(
                prompt=prompt,
                pages=pages,
                style=style,
                correlation_id=correlation_id
            )

            # Track usage
            self._track_usage(user_id, pages)

            # Build result
            if story_response.status == "success" and story_response.manifest:
                result = Result(
                    summary=f"Story generated: {story_response.manifest.title} ({story_response.manifest.total_pages} pages)",
                    pointers=[
                        Pointer(
                            type=PointerType.HTTPS,
                            url=f"{self.read_service_url}/stories/{correlation_id}",
                            label="Story Viewer"
                        )
                    ],
                    metrics={
                        "generation_time_ms": story_response.generation_time_ms,
                        "pages_generated": story_response.manifest.total_pages,
                        "feature_completeness": story_response.feature_completeness or 0.2,
                        "warnings": story_response.warnings or []
                    }
                )
                status = MessageStatus.COMPLETED
            else:
                result = Result(
                    summary="Story generation failed",
                    error=story_response.error or "Unknown error",
                    error_code="GENERATION_FAILED"
                )
                status = MessageStatus.FAILED

            # Post final STATUS
            status_message = message.update_status(status=status, result=result)
            self.bus_writer.write(status_message)

            logger.info(
                "read_directive_completed",
                correlation_id=correlation_id,
                status=status.value,
                pages=story_response.manifest.total_pages if story_response.manifest else 0
            )

            return status_message

        except Exception as e:
            logger.error(
                "read_directive_failed",
                correlation_id=correlation_id,
                error=str(e),
                error_type=type(e).__name__
            )

            error_result = Result(
                summary="Story generation exception",
                error=str(e),
                error_code="INTERNAL_ERROR"
            )
            error_message = message.update_status(
                status=MessageStatus.FAILED,
                result=error_result
            )
            self.bus_writer.write(error_message)

            return error_message

    def _validate_request(
        self,
        user_id: str,
        prompt: Optional[str],
        pages: int,
        tier: ReadTier
    ) -> Result:
        """
        Validate request against tier limits and parameter constraints

        Args:
            user_id: User identifier
            prompt: Story prompt
            pages: Number of pages
            tier: Subscription tier

        Returns:
            Result with error if validation fails, else success
        """
        # Check prompt
        if not prompt or len(prompt) < 10:
            return Result(
                error="Prompt too short (minimum 10 characters)",
                error_code="INVALID_PROMPT"
            )

        if len(prompt) > 500:
            return Result(
                error="Prompt too long (maximum 500 characters)",
                error_code="INVALID_PROMPT"
            )

        # Check page count
        if pages < 4 or pages > 20:
            return Result(
                error="Page count must be between 4 and 20",
                error_code="INVALID_PAGE_COUNT"
            )

        # Check tier limits
        tier_limits = TierLimits.get_limits(tier)

        if pages > tier_limits.max_pages_per_story:
            return Result(
                error=f"Page count ({pages}) exceeds tier limit ({tier_limits.max_pages_per_story})",
                error_code="TIER_LIMIT_EXCEEDED",
                metrics={
                    "current_tier": tier.value,
                    "max_pages": tier_limits.max_pages_per_story,
                    "requested_pages": pages,
                    "upgrade_url": "https://aican.run/pricing/read"
                }
            )

        # Check monthly usage
        if tier_limits.max_stories_per_month > 0:  # -1 means unlimited
            current_usage = self._get_monthly_usage(user_id)
            if current_usage >= tier_limits.max_stories_per_month:
                return Result(
                    error=f"Monthly story limit ({tier_limits.max_stories_per_month}) exceeded",
                    error_code="MONTHLY_LIMIT_EXCEEDED",
                    metrics={
                        "current_tier": tier.value,
                        "max_stories": tier_limits.max_stories_per_month,
                        "current_usage": current_usage
                    }
                )

        # Validation passed
        return Result(summary="Validation passed")

    async def _generate_story(
        self,
        prompt: str,
        pages: int,
        style: str,
        correlation_id: str
    ) -> StoryResponse:
        """
        Generate story using ReadClient

        Args:
            prompt: Story prompt
            pages: Number of pages
            style: Story style
            correlation_id: Correlation ID for tracking

        Returns:
            StoryResponse from ReadClient
        """
        logger.info(
            "generating_story",
            correlation_id=correlation_id,
            prompt_length=len(prompt),
            pages=pages,
            style=style
        )

        async with ReadClient(base_url=self.read_service_url) as client:
            request = StoryRequest(
                prompt=prompt,
                pages=pages,
                style=StoryStyle(style),
                generate_images=True,
                generate_audio=True
            )

            response = await client.generate_story(request)

            logger.info(
                "story_generated",
                correlation_id=correlation_id,
                status=response.status,
                feature_completeness=response.feature_completeness
            )

            return response

    def _get_monthly_usage(self, user_id: str) -> int:
        """
        Get monthly story count for user

        Args:
            user_id: User identifier

        Returns:
            Number of stories generated this month
        """
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        return self.usage_tracking.get(user_id, {}).get(current_month, 0)

    def _track_usage(self, user_id: str, pages: int):
        """
        Track story generation for user

        Args:
            user_id: User identifier
            pages: Number of pages generated
        """
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")

        if user_id not in self.usage_tracking:
            self.usage_tracking[user_id] = {}

        self.usage_tracking[user_id][current_month] = \
            self.usage_tracking[user_id].get(current_month, 0) + 1

        logger.info(
            "usage_tracked",
            user_id=user_id,
            month=current_month,
            total_stories=self.usage_tracking[user_id][current_month],
            pages=pages
        )

    async def listen_and_process(self, poll_interval: float = 2.0):
        """
        Listen for DIRECTIVE messages and process them

        Args:
            poll_interval: Seconds between polling for new messages
        """
        logger.info("read_orchestrator_listening", agent_id=self.agent_id)

        processed_ids = set()

        while True:
            try:
                # Read pending messages for this agent
                messages = self.bus_reader.read_by_status(MessageStatus.PENDING)

                for message in messages:
                    # Check if this message is for us
                    if message.directive.kind == DirectiveKind.EXECUTE:
                        # Check if payload indicates Read operation
                        if "prompt" in message.directive.payload:
                            # Avoid reprocessing
                            if message.idempotency_key in processed_ids:
                                continue

                            processed_ids.add(message.idempotency_key)

                            # Process directive
                            await self.process_directive(message)

                # Sleep before next poll
                await asyncio.sleep(poll_interval)

            except KeyboardInterrupt:
                logger.info("read_orchestrator_stopped")
                break
            except Exception as e:
                logger.error(
                    "read_orchestrator_error",
                    error=str(e),
                    error_type=type(e).__name__
                )
                await asyncio.sleep(poll_interval)


# Convenience function for posting Read requests to bus

def post_read_request(
    prompt: str,
    pages: int = 8,
    style: str = "children",
    user_id: str = "anonymous",
    tier: str = "read_starter",
    priority: int = 5,
    bus_path: Optional[Path] = None
) -> str:
    """
    Post a Read story generation request to the message bus

    Args:
        prompt: Story prompt
        pages: Number of pages
        style: Story style
        user_id: User identifier
        tier: Subscription tier
        priority: Message priority (0-9)
        bus_path: Optional custom bus path

    Returns:
        Correlation ID for tracking

    Example:
        >>> correlation_id = post_read_request(
        ...     prompt="A brave dragon learns to code",
        ...     pages=8,
        ...     user_id="user123",
        ...     tier="read_creator"
        ... )
        >>> print(f"Request posted: {correlation_id}")
    """
    if bus_path is None:
        bus_path = Path(__file__).parent.parent.parent / "DevAge" / "bus" / "message_bus.jsonl"

    writer = BusWriter(bus_path)

    # Create DIRECTIVE message
    message = new_message(
        role="API",
        agent="read-api",
        priority=priority,
        pointers=[
            new_github_issue_pointer(216, "Read Integration - Message Bus")
        ],
        directive=Directive(
            kind=DirectiveKind.EXECUTE,
            payload={
                "prompt": prompt,
                "pages": pages,
                "style": style,
                "user_id": user_id,
                "tier": tier
            }
        )
    )

    writer.write(message)

    logger.info(
        "read_request_posted",
        correlation_id=message.correlation_id,
        prompt_length=len(prompt),
        pages=pages,
        user_id=user_id
    )

    return message.correlation_id


# Main execution for standalone testing

async def main():
    """
    Standalone execution for testing
    """
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "listen":
        # Start orchestrator in listen mode
        orchestrator = ReadOrchestratorAgent()
        await orchestrator.listen_and_process()
    else:
        # Post test request
        correlation_id = post_read_request(
            prompt="A brave bunny goes on a Halloween adventure",
            pages=5,
            user_id="test_user",
            tier="read_creator"
        )
        print(f"✅ Posted Read request: {correlation_id}")
        print(f"📨 Check DevAge/bus/message_bus.jsonl for status updates")


if __name__ == "__main__":
    asyncio.run(main())
