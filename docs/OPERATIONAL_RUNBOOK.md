# 🚀 AiCan 2.0 Operational Runbook

**System Status:** ✅ VALIDATED (88/88 - 100%)  
**Version:** 2.0.1  
**Last Updated:** August 7, 2025

---

## 📋 Quick Reference

### 🔗 **System URLs**
- **Main Application:** `http://localhost:8080`
- **Health Check:** `http://localhost:8080/health`
- **Metrics:** `http://localhost:9090/metrics`
- **Grafana Dashboard:** `http://localhost:3000`
- **Admin Dashboard:** `http://localhost:8080/admin`

### 🆘 **Emergency Contacts**
- **System Administrator:** [REPLACE_WITH_ADMIN_EMAIL]
- **Development Team:** [REPLACE_WITH_DEV_TEAM_EMAIL]
- **Infrastructure Team:** [REPLACE_WITH_INFRA_TEAM_EMAIL]
- **On-Call Rotation:** [REPLACE_WITH_ONCALL_CONTACT]

---

## 🚀 Deployment Procedures

### **Standard Production Deployment**

#### Prerequisites Check
```bash
# 1. Run system validation
./scripts/deployment-verification.sh

# 2. Verify 88-test suite passes
python3 comprehensive_88_test_suite.py

# Expected output: ✅ SYSTEM READY (100%)
```

#### Docker Compose Deployment
```bash
# 1. Update environment variables
cp .env.production .env
# Edit .env with actual secrets and credentials

# 2. Deploy production stack
docker-compose -f docker-compose.production.yml up -d

# 3. Verify deployment
docker-compose -f docker-compose.production.yml ps
```

#### Kubernetes Deployment
```bash
# 1. Create namespace
kubectl create namespace aican-system

# 2. Apply configuration
kubectl apply -f production-deployment.yml

# 3. Verify pods
kubectl get pods -n aican-system
kubectl get services -n aican-system
```

### **Rollback Procedures**

#### Docker Rollback
```bash
# 1. Stop current deployment
docker-compose -f docker-compose.production.yml down

# 2. Restore from backup
./scripts/restore-backup.sh <BACKUP_FILE>

# 3. Deploy previous version
docker-compose -f docker-compose.production.yml up -d
```

#### Kubernetes Rollback
```bash
# 1. Check deployment history
kubectl rollout history deployment/aican-production -n aican-system

# 2. Rollback to previous version
kubectl rollout undo deployment/aican-production -n aican-system

# 3. Monitor rollback
kubectl rollout status deployment/aican-production -n aican-system
```

---

## 🔍 Monitoring & Health Checks

### **System Health Monitoring**

#### Automated Health Checks
```bash
# Run comprehensive health check
python3 monitoring/health-check-service.py

# Start continuous monitoring (60s intervals)
python3 monitoring/health-check-service.py --continuous --interval=60
```

#### Manual Health Verification
```bash
# 1. System resources
curl http://localhost:8080/health/system

# 2. Database connectivity
curl http://localhost:8080/health/database

# 3. Agent status
curl http://localhost:8080/health/agents

# 4. External APIs
curl http://localhost:8080/health/external
```

### **Performance Monitoring**

#### Key Metrics to Monitor
- **CPU Usage:** < 80% sustained
- **Memory Usage:** < 85% sustained  
- **Disk Usage:** < 90% sustained
- **Response Time:** < 500ms average
- **Error Rate:** < 1% of requests
- **Agent Uptime:** > 99.9%

#### Grafana Dashboards
- **System Overview:** Main system health and performance
- **Agent Performance:** Individual agent metrics
- **Database Metrics:** PostgreSQL and Redis performance
- **Application Metrics:** Business logic performance
- **Security Metrics:** Authentication and security events

---

## 🛠️ Troubleshooting Guide

### **Common Issues**

#### 🔴 **System Not Responding**
```bash
# 1. Check system resources
htop
df -h

# 2. Check container status
docker-compose ps
# or
kubectl get pods -n aican-system

# 3. Check logs
docker-compose logs aican-core
# or  
kubectl logs deployment/aican-production -n aican-system

# 4. Restart if necessary
docker-compose restart aican-core
# or
kubectl rollout restart deployment/aican-production -n aican-system
```

#### 🟡 **High Memory Usage**
```bash
# 1. Identify memory-intensive processes
docker stats
# or
kubectl top pods -n aican-system

# 2. Check for memory leaks
curl http://localhost:8080/health/memory

# 3. Restart affected services
docker-compose restart <service-name>
```

#### 🟠 **Database Connection Issues**
```bash
# 1. Check database status
docker-compose exec postgres pg_isready
docker-compose exec redis redis-cli ping

# 2. Check connection pool
curl http://localhost:8080/health/database/connections

# 3. Restart database if needed
docker-compose restart postgres redis
```

#### 🔵 **Agent Not Running**
```bash
# 1. Check agent processes
ps aux | grep -E "(tu_agent|email_agent|deployment_agent)"

# 2. Check agent logs
tail -f /app/logs/agents/*.log

# 3. Restart specific agent
curl -X POST http://localhost:8080/admin/agents/restart/<agent_name>
```

### **Log Analysis**

#### Important Log Locations
- **Application Logs:** `/app/logs/aican.log`
- **Agent Logs:** `/app/logs/agents/`
- **Health Check Logs:** `/app/logs/health-monitor.log`
- **Backup Logs:** `/backups/logs/`
- **System Logs:** `/var/log/syslog`

#### Log Analysis Commands
```bash
# Recent errors
tail -n 100 /app/logs/aican.log | grep ERROR

# Performance issues
grep "slow" /app/logs/aican.log | tail -20

# Agent activity
grep "agent" /app/logs/aican.log | tail -50

# Security events
grep -E "(auth|login|security)" /app/logs/audit.log
```

---

## 🔒 Security Procedures

### **Security Monitoring**

#### Daily Security Checks
```bash
# 1. Check authentication logs
grep -E "(failed|unauthorized)" /app/logs/audit.log | tail -20

# 2. Verify SSL certificates
openssl x509 -in /app/ssl/cert.pem -text -noout | grep "Not After"

# 3. Check for security updates
apt list --upgradable | grep -i security
```

#### Security Incident Response
1. **Isolate affected systems:** Stop/isolate compromised containers
2. **Preserve evidence:** Copy relevant logs before cleanup
3. **Assess impact:** Determine scope of potential breach
4. **Notify stakeholders:** Alert security team and management
5. **Implement fixes:** Apply security patches and updates
6. **Monitor:** Increased monitoring for 48-72 hours

### **Access Management**

#### User Access Review
```bash
# List active sessions
curl http://localhost:8080/admin/sessions

# Review user permissions
curl http://localhost:8080/admin/users/permissions

# Check API key usage
curl http://localhost:8080/admin/api-keys/usage
```

---

## 💾 Backup & Recovery

### **Automated Backup System**

#### Daily Backup Process
```bash
# Manual backup execution
./scripts/automated-backup.sh

# Setup automated backups (runs daily at 2 AM)
./scripts/setup-cron-backup.sh

# Check backup status
ls -la /backups/ | tail -10
```

#### Backup Verification
```bash
# Verify latest backup
tar -tzf /backups/aican_backup_<TIMESTAMP>.tar.gz

# Check backup integrity
sha256sum -c /backups/aican_backup_<TIMESTAMP>.tar.gz.sha256
```

### **Disaster Recovery**

#### Complete System Recovery
```bash
# 1. Prepare clean environment
docker-compose down
docker system prune -a -f

# 2. Restore from backup
./scripts/restore-backup.sh /backups/aican_backup_<TIMESTAMP>.tar.gz

# 3. Verify restoration
python3 comprehensive_88_test_suite.py

# 4. Start services
docker-compose -f docker-compose.production.yml up -d
```

#### Partial Recovery (Database Only)
```bash
# 1. Stop application
docker-compose stop aican-core

# 2. Restore database
docker-compose exec postgres psql -U aican -d postgres -c "DROP DATABASE IF EXISTS aican_prod;"
docker-compose exec postgres psql -U aican -d postgres -c "CREATE DATABASE aican_prod;"
docker-compose exec postgres pg_restore -U aican -d aican_prod /backups/postgres.sql

# 3. Restart application  
docker-compose start aican-core
```

---

## 📊 Performance Optimization

### **Performance Tuning**

#### Database Optimization
```bash
# PostgreSQL performance analysis
docker-compose exec postgres psql -U aican -d aican_prod -c "
SELECT schemaname,tablename,attname,n_distinct,correlation 
FROM pg_stats 
WHERE schemaname = 'public' 
ORDER BY n_distinct DESC LIMIT 10;"

# Redis memory usage
docker-compose exec redis redis-cli info memory
```

#### Application Performance
```bash
# Check response times
curl -w "@curl-format.txt" -s -o /dev/null http://localhost:8080/health

# Memory profiling
curl http://localhost:8080/admin/profile/memory

# CPU profiling
curl http://localhost:8080/admin/profile/cpu
```

### **Scaling Procedures**

#### Horizontal Scaling (Docker Compose)
```bash
# Scale application instances
docker-compose -f docker-compose.production.yml up -d --scale aican-core=3

# Verify load balancing
curl http://localhost:8080/admin/instances
```

#### Vertical Scaling (Resource Limits)
```yaml
# Update docker-compose.production.yml
services:
  aican-core:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G
```

---

## 📈 Capacity Planning

### **Resource Monitoring**

#### Current Capacity Metrics
- **CPU Capacity:** Monitor sustained usage > 70%
- **Memory Capacity:** Monitor when > 80% used
- **Disk Capacity:** Monitor when > 85% used
- **Network Bandwidth:** Monitor for saturation
- **Database Connections:** Monitor pool usage

#### Growth Planning
```bash
# Historical usage analysis
./scripts/capacity-analysis.sh --period=30days

# Projected resource needs
./scripts/capacity-planning.sh --growth-rate=20%
```

---

## 🔄 Maintenance Procedures

### **Regular Maintenance Tasks**

#### Daily Tasks
- [ ] Review system health dashboard
- [ ] Check backup completion status
- [ ] Monitor error logs for new issues
- [ ] Verify all agents are running
- [ ] Check disk space usage

#### Weekly Tasks
- [ ] Review performance metrics and trends
- [ ] Update security patches
- [ ] Clean up old log files
- [ ] Verify backup restoration process
- [ ] Review user access and permissions

#### Monthly Tasks
- [ ] Comprehensive security audit
- [ ] Performance optimization review
- [ ] Capacity planning assessment
- [ ] Update dependencies and libraries
- [ ] Disaster recovery drill

### **Maintenance Windows**

#### Planned Maintenance
```bash
# 1. Enable maintenance mode
curl -X POST http://localhost:8080/admin/maintenance/enable

# 2. Perform maintenance tasks
./scripts/maintenance.sh

# 3. Disable maintenance mode
curl -X POST http://localhost:8080/admin/maintenance/disable
```

---

## 📞 Escalation Procedures

### **Severity Levels**

#### 🔴 **Critical (P1)** - System Down
- **Response Time:** 15 minutes
- **Escalation:** Immediate notification to all stakeholders
- **Actions:** All hands-on deck, implement emergency procedures

#### 🟠 **High (P2)** - Major Feature Broken
- **Response Time:** 1 hour
- **Escalation:** Notify on-call engineer and team lead
- **Actions:** Work around if possible, implement fix within 4 hours

#### 🟡 **Medium (P3)** - Minor Feature Issue
- **Response Time:** 4 hours
- **Escalation:** Standard team notification
- **Actions:** Schedule fix within next business day

#### 🟢 **Low (P4)** - Enhancement/Non-Critical
- **Response Time:** 24 hours
- **Escalation:** Log in backlog
- **Actions:** Schedule for next development cycle

---

## 📚 Additional Resources

### **Documentation Links**
- [System Architecture](./ARCHITECTURE.md)
- [API Documentation](./API_REFERENCE.md)
- [Security Guide](./SECURITY_GUIDE.md)
- [Development Guide](./DEVELOPMENT_GUIDE.md)
- [User Manual](./USER_MANUAL.md)

### **External Resources**
- **Docker Documentation:** https://docs.docker.com/
- **Kubernetes Documentation:** https://kubernetes.io/docs/
- **PostgreSQL Documentation:** https://www.postgresql.org/docs/
- **Redis Documentation:** https://redis.io/documentation
- **Grafana Documentation:** https://grafana.com/docs/

---

## 🔄 Runbook Updates

This runbook should be updated whenever:
- New procedures are implemented
- System architecture changes
- New tools or integrations are added
- Incident response procedures are modified
- Performance baselines change

**Last Review Date:** August 7, 2025  
**Next Review Due:** September 7, 2025  
**Document Owner:** Operations Team

---

*This operational runbook is a living document. Please contribute improvements and updates as the system evolves.*