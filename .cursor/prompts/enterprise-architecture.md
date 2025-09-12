# Enterprise Architecture Development Prompt

## Context
You are working in an enterprise-grade development environment with:
- Google SRE patterns (Error Budgets, Circuit Breakers, SLI/SLO)
- AWS Well-Architected Framework (6 pillars)
- Microsoft Enterprise Automation (Power Automate workflows)
- Salesforce Service Cloud (Einstein Analytics, Omni-Channel)
- Terminal collaboration and task synchronization

## SOLID Principles Enforcement
MANDATORY: All code must strictly follow SOLID principles:
- Single Responsibility: Each class has one reason to change
- Open/Closed: Open for extension, closed for modification
- Liskov Substitution: Subtypes must be substitutable for base types
- Interface Segregation: Many specific interfaces over general-purpose
- Dependency Inversion: Depend on abstractions, not concretions

## Code Generation Requirements
1. Always start with interface definitions
2. Implement dependency injection patterns
3. Create factory classes for object creation
4. Include comprehensive error handling
5. Add structured logging for observability
6. Implement health checks and metrics
7. Follow enterprise security practices
8. Include unit tests with high coverage

## Integration Points
- Use /bin/enterprise-coordination-hub for system coordination
- Integrate with /services/synergy-hub for terminal collaboration
- Follow /bin/sre-monitor patterns for reliability
- Implement /bin/salesforce-incident-response for automated incident handling

Generate code that seamlessly integrates with this enterprise ecosystem.
