#!/bin/zsh
# One scheduled run of the job-search pipeline. launchd calls this (see scripts/schedule.sh).
# - Writes this run's output to logs/YYYY-MM-DD_HHMM.log
# - Shows a macOS notification if the run fails
# - Deletes logs older than 30 days

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$PROJECT_DIR/logs"
LOG_FILE="$LOG_DIR/$(date +%Y-%m-%d_%H%M).log"
mkdir -p "$LOG_DIR"
cd "$PROJECT_DIR" || exit 1

echo "=== Run started $(date) ===" >> "$LOG_FILE"
# -u = unbuffered, so the log fills in live (useful with `tail -f`)
"$PROJECT_DIR/.venv/bin/python" -u main.py >> "$LOG_FILE" 2>&1
exit_code=$?
echo "=== Run finished $(date), exit code $exit_code ===" >> "$LOG_FILE"

if [ $exit_code -ne 0 ]; then
  if grep -q "ant auth login" "$LOG_FILE"; then
    message="Claude sign-in expired. Run: ant auth login"
  else
    message="Pipeline failed (exit $exit_code). See logs/$(basename "$LOG_FILE")"
  fi
  osascript -e "display notification \"$message\" with title \"Job Search\" sound name \"Basso\""
fi

find "$LOG_DIR" -name "*.log" -mtime +30 -delete
exit $exit_code
