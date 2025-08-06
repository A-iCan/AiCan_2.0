# AiCan Agent System Flowchart

```mermaid
flowchart TD
    %% Core Agents
    subgraph Core_Agents
        BaseAgent["BaseAgent (ABC)"]
        BaseSpecializedAgent["BaseSpecializedAgent"]
        AutonomousCodeImprover["AutonomousCodeImprover"]
        ExecutionAgent["ExecutionAgent"]
        ProductionCodeImprover["ProductionCodeImprover"]
        TuOrchestratorAgent["TuOrchestratorAgent"]
        ProductionSecurityFixer["ProductionSecurityFixer"]
        NotionAgent["NotionAgent"]
        ClaudeCodeOrchestratorAgent["ClaudeCodeOrchestratorAgent"]
        TuAgent["TuAgent"]
        ProductionCodeAgent["ProductionCodeAgent"]
        ProductionImprover["ProductionImprover"]
    end

    %% Spacer between groups
    Empty1[" "]

    %% Specialized & Workflow Agents
    subgraph Specialized_Workflow_Agents
        WorkflowConfigurationAgent["WorkflowConfigurationAgent"]
        SpecializedAgentRegistry["SpecializedAgentRegistry"]
        MonitoringAgent["MonitoringAgent"]
        DeploymentAgent["DeploymentAgent"]
        CodeEvaluatorAgent["CodeEvaluatorAgent"]
        VietnameseKaraokeAgent["VietnameseKaraokeAgent"]
        DataAnalysisAgent["DataAnalysisAgent"]
        WorkflowExecutionAgent["WorkflowExecutionAgent"]
        WorkflowMonitoringAgent["WorkflowMonitoringAgent"]
        MultiLanguageAnalyzer["MultiLanguageAnalyzer"]
        N8nAutomationAgent["N8nAutomationAgent"]
        DeploymentOrchestrationAgent["DeploymentOrchestrationAgent"]
        ResearchAgent["ResearchAgent"]
        CodeAgent["CodeAgent"]
        DataAgent["DataAgent"]
        TestingAgent["TestingAgent"]
    end

    Empty2[" "]

    %% Tools Used
    subgraph Tools_Used
        LangGraph["LangGraph"]
        LangChain["LangChain"]
        FastAPI["FastAPI"]
        Redis["Redis"]
        SQLAlchemy["SQLAlchemy"]
        Prometheus["Prometheus"]
        Opentelemetry["Opentelemetry"]
        Librosa["Librosa"]
        Soundfile["Soundfile"]
        Numpy["Numpy"]
        Scipy["Scipy"]
        YtDlp["yt-dlp"]
        FFmpeg["ffmpeg-python"]
        Click["Click"]
        Rich["Rich"]
        Typer["Typer"]
        Cryptography["Cryptography"]
        PyYAML["PyYAML"]
        JSONSchema["JSONSchema"]
        Marshmallow["Marshmallow"]
    end

    %% Hierarchy
    BaseAgent --> BaseSpecializedAgent
    BaseSpecializedAgent --> AutonomousCodeImprover
    BaseSpecializedAgent --> ExecutionAgent
    BaseSpecializedAgent --> ProductionCodeImprover
    BaseSpecializedAgent --> TuOrchestratorAgent
    BaseSpecializedAgent --> ProductionSecurityFixer
    BaseSpecializedAgent --> NotionAgent
    BaseSpecializedAgent --> ClaudeCodeOrchestratorAgent
    BaseSpecializedAgent --> TuAgent
    BaseSpecializedAgent --> ProductionCodeAgent
    BaseSpecializedAgent --> ProductionImprover

    SpecializedAgentRegistry --> WorkflowConfigurationAgent
    SpecializedAgentRegistry --> MonitoringAgent
    SpecializedAgentRegistry --> DeploymentAgent
    SpecializedAgentRegistry --> CodeEvaluatorAgent
    SpecializedAgentRegistry --> VietnameseKaraokeAgent
    SpecializedAgentRegistry --> DataAnalysisAgent
    SpecializedAgentRegistry --> WorkflowExecutionAgent
    SpecializedAgentRegistry --> WorkflowMonitoringAgent
    SpecializedAgentRegistry --> MultiLanguageAnalyzer
    SpecializedAgentRegistry --> N8nAutomationAgent
    SpecializedAgentRegistry --> DeploymentOrchestrationAgent
    SpecializedAgentRegistry --> ResearchAgent
    SpecializedAgentRegistry --> CodeAgent
    SpecializedAgentRegistry --> DataAgent
    SpecializedAgentRegistry --> TestingAgent

    %% Roles
    AutonomousCodeImprover -->|Code improvement| LangChain
    ExecutionAgent -->|Task execution| FastAPI
    ProductionCodeImprover -->|Production code improvement| LangGraph
    TuOrchestratorAgent -->|Workflow orchestration| LangGraph
    ProductionSecurityFixer -->|Security| Cryptography
    NotionAgent -->|Notion integration| FastAPI
    ClaudeCodeOrchestratorAgent -->|Code orchestration| LangChain
    TuAgent -->|Specialized orchestration| LangGraph
    ProductionCodeAgent -->|Production code| SQLAlchemy
    ProductionImprover -->|Quality improvement| Numpy

    WorkflowConfigurationAgent -->|Workflow config| PyYAML
    MonitoringAgent -->|Monitoring| Prometheus
    DeploymentAgent -->|Deployment| SQLAlchemy
    CodeEvaluatorAgent -->|Code evaluation| LangChain
    VietnameseKaraokeAgent -->|Karaoke| Librosa
    DataAnalysisAgent -->|Data analysis| Numpy
    WorkflowExecutionAgent -->|Workflow execution| FastAPI
    WorkflowMonitoringAgent -->|Workflow monitoring| Prometheus
    MultiLanguageAnalyzer -->|Language analysis| Numpy
    N8nAutomationAgent -->|Automation| FastAPI
    DeploymentOrchestrationAgent -->|Orchestration| SQLAlchemy
    ResearchAgent -->|Research| LangChain
    CodeAgent -->|Code tasks| LangChain
    DataAgent -->|Data tasks| Numpy
    TestingAgent -->|Testing| Pytest
```
