#!/usr/bin/env python3
"""
SOLID-Compliant Interfaces and Protocols
Defines clear contracts for Vietnamese Lullaby system components
"""

from abc import ABC, abstractmethod
from typing import Protocol, List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

# Data structures
@dataclass
class ContentAnalysis:
    """Analysis results for content organization"""
    word_count: int
    reading_time_minutes: int
    content_type: str
    complexity_score: float
    requires_subpage: bool
    key_topics: List[str]
    summary_prompt_type: str

@dataclass
class ContentRequest:
    """Request for content processing"""
    content: str
    title: str
    main_page_id: str
    author: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class PageCreationResult:
    """Result of page creation operation"""
    success: bool
    main_page_id: Optional[str] = None
    subpage_id: Optional[str] = None
    toggle_block_id: Optional[str] = None
    summary: Optional[str] = None
    error_message: Optional[str] = None

@dataclass
class SummaryRequest:
    """Request for AI summarization"""
    content: str
    prompt_type: str
    title: str
    metadata: Optional[Dict[str, Any]] = None

# Core Service Interfaces

class ContentAnalysisService(Protocol):
    """Protocol for content analysis services"""
    
    @abstractmethod
    async def analyze_content(self, content: str, title: str = "") -> ContentAnalysis:
        """Analyze content to determine organization strategy"""
        pass

class SummaryService(Protocol):
    """Protocol for AI summarization services"""
    
    @abstractmethod
    async def generate_summary(self, request: SummaryRequest) -> str:
        """Generate AI-powered summary for content"""
        pass

class NotionApiClient(Protocol):
    """Protocol for Notion API communication"""
    
    @abstractmethod
    async def create_page(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new page in Notion"""
        pass
    
    @abstractmethod
    async def add_blocks_to_page(self, page_id: str, blocks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Add blocks to an existing page"""
        pass
    
    @abstractmethod
    async def make_request(self, method: str, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Make raw API request to Notion"""
        pass

class PageCreationService(Protocol):
    """Protocol for page creation operations"""
    
    @abstractmethod
    async def create_organized_page(self, request: ContentRequest, 
                                   analysis: ContentAnalysis, 
                                   summary: str) -> PageCreationResult:
        """Create organized page based on analysis"""
        pass

class BlockBuilderService(Protocol):
    """Protocol for building Notion blocks"""
    
    @abstractmethod
    async def build_subpage_blocks(self, content: str, analysis: ContentAnalysis) -> List[Dict[str, Any]]:
        """Build blocks for subpage content"""
        pass
    
    @abstractmethod
    async def build_toggle_blocks(self, content: str, summary: str, 
                                 analysis: ContentAnalysis, 
                                 subpage_url: Optional[str] = None) -> List[Dict[str, Any]]:
        """Build toggle blocks for main page"""
        pass

# Content Type Strategy Interface

class ContentTypeStrategy(ABC):
    """Strategy for handling different content types"""
    
    @abstractmethod
    def get_content_type(self) -> str:
        """Get the content type this strategy handles"""
        pass
    
    @abstractmethod
    def calculate_complexity_score(self, content: str, title: str) -> float:
        """Calculate complexity score for this content type"""
        pass
    
    @abstractmethod
    def get_summary_prompt_type(self) -> str:
        """Get the appropriate summary prompt type"""
        pass
    
    @abstractmethod
    def extract_key_topics(self, content: str, title: str) -> List[str]:
        """Extract key topics specific to this content type"""
        pass

# Summary Strategy Interface

class SummaryStrategy(ABC):
    """Strategy for different summary generation approaches"""
    
    @abstractmethod
    def get_prompt_type(self) -> str:
        """Get the prompt type this strategy handles"""
        pass
    
    @abstractmethod
    async def generate_summary(self, content: str, title: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Generate summary using this strategy"""
        pass
    
    @abstractmethod
    def get_fallback_summary(self, content: str, title: str) -> str:
        """Generate fallback summary when AI is unavailable"""
        pass

# Configuration and Factory Interfaces

class ServiceConfiguration(Protocol):
    """Configuration for services"""
    
    @property
    def notion_api_key(self) -> str:
        """Notion API key"""
        pass
    
    @property
    def database_id(self) -> Optional[str]:
        """Database ID for lullaby content"""
        pass
    
    @property
    def openai_api_key(self) -> Optional[str]:
        """OpenAI API key for AI features"""
        pass

class ServiceFactory(Protocol):
    """Factory for creating service instances"""
    
    @abstractmethod
    def create_content_analyzer(self) -> ContentAnalysisService:
        """Create content analysis service"""
        pass
    
    @abstractmethod
    def create_summary_service(self) -> SummaryService:
        """Create AI summary service"""
        pass
    
    @abstractmethod
    def create_notion_client(self) -> NotionApiClient:
        """Create Notion API client"""
        pass
    
    @abstractmethod
    def create_page_creator(self) -> PageCreationService:
        """Create page creation service"""
        pass
    
    @abstractmethod
    def create_block_builder(self) -> BlockBuilderService:
        """Create block builder service"""
        pass

# Main Orchestrator Interface

class ContentOrganizer(Protocol):
    """Main content organization orchestrator"""
    
    @abstractmethod
    async def organize_content(self, request: ContentRequest) -> PageCreationResult:
        """Organize content into appropriate Notion structure"""
        pass

# Validation and Error Handling

class ValidationError(Exception):
    """Raised when content validation fails"""
    pass

class NotionApiError(Exception):
    """Raised when Notion API operations fail"""
    pass

class SummaryGenerationError(Exception):
    """Raised when summary generation fails"""
    pass

# Enums for type safety

class ContentType(Enum):
    CULTURAL = "cultural"
    TECHNICAL = "technical"
    RESEARCH = "research"
    GENERAL = "general"

class SummaryPromptType(Enum):
    VIETNAMESE_CULTURAL = "vietnamese_cultural"
    TECHNICAL_METHODOLOGY = "technical_methodology"
    RESEARCH_ANALYSIS = "research_analysis"
    GENERAL_SUMMARY = "general_summary"

class OrganizationStrategy(Enum):
    SUBPAGE_WITH_TOGGLE = "subpage_with_toggle"
    TOGGLE_ONLY = "toggle_only"