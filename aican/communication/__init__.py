"""
AiCan 2.0 Communication Module

This module provides the communication infrastructure for the multi-agent system.
"""

from .message_router import MessageRouter, MessageEnvelope, DeliveryMode, MessageStatus

__all__ = [
    'MessageRouter',
    'MessageEnvelope', 
    'DeliveryMode',
    'MessageStatus'
]