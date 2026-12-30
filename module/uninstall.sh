#!/system/bin/sh
case "$0" in
  */*) MODDIR="$(cd "${0%/*}" 2>/dev/null && pwd -P)" ;;
  *) MODDIR="$(pwd -P)" ;;
esac

if [ -x "$MODDIR/opensshd.init" ]; then
  "$MODDIR/opensshd.init" stop >/dev/null 2>&1 || true
elif [ -r /data/ssh/sshd.pid ]; then
  pid="$(cat /data/ssh/sshd.pid 2>/dev/null)"
  case "$pid" in
    ''|*[!0-9]*) ;;
    *) [ "$pid" -gt 1 ] && kill "$pid" 2>/dev/null || true ;;
  esac
fi

if [ ! -e /data/ssh/KEEP_ON_UNINSTALL ]; then
  rm -rf /data/ssh
fi
