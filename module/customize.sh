#!/system/bin/sh
# KernelSU / KernelSU Next / APatch / Magisk v20.4+ compatible installer.
# Mountless: keeps all binaries and libraries under $MODPATH with skip_mount
# so no /system overlay or metamodule is required.

ui_print "*******************************"
ui_print "   OpenSSH for KernelSU Next   "
ui_print "*******************************"

case "$ARCH" in
  arm|arm64|x86|x64) ;;
  *) abort "! Unsupported architecture: $ARCH" ;;
esac

ZIP_ARCH="$ARCH"
[ "$ZIP_ARCH" = "x64" ] && ZIP_ARCH="x86_64"

if [ -n "$API" ] && [ "$API" -lt 24 ]; then
  abort "! Android 7.0 (API 24) or higher is required (current: API $API)"
fi

ui_print "[1/6] Preparing module directories"
rm -rf "$MODPATH/system"
mkdir -p "$MODPATH/bin" "$MODPATH/lib" "$MODPATH/libexec"
touch "$MODPATH/skip_mount"

ui_print "[2/6] Installing binaries and libraries for $ZIP_ARCH"
if [ ! -d "$MODPATH/arch/$ZIP_ARCH/lib" ] || [ ! -d "$MODPATH/arch/$ZIP_ARCH/bin" ]; then
  abort "! Missing prebuilt binaries for $ZIP_ARCH"
fi
mv "$MODPATH/arch/$ZIP_ARCH/lib/"* "$MODPATH/lib/" || abort "! Failed to install libraries"
mv "$MODPATH/arch/$ZIP_ARCH/bin/"* "$MODPATH/libexec/" || abort "! Failed to install binaries"
rm -rf "$MODPATH/arch"

ui_print "[3/6] Installing wrapper scripts"
mv "$MODPATH/common/wrapper" "$MODPATH/libexec/wrapper" || abort "! Failed to install wrapper"
for f in scp sftp sftp-server ssh ssh-keygen sshd rsync; do
  ln -sf "../libexec/wrapper" "$MODPATH/bin/$f"
done

ui_print "[4/6] Configuring /data/ssh"
mkdir -p /data/ssh /data/ssh/root/.ssh /data/ssh/shell/.ssh

if [ -f /data/ssh/sshd_config ]; then
  ui_print "  Found existing /data/ssh/sshd_config, keeping it"
else
  ui_print "  Installing default /data/ssh/sshd_config"
  mv "$MODPATH/common/sshd_config" /data/ssh/sshd_config || abort "! Failed to install sshd_config"
fi
rm -rf "$MODPATH/common"

for home in /data/ssh/root /data/ssh/shell; do
  mkdir -p "$home/.ssh"
  [ -f "$home/.ssh/authorized_keys" ] || touch "$home/.ssh/authorized_keys"
done

ui_print "[5/6] Setting permissions and SELinux contexts"
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm_recursive "$MODPATH/libexec" 0 0 0755 0755
set_perm_recursive "$MODPATH/lib" 0 0 0755 0644
set_perm "$MODPATH/opensshd.init" 0 0 0755
set_perm "$MODPATH/service.sh" 0 0 0755
set_perm "$MODPATH/hotinstall.sh" 0 0 0755
set_perm "$MODPATH/action.sh" 0 0 0755
set_perm "$MODPATH/uninstall.sh" 0 0 0755
set_perm /data/ssh/sshd_config 0 0 0600

chown -h 0:0 "$MODPATH/bin/"* 2>/dev/null || true
chcon -h u:object_r:system_file:s0 "$MODPATH/bin/"* 2>/dev/null || true

chown 0:0 /data/ssh/root /data/ssh/root/.ssh /data/ssh/root/.ssh/authorized_keys
chown 2000:2000 /data/ssh/shell /data/ssh/shell/.ssh /data/ssh/shell/.ssh/authorized_keys
chmod 700 /data/ssh/root /data/ssh/root/.ssh /data/ssh/shell /data/ssh/shell/.ssh
chmod 600 /data/ssh/root/.ssh/authorized_keys /data/ssh/shell/.ssh/authorized_keys

if [ -f /data/ssh/no-autostart ]; then
  ui_print "[6/6] /data/ssh/no-autostart found; skipping auto-start"
elif [ "$KSU_HAS_HOT_INSTALL" = "true" ]; then
  export MODULE_HOT_INSTALL_REQUEST=true
  export MODULE_HOT_RUN_SCRIPT=hotinstall.sh
  ui_print "[6/6] Hot-install enabled: sshd will start immediately without reboot"
elif [ "$BOOTMODE" = "true" ]; then
  ui_print "[6/6] Starting sshd immediately"
  if "$MODPATH/opensshd.init" restart </dev/null >/dev/null 2>&1; then
    ui_print "  sshd is now running"
  else
    ui_print "  ! Warning: sshd failed to start now; check /data/ssh/sshd_config"
  fi
else
  ui_print "[6/6] Recovery mode detected; sshd will start on next boot"
fi

ui_print "- Remember to add your public key to:"
ui_print "  /data/ssh/root/.ssh/authorized_keys"
ui_print "  /data/ssh/shell/.ssh/authorized_keys"
