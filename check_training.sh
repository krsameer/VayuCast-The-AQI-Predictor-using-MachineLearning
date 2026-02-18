#!/bin/bash
# VayuCast Premium Training Progress Checker

echo "🌤️  VayuCast Premium Training - Progress Report"
echo "=================================================================="
echo ""

# Check if training process is running
PID_FILE="/home/user/aq_predictor/training_pid.txt"
LOG_FILE="/home/user/aq_predictor/premium_training.log"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p $PID > /dev/null 2>&1; then
        echo "✅ Status: RUNNING (PID: $PID)"
        
        # Get CPU and memory usage
        CPU_MEM=$(ps -p $PID -o %cpu,%mem | tail -1)
        echo "💻 Resource Usage: CPU/Memory = $CPU_MEM"
        
        # Calculate runtime
        START_TIME=$(ps -p $PID -o lstart= | xargs -I {} date -d "{}" +%s)
        CURRENT_TIME=$(date +%s)
        RUNTIME=$((CURRENT_TIME - START_TIME))
        HOURS=$((RUNTIME / 3600))
        MINUTES=$(((RUNTIME % 3600) / 60))
        SECONDS=$((RUNTIME % 60))
        
        echo "⏰ Running for: ${HOURS}h ${MINUTES}m ${SECONDS}s"
        echo ""
        
        # Analyze log file for progress
        echo "📊 Training Progress:"
        echo "-----------------------------------"
        
        # Count completed models
        COMPLETED_MODELS=$(grep -c "✅ Best params:" "$LOG_FILE" 2>/dev/null || echo "0")
        echo "   Models completed: $COMPLETED_MODELS / 5"
        
        # Show current activity
        CURRENT_MODEL=$(tail -50 "$LOG_FILE" | grep -E "^[0-9]️⃣" | tail -1)
        if [ ! -z "$CURRENT_MODEL" ]; then
            echo "   Current: $CURRENT_MODEL"
        fi
        
        # Check for fitting progress
        FITTING_LINE=$(tail -5 "$LOG_FILE" | grep "Fitting.*folds" | tail -1)
        if [ ! -z "$FITTING_LINE" ]; then
            echo "   $FITTING_LINE"
        fi
        
        echo ""
        
        # Estimate progress percentage
        if [ "$COMPLETED_MODELS" -eq "0" ]; then
            echo "📈 Progress: ~5-10% (Model 1 in progress)"
            echo "⏳ Estimated remaining: 2-2.5 hours"
        elif [ "$COMPLETED_MODELS" -eq "1" ]; then
            echo "📈 Progress: ~20% (Model 2 starting)"
            echo "⏳ Estimated remaining: 1.5-2 hours"
        elif [ "$COMPLETED_MODELS" -eq "2" ]; then
            echo "📈 Progress: ~40% (Model 3 starting)"
            echo "⏳ Estimated remaining: 1-1.5 hours"
        elif [ "$COMPLETED_MODELS" -eq "3" ]; then
            echo "📈 Progress: ~60% (Model 4 starting)"
            echo "⏳ Estimated remaining: 40-60 minutes"
        elif [ "$COMPLETED_MODELS" -eq "4" ]; then
            echo "📈 Progress: ~80% (Model 5 starting)"
            echo "⏳ Estimated remaining: 20-30 minutes"
        elif [ "$COMPLETED_MODELS" -ge "5" ]; then
            echo "📈 Progress: ~95% (Creating ensemble)"
            echo "⏳ Estimated remaining: 5-10 minutes"
        fi
        
    else
        echo "❌ Status: STOPPED (Process not found)"
        echo ""
        echo "Last log entries:"
        tail -10 "$LOG_FILE"
    fi
else
    echo "⚠️  No training process ID file found"
fi

echo ""
echo "=================================================================="
echo "💡 Commands:"
echo "   View live log: tail -f $LOG_FILE"
echo "   Check progress: bash check_training.sh"
echo "   Stop training: kill \$(cat $PID_FILE)"
echo "=================================================================="
