# AiCan 2.0 Production Operations Guide

## Overview
This guide provides comprehensive instructions for operating, monitoring, and maintaining the AiCan 2.0 production system.

## System Architecture

### Core Components
- **Tu Agent Supervisor** - Primary approval authority with full system access
- **Production Hardening Agent** - Enterprise reliability and security
- **Enhanced Monitoring** - Real-time system metrics and health tracking  
- **Circuit Breakers** - Automatic failure protection
- **Rate Limiters** - System overload prevention
- **Alert System** - Automated issue detection and notification

### Current Status
- **Production Readiness Score**: 92.7/100 - PRODUCTION READY
- **Health Score**: 83.3% - Healthy
- **Circuit State**: Closed (Operational)
- **Security**: 77.3% (Improved from 34.7%)
- **Reliability**: 100%

## Daily Operations

### System Health Check
```bash
# Check system health
python3 production_monitoring_dashboard.py --once

# Validate all systems
python3 production_readiness_certificate.py --quick

# Check for alerts
python3 automated_alert_system.py --check
```

### Monitoring Commands
```bash
# Real-time dashboard
python3 production_monitoring_dashboard.py

# Advanced monitoring with predictive analytics
python3 advanced_monitoring_system.py --trends

# Check predictive alerts
python3 advanced_monitoring_system.py --alerts
```

### Security Operations
```bash
# Security scan
python3 scripts/fast_security_scan.py

# Security remediation
python3 security_remediation_system.py --scan

# Check database permissions
find data -name "*.db" -exec ls -la {} \;
```

## Deployment Procedures

### Production Deployment
1. **Pre-deployment Validation**
   ```bash
   python3 test_deployment_agent_88.py
   python3 comprehensive_integration_tests.py
   ```

2. **Security Validation**  
   ```bash
   python3 security_remediation_system.py
   python3 scripts/fast_security_scan.py
   ```

3. **Production Hardening Activation**
   ```bash
   python3 activate_production_hardening.py
   ```

4. **Post-deployment Verification**
   ```bash
   python3 production_readiness_certificate.py
   python3 disaster_recovery_procedures.py --verify
   ```

### CI/CD Pipeline
```bash
# Full pipeline
python3 ci_cd_automation_system.py

# Fast pipeline (critical stages only)
python3 ci_cd_automation_system.py --fast

# Validation only
python3 ci_cd_automation_system.py --validate
```

## Backup and Recovery

### Automated Backup
```bash
# Fast backup (essential files only)
./scripts/fast_backup.sh

# Full system backup
./scripts/automated_backup.sh
```

### Disaster Recovery
```bash
# Assess system damage
python3 disaster_recovery_procedures.py --assess

# Verify recovery capability
python3 disaster_recovery_procedures.py --verify

# Full disaster recovery (use with caution)
python3 disaster_recovery_procedures.py
```

## Troubleshooting

### Common Issues

#### High Response Times
1. Check system load: `python3 production_monitoring_dashboard.py --once`
2. Review circuit breaker status
3. Check for resource exhaustion
4. Scale horizontally if needed

#### Security Alerts
1. Run security scan: `python3 scripts/fast_security_scan.py`
2. Review hardcoded secrets
3. Check file permissions: `find data -name "*.db" -exec ls -la {} \;`
4. Run remediation: `python3 security_remediation_system.py`

#### Service Failures
1. Check health status: `python3 production_monitoring_dashboard.py --once`
2. Review alert system: `python3 automated_alert_system.py --check`
3. Restart services: `python3 activate_production_hardening.py`
4. Verify recovery: `python3 disaster_recovery_procedures.py --verify`

### Log Locations
- **Production Logs**: `logs/production/`
- **Agent Logs**: `logs/agents/`
- **Health Reports**: `health_reports/`
- **Security Reports**: `reports/`
- **Backup Logs**: `logs/production/backup_*.log`

## Performance Optimization

### System Performance
- **Current Response Time**: ~0.036 seconds
- **Health Score**: 83.3%
- **Circuit Breakers**: 3 active (API, database, file operations)
- **Rate Limiters**: 2 active

### Optimization Commands
```bash
# Performance analysis
python3 advanced_monitoring_system.py --trends

# System cleanup
./scripts/fast_backup.sh  # Includes cleanup

# Database optimization
find data -name "*.db" -exec sqlite3 {} "VACUUM;" \;
```

## Security Best Practices

### Access Control
- Database files: 600 permissions (owner only)
- Sensitive files: 600 permissions
- Environment variables for secrets
- Regular security scans

### Security Monitoring
```bash
# Daily security check
python3 scripts/fast_security_scan.py

# Security remediation check
python3 security_remediation_system.py --scan

# Audit logs review
tail -f logs/production/alerts.jsonl
```

## Emergency Procedures

### System Down
1. **Immediate Response**
   ```bash
   python3 disaster_recovery_procedures.py --assess
   python3 activate_production_hardening.py
   ```

2. **Verification**
   ```bash
   python3 production_monitoring_dashboard.py --once
   python3 automated_alert_system.py --check
   ```

3. **Recovery Validation**
   ```bash
   python3 comprehensive_integration_tests.py
   python3 production_readiness_certificate.py
   ```

### Data Loss
1. **Stop all services**
2. **Assess damage**: `python3 disaster_recovery_procedures.py --assess`
3. **Restore from backup**: `python3 disaster_recovery_procedures.py`
4. **Verify integrity**: `python3 comprehensive_integration_tests.py`

## Contact Information

### Escalation Chain
1. **Level 1**: Automated systems (alerts, circuit breakers)
2. **Level 2**: Tu Agent Supervisor (approval authority)
3. **Level 3**: User intervention required

### Support Resources
- Operations Guide: `OPERATIONS_GUIDE.md`
- Security Policy: `SECURITY.md`
- Production Certificate: Latest `PRODUCTION_READINESS_CERTIFICATE_*.json`
- System Reports: `reports/` directory

## Maintenance Schedule

### Daily
- System health check
- Security scan
- Backup verification
- Alert review

### Weekly  
- Full system backup
- Performance analysis
- Security audit
- Certificate renewal check

### Monthly
- Disaster recovery test
- System optimization
- Security policy review
- Documentation updates

---

**Last Updated**: August 7, 2025  
**System Version**: AiCan 2.0 Production  
**Operations Guide Version**: 1.0