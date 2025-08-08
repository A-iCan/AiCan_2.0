"""
Notion Database Schema Definitions for [A]iCan Automation System
Implements SOLID principles for database structure and relations
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from abc import ABC, abstractmethod


# Interface Segregation: Specific interfaces for different database operations
class IDatabaseEntity(ABC):
    """Interface for database entities"""
    @abstractmethod
    def get_id(self) -> str:
        pass
    
    @abstractmethod
    def to_notion_properties(self) -> Dict[str, Any]:
        pass


class IRelatable(ABC):
    """Interface for entities that can have relations"""
    @abstractmethod
    def get_relations(self) -> Dict[str, List[str]]:
        pass


class ITrackable(ABC):
    """Interface for entities with tracking capabilities"""
    @abstractmethod
    def get_created_at(self) -> datetime:
        pass
    
    @abstractmethod
    def get_updated_at(self) -> datetime:
        pass


# Enums for type safety
class ProjectStatus(Enum):
    PLANNING = "Planning"
    IN_PROGRESS = "In Progress"
    REVIEW = "Review"
    COMPLETED = "Completed"
    ON_HOLD = "On Hold"


class TaskStatus(Enum):
    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    BLOCKED = "Blocked"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class FeaturePhase(Enum):
    RESEARCH = "Research"
    DEVELOPMENT = "Development"
    TESTING = "Testing"
    DOCUMENTATION = "Documentation"
    DEPLOYED = "Deployed"


class ContentStatus(Enum):
    READY_FOR_PROCESSING = "Ready for Processing"
    PROCESSING = "Processing"
    TRANSCRIPT_READY = "Transcript Ready"
    PUBLISHED = "Published"
    ARCHIVED = "Archived"


# Single Responsibility: Each class has one reason to change
@dataclass
class Project(IDatabaseEntity, IRelatable, ITrackable):
    """Project entity representing [A]iCan projects"""
    id: str
    name: str
    description: str
    status: ProjectStatus
    lead: str
    team_members: List[str]
    features: List[str]
    created_at: datetime
    updated_at: datetime
    progress_percentage: float = 0.0
    
    def get_id(self) -> str:
        return self.id
    
    def get_relations(self) -> Dict[str, List[str]]:
        return {
            "features": self.features,
            "team_members": self.team_members
        }
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        return {
            "Name": {"title": [{"text": {"content": self.name}}]},
            "Description": {"rich_text": [{"text": {"content": self.description}}]},
            "Status": {"select": {"name": self.status.value}},
            "Lead": {"people": [{"id": self.lead}]},
            "Team Members": {"people": [{"id": member} for member in self.team_members]},
            "Features": {"relation": [{"id": f} for f in self.features]},
            "Progress": {"number": self.progress_percentage},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }


@dataclass
class Feature(IDatabaseEntity, IRelatable, ITrackable):
    """Feature entity for individual features being developed"""
    id: str
    name: str
    description: str
    project_id: str
    phase: FeaturePhase
    tasks: List[str]
    priority: int
    created_at: datetime
    updated_at: datetime
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None
    
    def get_id(self) -> str:
        return self.id
    
    def get_relations(self) -> Dict[str, List[str]]:
        return {
            "project": [self.project_id],
            "tasks": self.tasks
        }
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        properties = {
            "Name": {"title": [{"text": {"content": self.name}}]},
            "Description": {"rich_text": [{"text": {"content": self.description}}]},
            "Project": {"relation": [{"id": self.project_id}]},
            "Phase": {"select": {"name": self.phase.value}},
            "Tasks": {"relation": [{"id": t} for t in self.tasks]},
            "Priority": {"number": self.priority},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }
        
        if self.estimated_hours:
            properties["Estimated Hours"] = {"number": self.estimated_hours}
        if self.actual_hours:
            properties["Actual Hours"] = {"number": self.actual_hours}
            
        return properties


@dataclass
class Task(IDatabaseEntity, IRelatable, ITrackable):
    """Task entity for specific work items"""
    id: str
    title: str
    description: str
    feature_id: str
    assignee: str
    status: TaskStatus
    due_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    time_spent: float = 0.0
    dependencies: List[str] = field(default_factory=list)
    
    def get_id(self) -> str:
        return self.id
    
    def get_relations(self) -> Dict[str, List[str]]:
        return {
            "feature": [self.feature_id],
            "assignee": [self.assignee],
            "dependencies": self.dependencies
        }
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        properties = {
            "Title": {"title": [{"text": {"content": self.title}}]},
            "Description": {"rich_text": [{"text": {"content": self.description}}]},
            "Feature": {"relation": [{"id": self.feature_id}]},
            "Assignee": {"people": [{"id": self.assignee}]},
            "Status": {"select": {"name": self.status.value}},
            "Time Spent": {"number": self.time_spent},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }
        
        if self.due_date:
            properties["Due Date"] = {"date": {"start": self.due_date.isoformat()}}
        if self.dependencies:
            properties["Dependencies"] = {"relation": [{"id": d} for d in self.dependencies]}
            
        return properties


@dataclass
class TeamMember(IDatabaseEntity, ITrackable):
    """Team member entity for team roster"""
    id: str
    name: str
    email: str
    role: str
    slack_id: Optional[str]
    github_username: Optional[str]
    assigned_tasks: List[str]
    projects: List[str]
    created_at: datetime
    updated_at: datetime
    
    def get_id(self) -> str:
        return self.id
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        properties = {
            "Name": {"title": [{"text": {"content": self.name}}]},
            "Email": {"email": self.email},
            "Role": {"select": {"name": self.role}},
            "Assigned Tasks": {"relation": [{"id": t} for t in self.assigned_tasks]},
            "Projects": {"relation": [{"id": p} for p in self.projects]},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }
        
        if self.slack_id:
            properties["Slack ID"] = {"rich_text": [{"text": {"content": self.slack_id}}]}
        if self.github_username:
            properties["GitHub"] = {"rich_text": [{"text": {"content": self.github_username}}]}
            
        return properties


@dataclass
class PodcastVideo(IDatabaseEntity, IRelatable, ITrackable):
    """Podcast/Video entity for content processing"""
    id: str
    title: str
    url: str
    status: ContentStatus
    upload_date: datetime
    duration_minutes: Optional[float]
    transcript_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    def get_id(self) -> str:
        return self.id
    
    def get_relations(self) -> Dict[str, List[str]]:
        relations = {}
        if self.transcript_id:
            relations["transcript"] = [self.transcript_id]
        return relations
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        properties = {
            "Title": {"title": [{"text": {"content": self.title}}]},
            "URL": {"url": self.url},
            "Status": {"select": {"name": self.status.value}},
            "Upload Date": {"date": {"start": self.upload_date.isoformat()}},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }
        
        if self.duration_minutes:
            properties["Duration (min)"] = {"number": self.duration_minutes}
        if self.transcript_id:
            properties["Transcript"] = {"relation": [{"id": self.transcript_id}]}
            
        return properties


@dataclass
class Transcript(IDatabaseEntity, IRelatable, ITrackable):
    """Transcript entity for generated transcripts"""
    id: str
    media_id: str
    content: str
    word_count: int
    confidence_score: float
    generated_at: datetime
    created_at: datetime
    updated_at: datetime
    
    def get_id(self) -> str:
        return self.id
    
    def get_relations(self) -> Dict[str, List[str]]:
        return {"media": [self.media_id]}
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        return {
            "Media": {"relation": [{"id": self.media_id}]},
            "Content": {"rich_text": [{"text": {"content": self.content[:2000]}}]},
            "Word Count": {"number": self.word_count},
            "Confidence": {"number": self.confidence_score},
            "Generated At": {"date": {"start": self.generated_at.isoformat()}},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }


@dataclass
class AutomationLog(IDatabaseEntity, ITrackable):
    """Automation log entity for tracking all automated actions"""
    id: str
    automation_name: str
    trigger_type: str
    action_type: str
    status: str
    error_message: Optional[str]
    affected_entities: List[str]
    execution_time_ms: float
    created_at: datetime
    updated_at: datetime
    
    def get_id(self) -> str:
        return self.id
    
    def get_created_at(self) -> datetime:
        return self.created_at
    
    def get_updated_at(self) -> datetime:
        return self.updated_at
    
    def to_notion_properties(self) -> Dict[str, Any]:
        properties = {
            "Automation": {"title": [{"text": {"content": self.automation_name}}]},
            "Trigger": {"select": {"name": self.trigger_type}},
            "Action": {"select": {"name": self.action_type}},
            "Status": {"select": {"name": self.status}},
            "Entities": {"multi_select": [{"name": e} for e in self.affected_entities]},
            "Execution Time (ms)": {"number": self.execution_time_ms},
            "Created": {"date": {"start": self.created_at.isoformat()}},
            "Updated": {"date": {"start": self.updated_at.isoformat()}}
        }
        
        if self.error_message:
            properties["Error"] = {"rich_text": [{"text": {"content": self.error_message}}]}
            
        return properties


# Dependency Inversion: High-level module depends on abstraction
class DatabaseSchemaManager:
    """Manager for database schema operations"""
    
    def __init__(self):
        self.schemas = {
            "projects": Project,
            "features": Feature,
            "tasks": Task,
            "team_members": TeamMember,
            "podcasts_videos": PodcastVideo,
            "transcripts": Transcript,
            "automation_logs": AutomationLog
        }
    
    def get_schema(self, database_name: str):
        """Get schema class for a database"""
        return self.schemas.get(database_name)
    
    def validate_entity(self, entity: IDatabaseEntity) -> bool:
        """Validate an entity against its schema"""
        return isinstance(entity, IDatabaseEntity) and entity.get_id()
    
    def get_database_properties(self, database_name: str) -> Dict[str, Any]:
        """Get Notion database properties structure"""
        schema_mapping = {
            "projects": {
                "Name": {"title": {}},
                "Description": {"rich_text": {}},
                "Status": {"select": {"options": [{"name": s.value} for s in ProjectStatus]}},
                "Lead": {"people": {}},
                "Team Members": {"people": {}},
                "Features": {"relation": {"database_id": "features_db_id"}},
                "Progress": {"number": {"format": "percent"}},
                "Created": {"date": {}},
                "Updated": {"date": {}}
            },
            "features": {
                "Name": {"title": {}},
                "Description": {"rich_text": {}},
                "Project": {"relation": {"database_id": "projects_db_id"}},
                "Phase": {"select": {"options": [{"name": p.value} for p in FeaturePhase]}},
                "Tasks": {"relation": {"database_id": "tasks_db_id"}},
                "Priority": {"number": {}},
                "Estimated Hours": {"number": {}},
                "Actual Hours": {"number": {}},
                "Created": {"date": {}},
                "Updated": {"date": {}}
            },
            "tasks": {
                "Title": {"title": {}},
                "Description": {"rich_text": {}},
                "Feature": {"relation": {"database_id": "features_db_id"}},
                "Assignee": {"people": {}},
                "Status": {"select": {"options": [{"name": s.value} for s in TaskStatus]}},
                "Due Date": {"date": {}},
                "Time Spent": {"number": {}},
                "Dependencies": {"relation": {"database_id": "tasks_db_id"}},
                "Created": {"date": {}},
                "Updated": {"date": {}}
            }
        }
        
        return schema_mapping.get(database_name, {})