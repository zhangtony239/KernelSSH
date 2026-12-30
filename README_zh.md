# KernelSSH (SSH for KernelSU Next)

[English](README.md) | **简体中文**

基于 OpenSSH 10.3p1 + OpenSSL 3.6.2 + Rsync 3.4.2 预编译二进制（来自 `SSHforMagisk` v0.27）构建的 **KernelSU Next 原生无挂载模块**。

## 改动说明

原始 `SSHforMagisk` 使用旧版 Magisk `install.sh` + `system/` 挂载，且内置的 `sshd` 硬编码了 `/system/usr/libexec/ssh-core/sshd-session` 与 `sshd-auth` 路径，因此在未安装元模块（metamodule）的 KernelSU Next 上无法工作。

改造后：
- **零 `system/` 修改、无需元模块**：附带 `skip_mount`，所有二进制、动态库和 wrapper 均位于模块目录（`$MODDIR/bin`、`lib`、`libexec`）。
- **原生 `customize.sh` + 根级 `service.sh`**：替换旧版 `install.sh`。
- **修复 OpenSSH 10.x 分离二进制路径**：`opensshd.init` 与 `bin/sshd` wrapper 通过 `-o SshdSessionPath=...` 与 `-o SshdAuthPath=...` 指定 `$MODDIR/libexec/` 下的对应二进制，并设置 `LD_LIBRARY_PATH="$MODDIR/lib"`，不污染系统或用户 shell 环境。
- **安装后即启动 `sshd`**：
  - 支持热安装（`KSU_HAS_HOT_INSTALL=true`）时，通过 `hotinstall.sh` 无重启立即切换并启动 `sshd`。
  - 不支持热安装时，在 `customize.sh`（`BOOTMODE=true`）内直接启动 `sshd`；重启后由 `service.sh` 从 `/data/adb/modules/ssh` 自动拉起。
- **修复 `authorized_keys` 属主**：安装时同步 `chown 2000:2000 /data/ssh/shell/.ssh/authorized_keys`，避免 `StrictModes` 拒绝 `shell` 登录。
- **附带 `action.sh`**：可在 KernelSU Next 管理器点击「操作」按钮启停 `sshd`。
- **保留 `/data/ssh` 兼容**：模块 `id` 保持为 `ssh`，移除原 Magisk `updateJson` 防止管理器误覆盖回旧版。

## 目录结构

```text
KernelSSH/
├── module/          # 模块脚本、配置与元数据（纳入版本控制）
├── build.py         # 打包与校验脚本（仅依赖 Python 标准库）
├── dist/            # 构建产物输出目录（已被 .gitignore 忽略）
├── .gitattributes   # 强制脚本与配置保持 LF 换行
└── .gitignore
```

## 使用方法

1. 在 KernelSU Next 管理器中刷入 `dist/KernelSSH_v0.27-ksun.zip`（或从 Releases 下载）。
2. 将公钥写入 `/data/ssh/root/.ssh/authorized_keys` 或 `/data/ssh/shell/.ssh/authorized_keys`（权限 `600`，分别属主 `root` / `shell`）。
3. 连接：`ssh root@<设备IP>` 或 `ssh shell@<设备IP>`（默认禁用密码登录）。
4. 手动控制：
   - `/data/adb/modules/ssh/opensshd.init {start|stop|restart|status}`
   - 如需禁止开机/安装后自启，创建 `/data/ssh/no-autostart`。
   - 卸载时默认删除 `/data/ssh`，创建 `/data/ssh/KEEP_ON_UNINSTALL` 可保留数据。

## 构建

预编译的 `arch/` 二进制不在仓库里，打包时需从 `SSHforMagisk_*.zip`（或包含 `arch/` 的目录/zip）提取。把 zip 放到仓库根目录后直接跑：

```powershell
uv run --no-project python build.py
```

也可以手动指定路径：

```powershell
uv run --no-project python build.py --source path\to\SSHforMagisk_27.zip
```

产物在 `dist/KernelSSH_v0.27-ksun.zip`。
