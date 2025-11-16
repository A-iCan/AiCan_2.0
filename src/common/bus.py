"""
Bus Abstraction Layer - Unified interface for message passing

Supports multiple backends:
- Local JSONL files (existing pattern)
- AWS SQS (cloud queue)
- Google Cloud Pub/Sub
- Azure Service Bus

Provides config-driven switching between backends.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class BusBackend(str, Enum):
    """Supported bus backends"""
    LOCAL_JSONL = "local_jsonl"
    AWS_SQS = "aws_sqs"
    GCP_PUBSUB = "gcp_pubsub"
    AZURE_SERVICEBUS = "azure_servicebus"


@dataclass
class BusMessage:
    """Standard bus message format"""
    # Core fields
    schema: str
    kind: str
    role: str
    target_role: str
    timestamp: str
    correlation_id: str

    # Optional fields
    priority: Optional[str] = None
    idempotency_key: Optional[str] = None
    summary: Optional[str] = None
    status: Optional[Dict[str, Any]] = None
    pointers: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dict for serialization"""
        result = {
            "schema": self.schema,
            "kind": self.kind,
            "role": self.role,
            "target_role": self.target_role,
            "timestamp": self.timestamp,
            "correlation_id": self.correlation_id,
        }

        # Add optional fields if present
        if self.priority:
            result["priority"] = self.priority
        if self.idempotency_key:
            result["idempotency_key"] = self.idempotency_key
        if self.summary:
            result["summary"] = self.summary
        if self.status:
            result["status"] = self.status
        if self.pointers:
            result["pointers"] = self.pointers
        if self.metadata:
            result["metadata"] = self.metadata

        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BusMessage":
        """Create from dict"""
        return cls(
            schema=data.get("schema", "v3"),
            kind=data.get("kind", "STATUS"),
            role=data.get("role", "SYSTEM"),
            target_role=data.get("target_role", "ALL"),
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
            correlation_id=data.get("correlation_id", ""),
            priority=data.get("priority"),
            idempotency_key=data.get("idempotency_key"),
            summary=data.get("summary"),
            status=data.get("status"),
            pointers=data.get("pointers"),
            metadata=data.get("metadata"),
        )


class BusClient(ABC):
    """Abstract base class for bus clients"""

    @abstractmethod
    async def write_message(self, message: BusMessage) -> bool:
        """
        Write message to bus

        Args:
            message: Message to write

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def read_messages(
        self,
        limit: int = 10,
        filter_role: Optional[str] = None,
        since_timestamp: Optional[str] = None,
    ) -> List[BusMessage]:
        """
        Read messages from bus

        Args:
            limit: Maximum number of messages to read
            filter_role: Optional role filter
            since_timestamp: Optional timestamp filter

        Returns:
            List of messages
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check bus health

        Returns:
            True if healthy
        """
        pass


class LocalJSONLBusClient(BusClient):
    """
    Local JSONL file-based bus (existing pattern)

    Writes messages to JSONL file with atomic append.
    """

    def __init__(self, file_path: str, max_size_mb: int = 100):
        """
        Initialize local JSONL bus

        Args:
            file_path: Path to JSONL file
            max_size_mb: Maximum file size before rotation
        """
        self.file_path = Path(file_path)
        self.max_size_mb = max_size_mb
        self._lock = asyncio.Lock()

        # Ensure parent directory exists
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        # Ensure file exists
        if not self.file_path.exists():
            self.file_path.touch()

    async def write_message(self, message: BusMessage) -> bool:
        """Write message to JSONL file"""
        try:
            async with self._lock:
                # Check file size and rotate if needed
                if self.file_path.stat().st_size > self.max_size_mb * 1024 * 1024:
                    await self._rotate_file()

                # Append message as JSON line
                with open(self.file_path, "a") as f:
                    json_line = json.dumps(message.to_dict())
                    f.write(json_line + "\n")

                logger.debug(f"Wrote message to {self.file_path}")
                return True

        except Exception as e:
            logger.error(f"Error writing to JSONL bus: {e}", exc_info=True)
            return False

    async def read_messages(
        self,
        limit: int = 10,
        filter_role: Optional[str] = None,
        since_timestamp: Optional[str] = None,
    ) -> List[BusMessage]:
        """Read messages from JSONL file"""
        messages = []

        try:
            if not self.file_path.exists():
                return messages

            with open(self.file_path, "r") as f:
                for line in f:
                    if not line.strip():
                        continue

                    try:
                        data = json.loads(line)
                        message = BusMessage.from_dict(data)

                        # Apply filters
                        if filter_role and message.role != filter_role:
                            continue

                        if since_timestamp and message.timestamp < since_timestamp:
                            continue

                        messages.append(message)

                        if len(messages) >= limit:
                            break

                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON line in {self.file_path}")
                        continue

        except Exception as e:
            logger.error(f"Error reading from JSONL bus: {e}", exc_info=True)

        return messages

    async def health_check(self) -> bool:
        """Check if file is accessible"""
        try:
            return self.file_path.exists() and self.file_path.is_file()
        except Exception:
            return False

    async def _rotate_file(self):
        """Rotate log file when it gets too large"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        rotated_path = self.file_path.with_suffix(f".{timestamp}.jsonl")

        self.file_path.rename(rotated_path)
        self.file_path.touch()

        logger.info(f"Rotated bus file to {rotated_path}")


class AWSSQSBusClient(BusClient):
    """AWS SQS-based bus client"""

    def __init__(
        self,
        queue_url: str,
        region: str = "us-east-1",
        visibility_timeout: int = 300,
    ):
        """
        Initialize AWS SQS bus

        Args:
            queue_url: SQS queue URL
            region: AWS region
            visibility_timeout: Message visibility timeout in seconds
        """
        self.queue_url = queue_url
        self.region = region
        self.visibility_timeout = visibility_timeout

        # Lazy-load boto3
        self._sqs_client = None

    def _get_client(self):
        """Get or create SQS client"""
        if not self._sqs_client:
            import boto3
            self._sqs_client = boto3.client("sqs", region_name=self.region)
        return self._sqs_client

    async def write_message(self, message: BusMessage) -> bool:
        """Send message to SQS queue"""
        try:
            client = self._get_client()

            # Convert message to JSON
            message_body = json.dumps(message.to_dict())

            # Send to SQS
            response = client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=message_body,
                MessageAttributes={
                    "Role": {"StringValue": message.role, "DataType": "String"},
                    "Kind": {"StringValue": message.kind, "DataType": "String"},
                },
            )

            logger.debug(f"Sent message to SQS: {response.get('MessageId')}")
            return True

        except Exception as e:
            logger.error(f"Error sending to SQS: {e}", exc_info=True)
            return False

    async def read_messages(
        self,
        limit: int = 10,
        filter_role: Optional[str] = None,
        since_timestamp: Optional[str] = None,
    ) -> List[BusMessage]:
        """Receive messages from SQS queue"""
        messages = []

        try:
            client = self._get_client()

            # Receive messages
            response = client.receive_message(
                QueueUrl=self.queue_url,
                MaxNumberOfMessages=min(limit, 10),  # SQS max is 10
                VisibilityTimeout=self.visibility_timeout,
                MessageAttributeNames=["All"],
            )

            if "Messages" not in response:
                return messages

            for sqs_message in response["Messages"]:
                try:
                    body = json.loads(sqs_message["Body"])
                    message = BusMessage.from_dict(body)

                    # Apply filters
                    if filter_role and message.role != filter_role:
                        continue

                    if since_timestamp and message.timestamp < since_timestamp:
                        continue

                    messages.append(message)

                    # Delete processed message
                    client.delete_message(
                        QueueUrl=self.queue_url,
                        ReceiptHandle=sqs_message["ReceiptHandle"],
                    )

                except json.JSONDecodeError:
                    logger.warning("Invalid JSON in SQS message")
                    continue

        except Exception as e:
            logger.error(f"Error receiving from SQS: {e}", exc_info=True)

        return messages

    async def health_check(self) -> bool:
        """Check SQS queue health"""
        try:
            client = self._get_client()
            response = client.get_queue_attributes(
                QueueUrl=self.queue_url,
                AttributeNames=["ApproximateNumberOfMessages"],
            )
            return "Attributes" in response
        except Exception as e:
            logger.error(f"SQS health check failed: {e}")
            return False


class GCPPubSubBusClient(BusClient):
    """Google Cloud Pub/Sub-based bus client"""

    def __init__(
        self,
        project_id: str,
        topic_id: str,
        subscription_id: str,
    ):
        """
        Initialize GCP Pub/Sub bus

        Args:
            project_id: GCP project ID
            topic_id: Pub/Sub topic ID
            subscription_id: Pub/Sub subscription ID
        """
        self.project_id = project_id
        self.topic_id = topic_id
        self.subscription_id = subscription_id

        # Lazy-load Pub/Sub clients
        self._publisher = None
        self._subscriber = None

    def _get_publisher(self):
        """Get or create publisher client"""
        if not self._publisher:
            from google.cloud import pubsub_v1
            self._publisher = pubsub_v1.PublisherClient()
        return self._publisher

    def _get_subscriber(self):
        """Get or create subscriber client"""
        if not self._subscriber:
            from google.cloud import pubsub_v1
            self._subscriber = pubsub_v1.SubscriberClient()
        return self._subscriber

    async def write_message(self, message: BusMessage) -> bool:
        """Publish message to Pub/Sub topic"""
        try:
            publisher = self._get_publisher()
            topic_path = publisher.topic_path(self.project_id, self.topic_id)

            # Convert message to JSON bytes
            message_bytes = json.dumps(message.to_dict()).encode("utf-8")

            # Publish
            future = publisher.publish(
                topic_path,
                message_bytes,
                role=message.role,
                kind=message.kind,
            )

            # Wait for publish
            message_id = future.result()
            logger.debug(f"Published message to Pub/Sub: {message_id}")
            return True

        except Exception as e:
            logger.error(f"Error publishing to Pub/Sub: {e}", exc_info=True)
            return False

    async def read_messages(
        self,
        limit: int = 10,
        filter_role: Optional[str] = None,
        since_timestamp: Optional[str] = None,
    ) -> List[BusMessage]:
        """Pull messages from Pub/Sub subscription"""
        messages = []

        try:
            subscriber = self._get_subscriber()
            subscription_path = subscriber.subscription_path(
                self.project_id, self.subscription_id
            )

            # Pull messages
            response = subscriber.pull(
                request={"subscription": subscription_path, "max_messages": limit}
            )

            ack_ids = []

            for received_message in response.received_messages:
                try:
                    data = json.loads(received_message.message.data.decode("utf-8"))
                    message = BusMessage.from_dict(data)

                    # Apply filters
                    if filter_role and message.role != filter_role:
                        continue

                    if since_timestamp and message.timestamp < since_timestamp:
                        continue

                    messages.append(message)
                    ack_ids.append(received_message.ack_id)

                except json.JSONDecodeError:
                    logger.warning("Invalid JSON in Pub/Sub message")
                    continue

            # Acknowledge processed messages
            if ack_ids:
                subscriber.acknowledge(
                    request={"subscription": subscription_path, "ack_ids": ack_ids}
                )

        except Exception as e:
            logger.error(f"Error pulling from Pub/Sub: {e}", exc_info=True)

        return messages

    async def health_check(self) -> bool:
        """Check Pub/Sub subscription health"""
        try:
            subscriber = self._get_subscriber()
            subscription_path = subscriber.subscription_path(
                self.project_id, self.subscription_id
            )
            subscription = subscriber.get_subscription(
                request={"subscription": subscription_path}
            )
            return subscription is not None
        except Exception as e:
            logger.error(f"Pub/Sub health check failed: {e}")
            return False


def create_bus_client(config: Dict[str, Any]) -> BusClient:
    """
    Factory function to create bus client from config

    Args:
        config: Bus configuration dict with 'backend' key and backend-specific config

    Returns:
        BusClient instance

    Example config:
        {
            "backend": "local_jsonl",
            "local_jsonl": {
                "path": "DevAge/bus/message_bus.jsonl",
                "max_size_mb": 100
            }
        }

        {
            "backend": "aws_sqs",
            "aws_sqs": {
                "queue_url": "https://sqs.us-east-1.amazonaws.com/...",
                "region": "us-east-1"
            }
        }
    """
    backend = config.get("backend", "local_jsonl")

    if backend == BusBackend.LOCAL_JSONL:
        local_config = config.get("local_jsonl", {})
        return LocalJSONLBusClient(
            file_path=local_config.get("path", "DevAge/bus/message_bus.jsonl"),
            max_size_mb=local_config.get("max_size_mb", 100),
        )

    elif backend == BusBackend.AWS_SQS:
        sqs_config = config.get("aws_sqs", {})
        return AWSSQSBusClient(
            queue_url=sqs_config.get("queue_url"),
            region=sqs_config.get("region", "us-east-1"),
            visibility_timeout=sqs_config.get("visibility_timeout_seconds", 300),
        )

    elif backend == BusBackend.GCP_PUBSUB:
        pubsub_config = config.get("gcp_pubsub", {})
        return GCPPubSubBusClient(
            project_id=pubsub_config.get("project_id"),
            topic_id=pubsub_config.get("topic"),
            subscription_id=pubsub_config.get("subscription"),
        )

    else:
        raise ValueError(f"Unsupported bus backend: {backend}")


# Convenience functions for common operations
async def write_status_message(
    bus_client: BusClient,
    role: str,
    summary: str,
    status: Dict[str, Any],
    correlation_id: str,
    **kwargs,
) -> bool:
    """
    Write a STATUS message to the bus

    Args:
        bus_client: Bus client
        role: Agent role
        summary: Status summary
        status: Status details
        correlation_id: Correlation ID
        **kwargs: Additional message fields

    Returns:
        True if successful
    """
    message = BusMessage(
        schema="v3",
        kind="STATUS",
        role=role,
        target_role="SYSTEM",
        timestamp=datetime.now(timezone.utc).isoformat(),
        correlation_id=correlation_id,
        summary=summary,
        status=status,
        **kwargs,
    )

    return await bus_client.write_message(message)
