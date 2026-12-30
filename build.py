"""Build a mountless KernelSU Next module zip from module/ and prebuilt arch/ binaries."""

from __future__ import annotations

import argparse
import hashlib
import posixpath
import stat
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
DEFAULT_OUTPUT = DIST_DIR / "KernelSSH_v0.27-ksun.zip"
MODULE_DIR = ROOT / "module"

EXEC_NAMES = {
    "customize.sh",
    "service.sh",
    "hotinstall.sh",
    "action.sh",
    "uninstall.sh",
    "opensshd.init",
    "common/wrapper",
    "META-INF/com/google/android/update-binary",
}

TEXT_SUFFIXES = {".sh", ".init", ".prop", ".md"}
TEXT_NAMES = {
    "common/wrapper",
    "common/sshd_config",
    "META-INF/com/google/android/update-binary",
    "META-INF/com/google/android/updater-script",
}


def make_zip_info(arcname: str, mode: int, is_dir: bool = False) -> zipfile.ZipInfo:
    if is_dir and not arcname.endswith("/"):
        arcname += "/"
    info = zipfile.ZipInfo(arcname)
    info.date_time = (2026, 1, 1, 0, 0, 0)
    info.create_system = 3  # Unix
    info.compress_type = zipfile.ZIP_STORED if is_dir else zipfile.ZIP_DEFLATED
    file_type = stat.S_IFDIR if is_dir else stat.S_IFREG
    info.external_attr = (file_type | mode) << 16
    return info


def is_text_entry(arcname: str) -> bool:
    return arcname in TEXT_NAMES or Path(arcname).suffix in TEXT_SUFFIXES


def normalize_lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def add_dir_entries(seen_dirs: set[str], zout: zipfile.ZipFile, arcname: str) -> None:
    parent = posixpath.dirname(arcname)
    parts: list[str] = []
    while parent:
        parts.append(parent)
        parent = posixpath.dirname(parent)
    for d in reversed(parts):
        d_entry = d + "/"
        if d_entry not in seen_dirs:
            seen_dirs.add(d_entry)
            zout.writestr(make_zip_info(d_entry, 0o755, is_dir=True), b"")


def resolve_source(explicit: Path | None) -> Path:
    if explicit is not None:
        if not explicit.exists():
            raise FileNotFoundError(f"Source not found: {explicit}")
        return explicit

    candidates = sorted(ROOT.glob("SSHforMagisk_*.zip"))
    if candidates:
        return candidates[-1]

    local_arch = ROOT / "arch"
    if local_arch.is_dir():
        return local_arch

    raise FileNotFoundError(
        "No prebuilt arch/ source found. Pass --source <SSHforMagisk_*.zip or arch/ dir>."
    )


def iter_arch_files(source: Path) -> dict[str, bytes]:
    """Read all arch/<abi>/{bin,lib}/* entries from a zip archive or directory."""
    files: dict[str, bytes] = {}
    if source.is_file():
        with zipfile.ZipFile(source, "r") as zin:
            for info in sorted(zin.infolist(), key=lambda i: i.filename):
                if not info.is_dir() and info.filename.startswith("arch/"):
                    files[info.filename] = zin.read(info.filename)
    elif source.is_dir():
        arch_root = source if source.name == "arch" else source / "arch"
        if not arch_root.is_dir():
            raise FileNotFoundError(f"Missing arch/ directory inside: {source}")
        for path in sorted(arch_root.rglob("*")):
            if path.is_file():
                arcname = "arch/" + path.relative_to(arch_root).as_posix()
                files[arcname] = path.read_bytes()
    else:
        raise FileNotFoundError(f"Invalid source path: {source}")

    if not files:
        raise ValueError(f"No files found under arch/ in source: {source}")
    return files


def build(source: Path, output: Path) -> None:
    if not MODULE_DIR.is_dir():
        raise FileNotFoundError(f"Module directory not found: {MODULE_DIR}")

    arch_files = iter_arch_files(source)
    binary_hashes_src = {
        name: hashlib.sha256(data).hexdigest() for name, data in arch_files.items()
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    tmp_output = output.with_name(output.name + ".tmp")

    seen_dirs: set[str] = set()
    try:
        with zipfile.ZipFile(
            tmp_output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            # 1. Prebuilt arch/ binaries and libraries from --source
            for name, data in sorted(arch_files.items()):
                add_dir_entries(seen_dirs, zout, name)
                zout.writestr(make_zip_info(name, 0o755), data)

            # 2. All module scripts, configs, and metadata from module/
            for path in sorted(MODULE_DIR.rglob("*")):
                if not path.is_file():
                    continue
                arcname = path.relative_to(MODULE_DIR).as_posix()
                data = path.read_bytes()
                if is_text_entry(arcname):
                    data = normalize_lf(data)
                mode = 0o755 if arcname in EXEC_NAMES else 0o644
                add_dir_entries(seen_dirs, zout, arcname)
                zout.writestr(make_zip_info(arcname, mode), data)

        verify(tmp_output, binary_hashes_src)
        tmp_output.replace(output)
    finally:
        if tmp_output.exists():
            tmp_output.unlink()

    print(
        f"Built and verified {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output} "
        f"({output.stat().st_size:,} bytes, {len(binary_hashes_src)} arch binaries verified)"
    )


def verify(output: Path, expected_binary_hashes: dict[str, str]) -> None:
    required = {
        "module.prop",
        "skip_mount",
        "customize.sh",
        "service.sh",
        "hotinstall.sh",
        "action.sh",
        "opensshd.init",
        "uninstall.sh",
        "common/wrapper",
        "common/sshd_config",
        "META-INF/com/google/android/update-binary",
        "META-INF/com/google/android/updater-script",
    }
    forbidden_prefixes = ("system/",)
    forbidden_names = {"install.sh"}

    with zipfile.ZipFile(output, "r") as z:
        names = set(z.namelist())
        missing = required - names
        if missing:
            raise AssertionError(f"Missing required files: {sorted(missing)}")

        for info in z.infolist():
            name = info.filename
            if info.is_dir():
                continue
            if name.startswith(forbidden_prefixes) or name in forbidden_names:
                raise AssertionError(f"Forbidden entry present: {name}")

            data = z.read(name)
            mode = (info.external_attr >> 16) & 0o7777
            if is_text_entry(name) and b"\r" in data:
                raise AssertionError(f"CRLF detected in {name}")
            if (name in EXEC_NAMES or name.startswith("arch/")) and mode != 0o755:
                raise AssertionError(f"Expected 0755 on {name}, got {oct(mode)}")
            if name in expected_binary_hashes:
                actual_hash = hashlib.sha256(data).hexdigest()
                if actual_hash != expected_binary_hashes[name]:
                    raise AssertionError(f"Hash mismatch for {name}")

        for arch in ("arm", "arm64", "x86", "x86_64"):
            if (
                f"arch/{arch}/bin/sshd" not in names
                or f"arch/{arch}/lib/libcrypto.so" not in names
            ):
                raise AssertionError(f"Incomplete architecture bundle: {arch}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Path to SSHforMagisk_*.zip or directory containing arch/ binaries",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    source = resolve_source(args.source)
    build(source, args.output)


if __name__ == "__main__":
    main()
