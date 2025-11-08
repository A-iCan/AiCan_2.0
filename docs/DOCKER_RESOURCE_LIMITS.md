# Docker Resource Limits Documentation
## AiCan 2.0 Container Resource Management

**Version:** 1.0  
**Date:** 2025-11-07  
**Authority:** SOP v24.1  
**Correlation ID:** `cursor-1-resource-limits-docs-20251107T085000Z`

---

## Overview

This document defines resource limits and requirements for all Docker containers in the AiCan 2.0 system. Resource limits prevent containers from consuming excessive CPU or memory, ensuring system stability and fair resource allocation.

---

## Resource Limit Strategy

### Principles
1. **Set Limits:** All production containers MUST have resource limits
2. **Set Requests:** Containers SHOULD have resource requests for scheduling
3. **Monitor Usage:** Track actual resource consumption vs. limits
4. **Right-size:** Adjust limits based on actual usage patterns

---

## Resource Limits by Service

### Agent Services

#### Research Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 512M
    reservations:
      cpus: '0.5'
      memory: 256M
```

**Rationale:**
- CPU: 1.0 core limit (research tasks are CPU-intensive)
- Memory: 512MB limit (sufficient for research operations)
- Request: 0.5 CPU, 256MB (ensures minimum resources)

**Actual Usage (Typical):**
- CPU: 0.3-0.7 cores average
- Memory: 200-400MB average

---

#### Code Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 512M
    reservations:
      cpus: '0.5'
      memory: 256M
```

**Rationale:**
- CPU: 1.0 core limit (code generation can be CPU-intensive)
- Memory: 512MB limit (sufficient for code operations)
- Request: 0.5 CPU, 256MB

**Actual Usage (Typical):**
- CPU: 0.2-0.6 cores average
- Memory: 180-350MB average

---

#### Data Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 768M
    reservations:
      cpus: '0.5'
      memory: 384M
```

**Rationale:**
- CPU: 1.0 core limit
- Memory: 768MB limit (data processing requires more memory)
- Request: 0.5 CPU, 384MB

**Actual Usage (Typical):**
- CPU: 0.4-0.8 cores average
- Memory: 300-600MB average

---

#### Testing Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 512M
    reservations:
      cpus: '0.25'
      memory: 256M
```

**Rationale:**
- CPU: 0.5 core limit (testing is less CPU-intensive)
- Memory: 512MB limit
- Request: 0.25 CPU, 256MB

**Actual Usage (Typical):**
- CPU: 0.1-0.3 cores average
- Memory: 150-300MB average

---

#### Deployment Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 512M
    reservations:
      cpus: '0.25'
      memory: 256M
```

**Rationale:**
- CPU: 0.5 core limit (deployment operations are I/O bound)
- Memory: 512MB limit
- Request: 0.25 CPU, 256MB

**Actual Usage (Typical):**
- CPU: 0.1-0.4 cores average
- Memory: 200-400MB average

---

#### Monitoring Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 256M
    reservations:
      cpus: '0.25'
      memory: 128M
```

**Rationale:**
- CPU: 0.5 core limit (monitoring is lightweight)
- Memory: 256MB limit (minimal memory footprint)
- Request: 0.25 CPU, 128MB

**Actual Usage (Typical):**
- CPU: 0.05-0.2 cores average
- Memory: 80-150MB average

---

#### Code Generation Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 512M
    reservations:
      cpus: '0.5'
      memory: 256M
```

**Rationale:**
- CPU: 1.0 core limit (code generation is CPU-intensive)
- Memory: 512MB limit
- Request: 0.5 CPU, 256MB

---

#### Code Analysis Agent
```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 512M
    reservations:
      cpus: '0.25'
      memory: 256M
```

**Rationale:**
- CPU: 0.5 core limit (analysis is less CPU-intensive)
- Memory: 512MB limit (needs memory for code analysis)
- Request: 0.25 CPU, 256MB

---

### Core Services

#### Agent Manager
```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 256M
    reservations:
      cpus: '0.25'
      memory: 128M
```

**Rationale:**
- CPU: 0.5 core limit (orchestration is lightweight)
- Memory: 256MB limit (minimal memory footprint)
- Request: 0.25 CPU, 128MB

---

#### Redis
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 512M
    reservations:
      cpus: '0.5'
      memory: 256M
```

**Rationale:**
- CPU: 1.0 core limit (Redis can be CPU-intensive)
- Memory: 512MB limit (sufficient for caching)
- Request: 0.5 CPU, 256MB

---

#### PostgreSQL
```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 2G
    reservations:
      cpus: '1.0'
      memory: 1G
```

**Rationale:**
- CPU: 2.0 core limit (database operations are CPU-intensive)
- Memory: 2GB limit (database needs significant memory)
- Request: 1.0 CPU, 1GB

---

#### Prometheus
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'
      memory: 1G
    reservations:
      cpus: '0.5'
      memory: 512M
```

**Rationale:**
- CPU: 1.0 core limit
- Memory: 1GB limit (metrics storage requires memory)
- Request: 0.5 CPU, 512MB

---

#### Grafana
```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 512M
    reservations:
      cpus: '0.25'
      memory: 256M
```

**Rationale:**
- CPU: 0.5 core limit (visualization is lightweight)
- Memory: 512MB limit
- Request: 0.25 CPU, 256MB

---

## Resource Monitoring

### Metrics to Track

1. **CPU Usage:**
   - Average CPU usage per container
   - Peak CPU usage
   - CPU throttling events

2. **Memory Usage:**
   - Average memory usage per container
   - Peak memory usage
   - OOM (Out of Memory) kills

3. **Resource Efficiency:**
   - Utilization percentage (usage / limit)
   - Waste percentage (unused resources)

### Monitoring Tools

**Prometheus Queries:**
```promql
# CPU usage percentage
rate(container_cpu_usage_seconds_total[5m]) * 100

# Memory usage percentage
container_memory_usage_bytes / container_spec_memory_limit_bytes * 100

# CPU throttling
rate(container_cpu_cfs_throttled_seconds_total[5m])
```

**Grafana Dashboards:**
- Container Resource Usage
- Resource Limits vs. Actual Usage
- Resource Efficiency Metrics

---

## Right-Sizing Guidelines

### When to Increase Limits

1. **Consistent High Usage:**
   - CPU usage > 80% of limit for > 1 hour
   - Memory usage > 80% of limit for > 1 hour

2. **Performance Degradation:**
   - Increased latency
   - Timeout errors
   - Throttling events

3. **Scaling Requirements:**
   - Increased workload
   - New features requiring more resources

### When to Decrease Limits

1. **Consistent Low Usage:**
   - CPU usage < 30% of limit consistently
   - Memory usage < 50% of limit consistently

2. **Cost Optimization:**
   - Reduce costs without performance impact
   - Free up resources for other services

---

## Best Practices

### 1. Set Realistic Limits
- ✅ DO: Set limits based on actual usage patterns
- ❌ DON'T: Set limits too high (waste resources) or too low (cause throttling)

### 2. Monitor Continuously
- ✅ DO: Track resource usage over time
- ❌ DON'T: Set and forget limits

### 3. Test Limits
- ✅ DO: Load test with production-like workloads
- ❌ DON'T: Assume limits are correct without testing

### 4. Document Changes
- ✅ DO: Document why limits were changed
- ❌ DON'T: Change limits without documentation

### 5. Review Regularly
- ✅ DO: Review limits quarterly
- ❌ DON'T: Let limits become outdated

---

## Emergency Procedures

### Container OOM Kill

**Symptoms:**
- Container restarts frequently
- Logs show "OOMKilled" status
- Application errors

**Response:**
1. Check memory usage: `docker stats`
2. Increase memory limit by 25-50%
3. Investigate memory leaks
4. Monitor for improvement

### CPU Throttling

**Symptoms:**
- Slow application performance
- High CPU wait times
- Throttling metrics > 0

**Response:**
1. Check CPU usage: `docker stats`
2. Increase CPU limit if needed
3. Optimize application code
4. Consider horizontal scaling

---

## References

- [Docker Compose Resource Limits](https://docs.docker.com/compose/compose-file/deploy/#resources)
- [Docker Resource Management](https://docs.docker.com/config/containers/resource_constraints/)
- [Prometheus Container Metrics](https://prometheus.io/docs/guides/node-exporter/)

---

**Document Maintained By:** Cursor 1  
**Last Updated:** 2025-11-07T08:50:00Z  
**SOP Version:** v24.1

