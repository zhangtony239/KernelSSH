#!/system/bin/sh
# Executed in late_start service mode after boot completes.
case "$0" in
  */*) MODDIR="$(cd "${0%/*}" 2>/dev/null && pwd -P)" ;;
  *) MODDIR="$(pwd -P)" ;;
esac

if [ -f /data/ssh/no-autostart ]; then
  exit 0
fi

"$MODDIR/opensshd.init" start
