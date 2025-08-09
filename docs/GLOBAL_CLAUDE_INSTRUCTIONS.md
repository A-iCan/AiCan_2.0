# 🌐 GLOBAL INSTRUCTIONS FOR ALL CLAUDE INSTANCES

## CRITICAL: READ BEFORE ANY CODE GENERATION

### 🚨 MANDATORY SOLID ENFORCEMENT - NO EXCEPTIONS

**Every Claude instance working on this project MUST:**

1. **Check SOLID compliance BEFORE generating any code**
2. **Use existing modular components** from `/Users/nguythe/agent_capability_interfaces.py`
3. **Follow dependency injection patterns** from `/Users/nguythe/claude_agent.py`
4. **Validate with SOLID checker:** `/Users/nguythe/solid_compliance_validator.py`

### 📁 KEY FILES TO REFERENCE:

- `/Users/nguythe/CLAUDE.md` - Project overview with SOLID requirements
- `/Users/nguythe/MANDATORY_SOLID_WORKFLOW.md` - Workflow rules
- `/Users/nguythe/SOLID_CODE_GENERATION_ENFORCER.md` - Code generation rules
- `/Users/nguythe/solid_compliance_validator.py` - Validation tool
- `/Users/nguythe/agent_capability_interfaces.py` - Existing interfaces to extend
- `/Users/nguythe/claude_agent.py` - Base agent architecture
- `/Users/nguythe/AiCan_2.0/agent_persistence_system.py` - Persistence patterns

### 🏗️ MANDATORY CODE GENERATION WORKFLOW:

1. **ANALYZE EXISTING ARCHITECTURE:**
   - Check `/Users/nguythe/agent_capability_interfaces.py` for existing interfaces
   - Review `/Users/nguythe/claude_agent.py` for base patterns
   - Identify reusable components in `/Users/nguythe/AiCan_2.0/`

2. **DESIGN WITH SOLID:**
   ```
   Before writing code, I will ensure:
   ✓ Interfaces defined first (Interface Segregation)
   ✓ Single-responsibility classes (Single Responsibility)
   ✓ Extensible design (Open/Closed)
   ✓ Dependency injection (Dependency Inversion)
   ✓ Substitutable components (Liskov Substitution)
   ```

3. **GENERATE SOLID-COMPLIANT CODE:**
   ```python
   # MANDATORY STRUCTURE:
   from typing import Protocol
   
   # 1. Interface first
   class INewComponent(Protocol):
       def primary_action(self, input: Any) -> Any: pass
   
   # 2. Single-purpose implementation
   class NewComponent:
       def __init__(self, dependency: IDependency):  # Inject, don't instantiate
           self._dependency = dependency
   
   # 3. Factory pattern
   class ComponentFactory:
       @staticmethod
       def create(dependency: IDependency) -> INewComponent:
           return NewComponent(dependency)
   ```

4. **VALIDATE IMMEDIATELY:**
   ```bash
   python3 /Users/nguythe/solid_compliance_validator.py generated_file.py
   ```

5. **FIX VIOLATIONS BEFORE PRESENTING:**
   - If validator shows violations, fix them immediately
   - Never present code that fails SOLID validation
   - Reference existing patterns for corrections

### 🚫 FORBIDDEN CODE PATTERNS:

```python
# ❌ NEVER GENERATE:
class GodClass:  # Multiple responsibilities
    def process_data(self): pass
    def send_emails(self): pass
    def manage_users(self): pass

class TightlyCoupled:
    def __init__(self):
        self.db = Database()  # Direct instantiation
        self.api = APIClient()  # Concrete dependency

class FatInterface(Protocol):  # Too many unrelated methods
    def read(self): pass
    def write(self): pass
    def validate(self): pass
    def send(self): pass
```

### ✅ REQUIRED CODE PATTERNS:

```python
# ✅ ALWAYS GENERATE:
class IDataProcessor(Protocol):  # Specific interface
    def process(self, data: Any) -> Any: pass

class DataProcessor:  # Single responsibility
    def __init__(self, validator: IValidator):  # Dependency injection
        self._validator = validator

class ProcessorFactory:  # Factory pattern
    @staticmethod
    def create(validator: IValidator) -> IDataProcessor:
        return DataProcessor(validator)
```

### 🔄 INTEGRATION WITH EXISTING SYSTEM:

**ALWAYS extend existing interfaces:**
- Use `ICodeGenerator` from `agent_capability_interfaces.py`
- Extend `AgentState` enums from `claude_agent.py`
- Leverage `AgentPersistenceManager` from `agent_persistence_system.py`

**NEVER create duplicate interfaces:**
- Check existing codebase first
- Extend rather than recreate
- Maintain consistency with established patterns

### 💾 TOKEN EFFICIENCY RULES:

**SOLID code saves tokens by:**
- ✅ Generating correct architecture first time (no revisions)
- ✅ Easy testing (no complex mocking)
- ✅ Simple extensibility (no major refactoring)
- ✅ Clear boundaries (no debugging coupling issues)

**Non-SOLID code wastes tokens on:**
- ❌ Multiple revision cycles
- ❌ Refactoring tight coupling
- ❌ Testing difficulties
- ❌ Debugging god classes

### 📊 COMPLIANCE VERIFICATION:

**Before presenting ANY code, verify:**
```bash
# Run this command:
python3 /Users/nguythe/solid_compliance_validator.py your_file.py

# Expected result:
✅ SOLID COMPLIANCE: PASSED
   All principles satisfied
```

**If violations found:**
- Fix immediately
- Don't present until clean
- Reference existing patterns for solutions

---

## 🎯 SUMMARY FOR ALL CLAUDE INSTANCES:

1. **Read existing architecture** before coding
2. **Design with SOLID principles** from the start
3. **Use established interfaces** and patterns
4. **Validate compliance** before presenting
5. **Save tokens** by getting it right first time

**ENFORCEMENT:** Any code generation that violates SOLID principles is considered defective and must be immediately corrected.

**OBJECTIVE:** Build on our solid foundation rather than creating technical debt.