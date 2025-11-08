#!/bin/bash
echo "🏃 Running health check manually..."
/Users/nguythe/AiCan_2.0/monitoring/daily_health_check.sh
echo "📊 Generating summary..."
cd /Users/nguythe/AiCan_2.0 && python /Users/nguythe/AiCan_2.0/monitoring/send_health_summary.py
echo "✅ Manual check complete!"
