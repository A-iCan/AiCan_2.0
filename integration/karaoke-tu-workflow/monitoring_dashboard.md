
# Vietnamese Karaoke Tu Agent Monitoring Dashboard

## Real-time Metrics
- Current Active Sessions: {{active_sessions}}
- Processing Queue Length: {{queue_length}}
- Average Processing Time: {{avg_processing_time}}s
- Error Rate: {{error_rate}}%

## Tu Agent Status
- Approval Queue: {{tu_approval_queue}}
- Auto-approved Today: {{auto_approved_count}}
- Manual Interventions: {{manual_intervention_count}}
- System Health: {{system_health}}

## Resource Usage
- CPU Usage: {{cpu_usage}}%
- Memory Usage: {{memory_usage}}%
- YouTube API Quota: {{api_quota_used}}/{{api_quota_limit}}
- Database Connections: {{db_connections}}/{{db_pool_size}}

## Recent Activity
{{#recent_requests}}
- [{{timestamp}}] {{request_type}} - {{status}} ({{processing_time}}s)
{{/recent_requests}}

## Alerts
{{#active_alerts}}
⚠️ {{alert_type}}: {{alert_message}} (Since: {{alert_start}})
{{/active_alerts}}
