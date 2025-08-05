#!/bin/bash
# Tu Agent Automated Maintenance Script
# Runs daily at 2 AM

cd /Users/nguythe/AiCan_2.0

# Run maintenance
python3 -c "
import asyncio
from tu_agent_notion_optimizer import OptimizedTuNotionIntegration

async def run():
    optimizer = OptimizedTuNotionIntegration()
    result = await optimizer.perform_maintenance()
    print(f'Maintenance completed: {result}')

asyncio.run(run())
" >> /Users/nguythe/AiCan_2.0/logs/tu_maintenance.log 2>&1

# Rotate logs if they get too large
if [ -f /Users/nguythe/AiCan_2.0/logs/tu_maintenance.log ]; then
    size=$(du -m /Users/nguythe/AiCan_2.0/logs/tu_maintenance.log | cut -f1)
    if [ $size -gt 10 ]; then
        mv /Users/nguythe/AiCan_2.0/logs/tu_maintenance.log /Users/nguythe/AiCan_2.0/logs/tu_maintenance.log.old
    fi
fi
