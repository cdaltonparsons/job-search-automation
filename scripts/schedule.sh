#!/bin/zsh
# Manage the daily launchd job for the pipeline.
#
#   scripts/schedule.sh install     # run daily at RUN_HOUR:RUN_MINUTE (re-run after changing the time)
#   scripts/schedule.sh uninstall   # stop scheduling
#   scripts/schedule.sh status      # is it loaded? when did it last run?
#   scripts/schedule.sh run-now     # trigger a run immediately, exactly as launchd would
#
# Why launchd and not cron: if the Mac is asleep at run time, launchd runs the job
# when it wakes up. cron just skips it.

RUN_HOUR=7
RUN_MINUTE=0

LABEL="local.jobsearch.daily"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

case "$1" in
  install)
    chmod +x "$PROJECT_DIR/scripts/run_daily.sh"
    mkdir -p "$HOME/Library/LaunchAgents" "$PROJECT_DIR/logs"
    # Generated here (not committed) because launchd needs absolute paths for this machine.
    cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PROJECT_DIR/scripts/run_daily.sh</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$PROJECT_DIR</string>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key>
    <integer>$RUN_HOUR</integer>
    <key>Minute</key>
    <integer>$RUN_MINUTE</integer>
  </dict>
  <!-- Catches anything that fails before run_daily.sh starts its own log -->
  <key>StandardOutPath</key>
  <string>$PROJECT_DIR/logs/launchd.log</string>
  <key>StandardErrorPath</key>
  <string>$PROJECT_DIR/logs/launchd.log</string>
</dict>
</plist>
EOF
    launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null  # unload the old version, if any
    launchctl bootstrap "$DOMAIN" "$PLIST" && \
      printf "Installed: runs daily at %02d:%02d. Logs go to %s/logs/\n" $RUN_HOUR $RUN_MINUTE "$PROJECT_DIR"
    ;;
  uninstall)
    launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null
    rm -f "$PLIST"
    echo "Uninstalled."
    ;;
  status)
    if launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1; then
      echo "Loaded. Last exit code: $(launchctl print "$DOMAIN/$LABEL" | awk -F'= ' '/last exit code/ {print $2}')"
      latest=$(ls -t "$PROJECT_DIR"/logs/*_*.log 2>/dev/null | head -1)
      [ -n "$latest" ] && echo "Latest log: $latest" && tail -3 "$latest"
    else
      echo "Not installed."
    fi
    ;;
  run-now)
    launchctl kickstart "$DOMAIN/$LABEL" && echo "Started. Follow along with: tail -f \$(ls -t logs/*_*.log | head -1)"
    ;;
  *)
    echo "Usage: $0 {install|uninstall|status|run-now}"
    exit 1
    ;;
esac
