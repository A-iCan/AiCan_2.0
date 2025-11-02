# S2 Terminal Coordination Protocol
## AiCan Fly Multi-Terminal Development

### 🎯 Overview
The S2 (Second Terminal) coordination system manages multiple terminals working on AiCan Fly development to prevent conflicts and ensure efficient collaboration.

### 🔧 Quick Start

```bash
# Initialize coordination (run once)
cd .claude/s2
python3 s2 setup

# Start as Production Validator (Terminal 1)
python3 s2 start terminal-1 --role production_validator

# Start as Local Cleanup (Terminal 2) 
python3 s2 start terminal-2 --role local_cleanup

# Check coordination status
python3 s2 status
```

### 👥 Terminal Roles

#### 🌐 Production Validator (`production_validator`)
**Responsibilities:**
- Test Vercel production deployment: `https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app`
- Validate API endpoints: `/api/flights/search`, `/api/bookings`, `/auth`
- Monitor production performance and availability
- Report production issues via S2 bus

**Key Tasks:**
- Continuous production health checks
- End-to-end booking flow testing
- JWT authentication validation
- Performance monitoring

#### 🧹 Local Cleanup (`local_cleanup`)
**Responsibilities:**
- Identify and terminate conflicting local processes
- Clean up multiple server instances on ports 3000, 3001, 3007, 3008
- Manage npm dev server conflicts
- Restart clean local development environment

**Key Tasks:**
- Process conflict resolution
- Port cleanup and management
- Local development environment reset
- Build and dependency cleanup

#### 🎯 Coordinator (`coordinator`)
**Responsibilities:**
- Orchestrate workflow between terminals
- Prevent duplicate work on same endpoints
- Share status updates and task assignments
- Monitor overall development progress

**Key Tasks:**
- Terminal heartbeat monitoring
- Task delegation and status tracking
- Cross-terminal communication
- Workflow optimization

#### 🧪 Tester (`tester`)
**Responsibilities:**
- Continuous API endpoint testing
- Automated regression testing
- Load testing and performance validation
- Test result reporting

**Key Tasks:**
- API endpoint health checks
- Automated test suite execution
- Performance benchmarking
- Error detection and reporting

### 📊 Current Status Dashboard

#### 🟢 Production Environment
- **URL**: https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app
- **Status**: ✅ Deployed and accessible
- **Features**: JWT auth, Duffel API, booking system
- **Last Validated**: Needs continuous monitoring

#### 🔴 Local Environment Issues
- **Multiple server conflicts** on ports 3000, 3007, 3008
- **Process conflicts** between npm dev and fly/start scripts
- **Resource conflicts** causing development instability
- **Cleanup Required**: High priority

#### 📋 Coordination Tasks

| Task | Priority | Assigned To | Status | Description |
|------|----------|-------------|---------|-------------|
| `cleanup_local_servers` | 8/10 | `local_cleanup` | ⏳ Available | Clean up conflicting local servers |
| `validate_production` | 9/10 | `production_validator` | ⏳ Available | Test Vercel production deployment |
| `coordinate_development` | 7/10 | `coordinator` | ⏳ Available | Orchestrate terminal workflows |
| `monitor_api_endpoints` | 6/10 | `tester` | ⏳ Available | Continuous API testing |

### 🚀 Execution Protocol

#### Phase 1: Environment Stabilization
1. **Terminal 2** claims `cleanup_local_servers` task
2. **Terminal 1** claims `validate_production` task
3. Both terminals execute in parallel
4. Status updates shared via S2 message bus

#### Phase 2: Coordinated Development
1. Clean local environment established
2. Production validation completed
3. Coordinated feature development begins
4. Continuous monitoring and testing

### 📨 S2 Message Bus Protocol

#### Message Types:
- `terminal_startup`: Terminal comes online
- `task_claimed`: Task ownership established
- `task_status_update`: Progress reporting
- `coordination_request`: Cross-terminal communication
- `cleanup_status`: Local cleanup progress
- `validation_result`: Production test results

#### Communication Flow:
```
Terminal 1 (Production) ←→ S2 Message Bus ←→ Terminal 2 (Local Cleanup)
                          ↕
                    Coordination System
                          ↕
                    Task Board & Registry
```

### 🛠️ Troubleshooting

#### Common Issues:
1. **Port conflicts**: Use `lsof -i :3000` to identify blocking processes
2. **Message bus errors**: Check `.claude/s2/message_bus.jsonl` permissions
3. **Task assignment conflicts**: Clear task board with `s2 setup`
4. **Terminal not responding**: Check heartbeat in terminal registry

#### Resolution Steps:
1. Kill all existing processes: `pkill -f "npm\|node\|fly"`
2. Clean port assignments: `lsof -ti:3000 | xargs kill -9`
3. Reinitialize S2: `python3 s2 setup`
4. Restart with role assignment: `python3 s2 start terminal-X --role <role>`

### 📈 Success Metrics

#### Coordination Success:
- ✅ Zero duplicate work on same endpoints
- ✅ Clean handoff between production and local testing
- ✅ Real-time status sharing between terminals
- ✅ Efficient task distribution and completion

#### Development Success:
- ✅ Production deployment validated and stable
- ✅ Local development environment conflict-free
- ✅ API endpoints tested and functional
- ✅ Booking flow end-to-end validated

### 🎯 Next Steps

1. **Immediate**: Start both terminals with assigned roles
2. **Short-term**: Complete cleanup and validation tasks
3. **Medium-term**: Establish continuous monitoring
4. **Long-term**: Expand to additional development workflows

---

**S2 Command Reference:**
```bash
# Status and monitoring
python3 s2 status                    # Show all terminals and tasks
python3 s2 tasks --available         # Show available tasks
python3 s2 tasks --mine              # Show my assigned tasks

# Communication
python3 s2 message terminal-1 status '{"action": "ready"}'

# Terminal management
python3 s2 start <id> --role <role>  # Start coordination
Ctrl+C                               # Stop coordination gracefully
```