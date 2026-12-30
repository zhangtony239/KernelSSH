#!/system/bin/sh
# Executed immediately after hot-install when KSU_HAS_HOT_INSTALL=true.
case "$0" in
  */*) MODDIR="$(cd "${0%/*}" 2>/dev/null && pwd -P)" ;;
  *) MODDIR="$(pwd -P)" ;;
esac

if [ -f /data/ssh/no-autostart ]; then
  exit 0
fi

"$MODDIR/opensshd.init" restart
