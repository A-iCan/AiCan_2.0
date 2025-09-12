#!/bin/bash

# Manage Fly.io Routing Gateway
case "$1" in
    start)
        echo "🚀 Starting routing gateway..."
        node fly-routing-gateway.js &
        node compromise-detection.js &
        echo "✅ Started"
        ;;
    stop)
        echo "🛑 Stopping routing gateway..."
        pkill -f "fly-routing-gateway.js"
        pkill -f "compromise-detection.js"
        echo "✅ Stopped"
        ;;
    restart)
        echo "🔄 Restarting routing gateway..."
        $0 stop
        sleep 2
        $0 start
        ;;
    status)
        echo "📊 Routing gateway status:"
        if pgrep -f "fly-routing-gateway.js" > /dev/null; then
            echo "✅ Gateway: Running"
        else
            echo "❌ Gateway: Stopped"
        fi
        
        if pgrep -f "compromise-detection.js" > /dev/null; then
            echo "✅ Detection: Running"
        else
            echo "❌ Detection: Stopped"
        fi
        
        curl -s http://localhost:3000/health | jq . 2>/dev/null || echo "❌ Health check failed"
        ;;
    logs)
        echo "📋 Recent logs:"
        tail -n 20 logs/gateway.log
        echo ""
        tail -n 20 logs/compromise-detection.log
        ;;
    force-compromise)
        echo "⚠️  Forcing compromise mode..."
        curl -X POST http://localhost:3000/force-compromise
        echo ""
        ;;
    reset-compromise)
        echo "🔄 Resetting compromise mode..."
        curl -X POST http://localhost:3000/reset-compromise
        echo ""
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|logs|force-compromise|reset-compromise}"
        exit 1
        ;;
esac
