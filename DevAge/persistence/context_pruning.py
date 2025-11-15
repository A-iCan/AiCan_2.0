"""
Context Pruning & Compression
===============================

Implements Anthropic's context editing pattern for preventing context exhaustion
Reference: https://www.anthropic.com/news/context-management

Key Benefits (from Anthropic's 100-turn evaluation):
- 84% token reduction
- Prevents context window exhaustion
- Maintains conversation flow
- Extends agent runtime without manual intervention

Pattern:
1. Detect approaching context limits (e.g., 80% of max tokens)
2. Remove stale tool calls and results
3. Preserve critical conversation history
4. Compress repetitive patterns
"""

from __future__ import annotations
import re
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class MessageEntry:
    """Represents a single message in the context"""
    role: str  # "user", "assistant", "tool"
    content: str
    timestamp: datetime
    token_count: int
    metadata: Dict[str, Any]
    priority: int = 5  # 1 (lowest) to 10 (highest)


@dataclass
class ContextPruningResult:
    """Result of context pruning operation"""
    original_token_count: int
    pruned_token_count: int
    reduction_percentage: float
    removed_messages: int
    preserved_messages: int
    strategy_used: str


class ContextPruner:
    """
    Intelligent context pruning following Anthropic's pattern
    """

    def __init__(self, max_tokens: int = 200000, warning_threshold: float = 0.80):
        """
        Args:
            max_tokens: Maximum context window size (Claude 4.5: 200K)
            warning_threshold: Start pruning at this % of max (default: 80%)
        """
        self.max_tokens = max_tokens
        self.warning_threshold = warning_threshold
        self.warning_limit = int(max_tokens * warning_threshold)

    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count (rough approximation: 1 token ≈ 4 chars)
        For production, use tiktoken or Anthropic's tokenizer
        """
        return len(text) // 4

    def should_prune(self, messages: List[MessageEntry]) -> bool:
        """Check if context pruning is needed"""
        total_tokens = sum(msg.token_count for msg in messages)
        if total_tokens >= self.warning_limit:
            logger.warning(f"Context approaching limit: {total_tokens}/{self.max_tokens} tokens ({total_tokens/self.max_tokens*100:.1f}%)")
            return True
        return False

    def prune_stale_tool_calls(self, messages: List[MessageEntry]) -> Tuple[List[MessageEntry], int]:
        """
        Remove stale tool calls and their results
        Pattern: Anthropic context editing

        Strategy:
        1. Identify tool call sequences (tool_use -> tool_result)
        2. Keep only the N most recent tool interactions
        3. Remove intermediate tool calls that are completed
        """
        KEEP_RECENT_TOOLS = 5  # Keep last 5 tool interactions

        tool_sequences = []
        current_sequence = []

        for msg in messages:
            if msg.metadata.get("type") == "tool_use":
                current_sequence = [msg]
            elif msg.metadata.get("type") == "tool_result" and current_sequence:
                current_sequence.append(msg)
                tool_sequences.append(current_sequence)
                current_sequence = []

        # Keep only recent tool sequences
        if len(tool_sequences) > KEEP_RECENT_TOOLS:
            sequences_to_remove = tool_sequences[:-KEEP_RECENT_TOOLS]
            messages_to_remove = [msg for seq in sequences_to_remove for msg in seq]
            removed_tokens = sum(msg.token_count for msg in messages_to_remove)

            # Filter out removed messages
            messages = [msg for msg in messages if msg not in messages_to_remove]
            logger.info(f"Removed {len(messages_to_remove)} stale tool messages ({removed_tokens} tokens)")
            return messages, removed_tokens

        return messages, 0

    def compress_repetitive_patterns(self, messages: List[MessageEntry]) -> Tuple[List[MessageEntry], int]:
        """
        Detect and compress repetitive message patterns
        Example: Multiple "Status: running..." messages -> Single summary
        """
        compressed_messages = []
        tokens_saved = 0
        i = 0

        while i < len(messages):
            msg = messages[i]

            # Detect repetitive status updates
            if "status" in msg.content.lower() and i + 1 < len(messages):
                repetitive_group = [msg]
                j = i + 1

                # Look ahead for similar messages
                while j < len(messages) and self._is_similar(msg.content, messages[j].content):
                    repetitive_group.append(messages[j])
                    j += 1

                # If we found 3+ repetitive messages, compress them
                if len(repetitive_group) >= 3:
                    compressed_msg = self._compress_group(repetitive_group)
                    compressed_messages.append(compressed_msg)
                    original_tokens = sum(m.token_count for m in repetitive_group)
                    tokens_saved += (original_tokens - compressed_msg.token_count)
                    logger.info(f"Compressed {len(repetitive_group)} repetitive messages ({tokens_saved} tokens saved)")
                    i = j
                    continue

            compressed_messages.append(msg)
            i += 1

        return compressed_messages, tokens_saved

    def _is_similar(self, text1: str, text2: str, threshold: float = 0.7) -> bool:
        """Check if two texts are similar (simple heuristic)"""
        # Simple similarity: check word overlap
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return False

        overlap = len(words1 & words2) / max(len(words1), len(words2))
        return overlap >= threshold

    def _compress_group(self, messages: List[MessageEntry]) -> MessageEntry:
        """Compress a group of similar messages into one summary"""
        first = messages[0]
        last = messages[-1]

        compressed_content = f"[Compressed {len(messages)} similar messages]\n"
        compressed_content += f"First: {first.content[:100]}...\n"
        compressed_content += f"Last: {last.content[:100]}..."

        return MessageEntry(
            role=first.role,
            content=compressed_content,
            timestamp=last.timestamp,
            token_count=self.estimate_tokens(compressed_content),
            metadata={"compressed": True, "original_count": len(messages)},
            priority=first.priority
        )

    def prioritize_messages(self, messages: List[MessageEntry]) -> List[MessageEntry]:
        """
        Assign priority scores to messages
        Higher priority = more important to preserve

        Priority rules:
        10: User messages (always preserve)
        9: Final assistant responses
        8: Error messages
        7: Important state changes
        5: Regular assistant messages
        3: Tool results
        1: Intermediate status updates
        """
        for msg in messages:
            if msg.role == "user":
                msg.priority = 10
            elif msg.role == "assistant":
                if "error" in msg.content.lower() or "failed" in msg.content.lower():
                    msg.priority = 8
                elif msg == messages[-1]:  # Last message
                    msg.priority = 9
                else:
                    msg.priority = 5
            elif msg.metadata.get("type") == "tool_result":
                msg.priority = 3
            elif "status" in msg.content.lower():
                msg.priority = 1

        return messages

    def prune_by_priority(self, messages: List[MessageEntry], target_tokens: int) -> Tuple[List[MessageEntry], int]:
        """
        Remove low-priority messages until target token count is reached
        """
        # Sort by priority (ascending) so we remove lowest priority first
        sorted_msgs = sorted(messages, key=lambda m: m.priority)

        current_tokens = sum(msg.token_count for msg in messages)
        removed_tokens = 0
        removed_messages = []

        for msg in sorted_msgs:
            if current_tokens <= target_tokens:
                break

            # Never remove priority 10 (user messages)
            if msg.priority >= 10:
                continue

            removed_messages.append(msg)
            current_tokens -= msg.token_count
            removed_tokens += msg.token_count

        # Filter out removed messages
        pruned_messages = [msg for msg in messages if msg not in removed_messages]
        logger.info(f"Removed {len(removed_messages)} low-priority messages ({removed_tokens} tokens)")

        return pruned_messages, removed_tokens

    def prune(self, messages: List[MessageEntry]) -> ContextPruningResult:
        """
        Execute full context pruning pipeline
        Following Anthropic's proven pattern

        Pipeline:
        1. Check if pruning is needed
        2. Remove stale tool calls
        3. Compress repetitive patterns
        4. Prioritize remaining messages
        5. Remove low-priority messages if still over limit
        """
        original_token_count = sum(msg.token_count for msg in messages)
        original_message_count = len(messages)

        if not self.should_prune(messages):
            return ContextPruningResult(
                original_token_count=original_token_count,
                pruned_token_count=original_token_count,
                reduction_percentage=0.0,
                removed_messages=0,
                preserved_messages=len(messages),
                strategy_used="no_pruning_needed"
            )

        logger.info(f"Starting context pruning: {original_token_count} tokens, {len(messages)} messages")

        # Step 1: Remove stale tool calls
        messages, tokens_removed_tools = self.prune_stale_tool_calls(messages)

        # Step 2: Compress repetitive patterns
        messages, tokens_saved_compression = self.compress_repetitive_patterns(messages)

        # Step 3: Prioritize messages
        messages = self.prioritize_messages(messages)

        # Step 4: If still over limit, remove by priority
        current_tokens = sum(msg.token_count for msg in messages)
        tokens_removed_priority = 0

        if current_tokens > self.warning_limit:
            target_tokens = int(self.max_tokens * 0.6)  # Prune to 60% of max
            messages, tokens_removed_priority = self.prune_by_priority(messages, target_tokens)

        # Calculate results
        final_token_count = sum(msg.token_count for msg in messages)
        reduction = ((original_token_count - final_token_count) / original_token_count) * 100

        result = ContextPruningResult(
            original_token_count=original_token_count,
            pruned_token_count=final_token_count,
            reduction_percentage=reduction,
            removed_messages=original_message_count - len(messages),
            preserved_messages=len(messages),
            strategy_used="full_pipeline"
        )

        logger.info(f"Context pruning complete: {reduction:.1f}% reduction ({final_token_count}/{original_token_count} tokens)")
        logger.info(f"Messages: {len(messages)}/{original_message_count} preserved")

        return result


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    # Example: Simulate a long-running agent conversation
    pruner = ContextPruner(max_tokens=200000, warning_threshold=0.80)

    # Create sample messages
    messages = []

    # User message (high priority)
    messages.append(MessageEntry(
        role="user",
        content="Deploy the new feature to production",
        timestamp=datetime.now(),
        token_count=10,
        metadata={},
        priority=10
    ))

    # Tool calls (can be pruned)
    for i in range(20):
        messages.append(MessageEntry(
            role="assistant",
            content=f"Using tool: deploy_check (iteration {i})",
            timestamp=datetime.now(),
            token_count=50,
            metadata={"type": "tool_use"},
            priority=3
        ))
        messages.append(MessageEntry(
            role="tool",
            content=f"Status: running... ({i}/20)",
            timestamp=datetime.now(),
            token_count=30,
            metadata={"type": "tool_result"},
            priority=1
        ))

    # Final response (high priority)
    messages.append(MessageEntry(
        role="assistant",
        content="Deployment completed successfully. All health checks passed.",
        timestamp=datetime.now(),
        token_count=20,
        metadata={},
        priority=9
    ))

    # Prune context
    result = pruner.prune(messages)

    print(f"\nContext Pruning Results:")
    print(f"  Original: {result.original_token_count} tokens, {result.original_token_count//50} messages")
    print(f"  Pruned: {result.pruned_token_count} tokens, {result.preserved_messages} messages")
    print(f"  Reduction: {result.reduction_percentage:.1f}%")
    print(f"  Strategy: {result.strategy_used}")
