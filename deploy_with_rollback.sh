#!/bin/bash
# Zero-regression deployment with automatic rollback
# ADSM Framework Deployment Pipeline

HEALTH_URL="http://localhost:5000/health"
ROLLBACK_THRESHOLD=5
BACKUP_DIR="../adsm_backups"
APP_SCRIPT="adsm_framework.py"

deploy() {
    echo "🚀 Deploying new version..."

    # Create backup directory if it doesn't exist
    mkdir -p $BACKUP_DIR

    # Backup current version with timestamp
    BACKUP_NAME="backup_$(date +%s)"
    echo "📦 Creating backup: $BACKUP_NAME"
    cp -r . "$BACKUP_DIR/$BACKUP_NAME"

    # Deploy new code (if pulling from git)
    if [ -d ".git" ]; then
        echo "📥 Pulling latest changes..."
        git pull origin $(git branch --show-current)
    fi

    # Install/update dependencies
    if [ -f "requirements.txt" ]; then
        echo "📚 Installing dependencies..."
        pip install -q -r requirements.txt
    fi

    # Run tests before deployment
    echo "🧪 Running zero-regression tests..."
    if [ -f "test_zero_regression.py" ]; then
        python3 -m pytest test_zero_regression.py -v
        TEST_RESULT=$?
        if [ $TEST_RESULT -ne 0 ]; then
            echo "❌ Tests failed! Rolling back..."
            rollback "$BACKUP_NAME"
            exit 1
        fi
    fi

    # Restart service (if applicable)
    if pgrep -f "$APP_SCRIPT" > /dev/null; then
        echo "🔄 Restarting service..."
        pkill -f "python3 $APP_SCRIPT"
        sleep 2
        nohup python3 $APP_SCRIPT > /dev/null 2>&1 &
    fi

    # Health check (if health endpoint exists)
    echo "🏥 Running health checks..."
    sleep 3
    ERRORS=0

    for i in {1..10}; do
        if curl -f $HEALTH_URL > /dev/null 2>&1; then
            echo "✅ Health check $i/10 passed"
        else
            ERRORS=$((ERRORS + 1))
            echo "⚠️  Health check $i/10 failed"
        fi
        sleep 1
    done

    if [ $ERRORS -gt $ROLLBACK_THRESHOLD ]; then
        echo "❌ Deployment failed! Too many health check failures ($ERRORS/$ROLLBACK_THRESHOLD)"
        rollback "$BACKUP_NAME"
        exit 1
    else
        echo "✅ Deployment successful!"
        echo "📊 Health check passed: $((10 - ERRORS))/10"

        # Clean old backups (keep last 5)
        cleanup_old_backups
    fi
}

rollback() {
    BACKUP_NAME=$1
    echo "🔄 Rolling back to: $BACKUP_NAME"

    if [ -d "$BACKUP_DIR/$BACKUP_NAME" ]; then
        # Stop current version
        pkill -f "python3 $APP_SCRIPT"

        # Restore backup
        cp -r "$BACKUP_DIR/$BACKUP_NAME/"* .

        # Restart with backup version
        if [ -f "$APP_SCRIPT" ]; then
            nohup python3 $APP_SCRIPT > /dev/null 2>&1 &
        fi

        echo "✅ Rollback completed"
    else
        echo "❌ Backup not found: $BACKUP_NAME"
        exit 1
    fi
}

cleanup_old_backups() {
    echo "🧹 Cleaning old backups (keeping last 5)..."
    cd $BACKUP_DIR
    ls -t | tail -n +6 | xargs -r rm -rf
    cd - > /dev/null
    echo "✅ Cleanup completed"
}

status() {
    echo "📊 ADSM Framework Status:"
    echo "========================"

    if pgrep -f "$APP_SCRIPT" > /dev/null; then
        echo "✅ Service: Running"
        echo "   PID: $(pgrep -f "$APP_SCRIPT")"
    else
        echo "❌ Service: Not running"
    fi

    if [ -d ".git" ]; then
        echo "📌 Branch: $(git branch --show-current)"
        echo "📝 Commit: $(git log -1 --oneline)"
    fi

    echo "📦 Backups: $(ls -l $BACKUP_DIR 2>/dev/null | grep -c ^d) available"
}

# Main command handler
case "$1" in
    deploy)
        deploy
        ;;
    rollback)
        if [ -z "$2" ]; then
            echo "Usage: $0 rollback <backup_name>"
            echo "Available backups:"
            ls -t $BACKUP_DIR
            exit 1
        fi
        rollback "$2"
        ;;
    status)
        status
        ;;
    cleanup)
        cleanup_old_backups
        ;;
    *)
        echo "Usage: $0 {deploy|rollback|status|cleanup}"
        echo ""
        echo "Commands:"
        echo "  deploy   - Deploy latest version with automatic rollback on failure"
        echo "  rollback - Manually rollback to a specific backup"
        echo "  status   - Show current deployment status"
        echo "  cleanup  - Remove old backups (keep last 5)"
        exit 1
        ;;
esac
