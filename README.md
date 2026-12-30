# KernelSSH (SSH for KernelSU Next)

**English** | [简体中文](README_zh.md)

A mountless **KernelSU Next** module bundling OpenSSH 10.3p1, OpenSSL 3.6.2, and Rsync 3.4.2 (repacked from `SSHforMagisk` v0.27).

## What Changed

The upstream `SSHforMagisk` package relies on the legacy Magisk `install.sh` installer and `system/` mounting, and its `sshd` binaries have `/system/usr/libexec/ssh-core/sshd-session` and `sshd-auth` hardcoded. On KernelSU Next without a metamodule, it neither installs nor runs.

Key changes:
- **No `system/` modifications, no metamodule required**: Ships with `skip_mount`; all binaries, libraries, and wrappers live inside the module directory (`$MODDIR/bin`, `lib`, `libexec`).
- **Native `customize.sh` + root-level `service.sh`**: Replaces legacy `install.sh`.
- **OpenSSH 10.x split-binary paths fixed**: `opensshd.init` and the `bin/sshd` wrapper pass `-o SshdSessionPath=...` and `-o SshdAuthPath=...` pointing at `$MODDIR/libexec/`, and set `LD_LIBRARY_PATH="$MODDIR/lib"` only for those processes without polluting the system or user shell environment.
- **Starts `sshd` right after install**:
  - When hot-install is available (`KSU_HAS_HOT_INSTALL=true`), `hotinstall.sh` switches in and starts `sshd` without a reboot.
  - Otherwise, `customize.sh` starts `sshd` directly in `BOOTMODE=true`, and `service.sh` brings it up from `/data/adb/modules/ssh` on subsequent boots.
- **`authorized_keys` ownership fix**: Ensures `chown 2000:2000 /data/ssh/shell/.ssh/authorized_keys` during install so `StrictModes` does not reject `shell` logins.
- **Includes `action.sh`**: Toggle `sshd` directly from the KernelSU Next Manager Action button.
- **Preserves `/data/ssh` compatibility**: Keeps `id=ssh` and removes the upstream Magisk `updateJson` so the manager does not offer to overwrite it with the legacy package.

## Repository Layout

```text
KernelSSH/
├── module/          # Module scripts, configs, and metadata
├── build.py         # Repack and verification script (stdlib only)
├── dist/            # Build output directory (gitignored)
├── .gitattributes   # Enforces LF line endings for scripts and configs
└── .gitignore
```

## Usage

1. Flash `dist/KernelSSH_v0.27-ksun.zip` in KernelSU Next Manager (or download from Releases).
2. Add your public key to `/data/ssh/root/.ssh/authorized_keys` or `/data/ssh/shell/.ssh/authorized_keys` (mode `600`, owned by `root` / `shell`).
3. Connect with `ssh root@<device-ip>` or `ssh shell@<device-ip>` (password authentication is disabled by default).
4. Manual control:
   - `/data/adb/modules/ssh/opensshd.init {start|stop|restart|status}`
   - Create `/data/ssh/no-autostart` to disable auto-start on install/boot.
   - Uninstall removes `/data/ssh` unless `/data/ssh/KEEP_ON_UNINSTALL` exists.

## Build

Prebuilt `arch/` binaries are not tracked in git. Drop `SSHforMagisk_*.zip` into the repo root and run:

```powershell
uv run --no-project python build.py
```

Or point to a zip / directory containing `arch/`:

```powershell
uv run --no-project python build.py --source path\to\SSHforMagisk_27.zip
```

Output is written to `dist/KernelSSH_v0.27-ksun.zip`.
