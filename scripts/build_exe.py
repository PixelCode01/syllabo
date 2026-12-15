"""Build a single-file syllabo executable for the current OS and zip it.

    pip install pyinstaller
    python scripts/build_exe.py

Output: dist/syllabo (or dist/syllabo.exe) and release/syllabo-<os>.zip.
Used by the release workflow on Linux, macOS and Windows.
"""
import os
import platform
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRA_FILES = ["README.md", "LICENSE", ".env.example"]


def os_name():
    return {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")


def build():
    os.chdir(ROOT)
    for folder in ("build", "dist"):
        shutil.rmtree(folder, ignore_errors=True)

    subprocess.run([
        sys.executable, "-m", "PyInstaller",
        "--onefile", "--console", "--clean", "--noconfirm",
        "--name", "syllabo",
        # Many modules are imported inside functions; collect all of src.
        "--collect-submodules", "src",
        "main.py",
    ], check=True)

    exe = os.path.join("dist", "syllabo.exe" if os.name == "nt" else "syllabo")
    if not os.path.isfile(exe):
        sys.exit(f"Build finished but {exe} is missing")

    os.makedirs("release", exist_ok=True)
    archive = os.path.join("release", f"syllabo-{os_name()}.zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        info = zipfile.ZipInfo.from_file(exe, os.path.basename(exe))
        info.external_attr = 0o755 << 16  # keep it executable when unzipped
        with open(exe, "rb") as f:
            zf.writestr(info, f.read(), zipfile.ZIP_DEFLATED)
        for name in EXTRA_FILES:
            if os.path.exists(name):
                zf.write(name)
    print(f"Built {exe} and {archive}")


if __name__ == "__main__":
    build()
