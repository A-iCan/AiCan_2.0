# Agent Capacity Configuration

## Overview

This document explains the agent capacity configuration system used in `agents/registry.json`.

## What is Agent Capacity?

**Capacity** represents the maximum number of concurrent tasks that the orchestrator may assign to an agent. It controls the parallelization and workload distribution across the agent fleet.

### Key Concepts

- **Capacity Value**: An integer representing the maximum concurrent task slots per agent
- **Orchestrator Assignment**: The orchestrator uses capacity values to determine how many tasks to assign
- **Local Throttling**: Lower capacity values provide local throttling to prevent agent overload

## Current Configuration

The current configuration sets all agents to **capacity: 99**, effectively removing local throttling:

```json
{
  "CU3": { "capacity": 99 },
  "CC": { "capacity": 99 },
  "spark-agent": { "capacity": 99 }
}
```

### Why Capacity 99?

Setting capacity to 99 allows agents to operate at maximum throughput by:
- Removing artificial concurrency limits
- Enabling the orchestrator to assign tasks based on actual system resources
- Relying on external safety mechanisms (DevLab sandbox rules, CI gates) for throttling

## Safety Considerations

### External Safety Mechanisms

With high capacity values, safety is maintained through:

1. **DevLab Sandbox Rules**: Runtime environment constraints and resource limits
2. **CI/CD Gates**: Pipeline checks that prevent overload and validate changes
3. **System Monitoring**: Resource utilization tracking and alerting
4. **Rate Limiting**: API and external service rate limits

### When to Use High Capacity

High capacity (99) is appropriate when:
- You have robust external safety mechanisms in place
- System resources can handle concurrent workloads
- DevLab sandbox provides adequate isolation
- CI gates validate changes before deployment

## Recommended Values

### Development Environment
- **High Capacity (99)**: For maximum flexibility and rapid iteration
- Trade-off: Relies on external safety mechanisms

### Production Environment
- **Conservative Capacity (3-10)**: For predictable behavior and resource management
- **Medium Capacity (10-30)**: For balanced throughput and safety
- Trade-off: May limit throughput but provides built-in throttling

## Reverting to Previous Capacities

To revert from high capacity values to safer defaults:

1. Edit `agents/registry.json`
2. Update capacity values for each agent:

```json
{
  "agents": {
    "CU3": {
      "capacity": 5,
      ...
    },
    "CC": {
      "capacity": 5,
      ...
    },
    "spark-agent": {
      "capacity": 3,
      ...
    }
  }
}
```

3. Commit and deploy the change
4. Monitor agent performance and adjust as needed

### Recommended Starting Values

For production environments, consider these conservative starting points:
- **CU3** (Red Team): capacity: 3-5 (security audits are resource-intensive)
- **CC** (Claude Code): capacity: 5-10 (deployment and automation tasks)
- **spark-agent**: capacity: 3-5 (general purpose tasks)

## Monitoring and Adjustment

After changing capacity values:

1. **Monitor Resource Usage**: CPU, memory, and I/O metrics
2. **Track Task Queue Depth**: Identify bottlenecks
3. **Measure Response Times**: Ensure SLA compliance
4. **Review Error Rates**: Detect capacity-related failures
5. **Iterate**: Adjust capacity based on observed behavior

## Best Practices

1. **Start Conservative**: Begin with lower capacity and scale up
2. **Validate Changes**: Test capacity changes in DevLab before production
3. **Document Decisions**: Record rationale for capacity values
4. **Monitor Continuously**: Set up alerts for resource exhaustion
5. **Review Regularly**: Capacity needs evolve with system growth

## Related Documentation

- `/docs/AGENT_DEPLOYMENT_GUIDE.md` - Agent deployment procedures
- `/DevAge/coordination/README.md` - Agent coordination patterns
- SOP v13 - Standard operating procedures for agent management

---

**Last Updated**: 2025-10-27  
**Version**: 1.0
