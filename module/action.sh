#!/system/bin/sh
# Toggle sshd when tapping Action in KernelSU Next Manager.
case "$0" in
  */*) MODDIR="$(cd "${0%/*}" 2>/dev/null && pwd -P)" ;;
  *) MODDIR="$(pwd -P)" ;;
esac

if "$MODDIR/opensshd.init" status >/dev/null 2>&1; then
  "$MODDIR/opensshd.init" stop
else
  "$MODDIR/opensshd.init" start
fi
