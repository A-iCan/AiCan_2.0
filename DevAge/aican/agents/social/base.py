from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class SocialChannel(str, Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    FACEBOOK_PAGE = "facebook_page"
    INSTAGRAM_BUSINESS = "instagram_business"


@dataclass
class SocialPost:
    channel: Optional[SocialChannel] = None
    content: Optional[str] = None
    media_url: Optional[str] = None
    # Common aliases used in tests
    caption: Optional[str] = None
    campaign_id: Optional[str] = None


