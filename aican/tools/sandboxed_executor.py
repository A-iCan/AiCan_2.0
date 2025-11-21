62
​
63 name: str
64 description: str
65 tool_type: ToolType
66 security_level: SecurityLevel
67 default_mode: ExecutionMode = ExecutionMode.DRY_RUN
68​
69 # OpenAPI-style schema
70 parameters: Dict[str, Any] = field(default_factory=dict)
71 response_schema: Dict[str, Any] = field(default_factory=dict)
72​
73 # Execution configuration
74 timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))
75 requires_approval: bool = False
76 allowed_paths: List[str] = field(default_factory=list)
77 forbidden_commands: List[str] = field(default_factory=list)
78 environment_vars: Dict[str, str] = field(default_factory=dict)
79​
80​
81@dataclass
82class ExecutionRequest:
83 """Request for tool execution."""
84​
85 tool_name: str
86 parameters: Dict[str, Any]
87 mode: ExecutionMode = ExecutionMode.DRY_RUN
88 working_directory: Optional[str] = None
89 environment: Dict[str, str] = field(default_factory=dict)
90 timeout: Optional[timedelta] = None
91 correlation_id: Optional[str] = None
92​
93​
94@dataclass
95class ExecutionResult:
96 """Structured result from tool execution."""
97​
98 success: bool
99 exit_code: int
100 stdout: str
101 stderr: str
102 execution_time: float
103 mode: ExecutionMode
104​
105 # Structured outputs
106 files_created: List[str] = field(default_factory=list)
107 files_modified: List[str] = field(default_factory=list)
108 files_deleted: List[str] = field(default_factory=list)
109​
110 # Metadata
111 sandbox_id: Optional[str] = None
112 resource_usage: Dict[str, Any] = field(default_factory=dict)
113 security_warnings: List[str] = field(default_factory=list)
114​
115 # Error information
116 error_type: Optional[str] = None
117 error_details: Optional[str] = None
118​
119​
120class SecurityChecker:
121 """Enhanced security checker for command validation with shell integration."""
122
123 def __init__(self):
124 self.shell_detector = create_shell_integration()
125 self.logger = logging.getLogger(__name__)
126
127 # Legacy dangerous commands for backward compatibility
128 self.dangerous_commands = {