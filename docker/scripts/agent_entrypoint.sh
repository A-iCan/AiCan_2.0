#!/bin/bash
set -e

# Wait for Redis to be ready
echo "Waiting for Redis..."
while ! nc -z ${REDIS_URL#redis://} 6379; do
  sleep 1
done
echo "Redis is ready!"

# Export environment variables for Python
export AGENT_TYPE=${AGENT_TYPE}
export AGENT_PORT=${AGENT_PORT}
export REDIS_URL=${REDIS_URL}
export LOG_LEVEL=${LOG_LEVEL}
export MAX_CONCURRENT_TASKS=${MAX_CONCURRENT_TASKS}

# Configure agent-specific settings
case "$AGENT_TYPE" in
  "research")
    export MAX_MEMORY_MB=512
    export MAX_CPU_PERCENT=50
    ;;
  "code"|"code_generation")
    export MAX_MEMORY_MB=512
    export MAX_CPU_PERCENT=60
    ;;
  "data")
    export MAX_MEMORY_MB=768
    export MAX_CPU_PERCENT=70
    ;;
  "testing"|"test_generation")
    export MAX_MEMORY_MB=512
    export MAX_CPU_PERCENT=50
    ;;
  "deployment")
    export MAX_MEMORY_MB=512
    export MAX_CPU_PERCENT=40
    ;;
  "monitoring"|"remote_monitoring")
    export MAX_MEMORY_MB=256
    export MAX_CPU_PERCENT=30
    ;;
  *)
    export MAX_MEMORY_MB=512
    export MAX_CPU_PERCENT=50
    ;;
esac

# Create agent config
cat > /tmp/agent_config.json <<EOF
{
  "$AGENT_TYPE": {
    "port": $AGENT_PORT,
    "enabled": true,
    "max_concurrent_tasks": $MAX_CONCURRENT_TASKS,
    "auto_restart": true,
    "restart_delay": 5,
    "health_check_interval": 30,
    "resource_limits": {
      "max_memory_mb": $MAX_MEMORY_MB,
      "max_cpu_percent": $MAX_CPU_PERCENT
    }
  }
}
EOF

# Run the agent with the specific type
echo "Starting $AGENT_TYPE agent on port $AGENT_PORT..."
exec python -m aican.deployment.autonomous_agent_system --config /tmp/agent_config.json --agents $AGENT_TYPE
