"""Build a portable Windows ZIP of the settings editor. Unzip and double-click COD26-Editor.bat.
The ZIP includes the official CPython embeddable package, so the other PC does not need Python."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PYTHON = "3.12.10"
EMBED = "python-%s-embed-amd64.zip" % PYTHON
EMBED_URL = "https://www.python.org/ftp/python/%s/%s" % (PYTHON, EMBED)
EMBED_MD5 = "fe8ef205f2e9c3ba44d0cf9954e1abd3"
EMBED_SHA256 = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
APP = "COD26-Editor"
REENCODE = (
    "branches.py", "catalog.py", "controls.tsv", "expanded.tsv", "experimental.py", "experimental.tsv",
    "live.py", "menu_editor.py", "menu_text.py", "player_text.py", "presets.py", "recover.py",
    "specifics.py", "specifics.tsv", "stage.py", "standard.py", "transfer.py",
)
DECODER = (
    "categories.tsv", "decode.py", "descriptors.py", "evidence.py", "historical.tsv", "identifiers.py",
    "labels.py", "layouts.py", "links.tsv", "menu_pages.tsv", "menu_paths.py", "names.tsv",
    "option_registry.py", "option_registry.tsv", "options.tsv", "read_player.py", "reference.py",
    "registry_en.tsv", "sources.json", "structures.py", "validate_export.py",
)
MENU = ("display.js", "index.html", "menu.css", "menu.js", "portable.js", "state.js")
LAUNCHER = """@echo off
rem Portable COD26 settings editor. Python is bundled; nothing else needs to be installed.
title COD26 settings editor - use Close app in the page or press Ctrl+C to stop
cd /d "%~dp0"
"%~dp0python\\python.exe" -B "%~dp0reencode\\menu_editor.py" %*
echo.
echo Editor stopped.
pause
"""
README = """COD26 settings editor

1. Unzip this folder anywhere except the Call of Duty players folder.
2. Exit Call of Duty.
3. Double-click COD26-Editor.bat.

The editor opens in your browser. Python is included. Nothing is installed.
Settings are written only when you press Swap. Backups stay in
%LOCALAPPDATA%\\COD26-Editor.

Keep the console window open while you edit. Close the app from the page,
or press Ctrl+C in the console.
"""


def digest(path, algorithm):
    hashed = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def cache_dir():
    base = os.environ.get("LOCALAPPDATA")
    return Path(base) / "COD26-Research" / "portable-cache" if base else Path.home() / ".cod26-portable-cache"


def embed_zip(cache):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / EMBED
    if not path.is_file() or digest(path, "sha256") != EMBED_SHA256:
        print("Downloading", EMBED_URL, flush=True)
        urllib.request.urlretrieve(EMBED_URL, path)
    if digest(path, "md5") != EMBED_MD5 or digest(path, "sha256") != EMBED_SHA256:
        path.unlink(missing_ok=True)
        raise SystemExit("The downloaded Python package did not match the official checksums.")
    return path


def copy_file(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)


def assemble(folder, runtime):
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    python = folder / "python"
    with zipfile.ZipFile(runtime) as z:
        z.extractall(python)
    pth = python / ("python%s._pth" % PYTHON.replace(".", "")[:3])
    pth.write_text("python%s.zip\n.\n..\\reencode\n..\\decoder\n" % PYTHON.replace(".", "")[:3], encoding="ascii")
    for name in REENCODE:
        copy_file(HERE / name, folder / "reencode" / name)
    for name in MENU:
        copy_file(HERE / "menu" / name, folder / "reencode" / "menu" / name)
    for name in DECODER:
        copy_file(ROOT / "decoder" / name, folder / "decoder" / name)
    (folder / "COD26-Editor.bat").write_text(LAUNCHER, encoding="ascii", newline="\r\n")
    (folder / "README.txt").write_text(README, encoding="ascii", newline="\r\n")
    license_src = python / "LICENSE.txt"
    if license_src.is_file():
        copy_file(license_src, folder / "PYTHON-LICENSE.txt")
    missing = [str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file() and path.stat().st_size == 0
               and path.name != "COD26-Editor.bat"]
    if missing:
        raise SystemExit("Empty file in the portable folder: " + missing[0])
    if not (python / "python.exe").is_file():
        raise SystemExit("The embeddable package did not contain python.exe.")


def write_zip(folder, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                z.write(path, Path(APP) / path.relative_to(folder))
    return dest


def smoke(folder):
    """Start the bundled interpreter against a synthetic players folder. Never uses the live folder."""
    sys.path.insert(0, str(HERE))
    from tempfile import TemporaryDirectory
    from test_live import plant
    import http.client
    import time
    from urllib.parse import urlsplit

    with TemporaryDirectory() as root:
        root = Path(root)
        players, data = plant(root / "players"), root / "data"
        proc = subprocess.Popen(
            [str(folder / "python" / "python.exe"), "-B", str(folder / "reencode" / "menu_editor.py"),
             "--players", str(players), "--data", str(data), "--no-browser"],
            cwd=str(folder / "reencode"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        url = None
        deadline = time.time() + 20
        lines = []
        try:
            while time.time() < deadline:
                line = proc.stdout.readline()
                if not line and proc.poll() is not None:
                    break
                if line:
                    lines.append(line.rstrip())
                    if line.startswith("http://127.0.0.1:"):
                        url = line.strip()
                        break
            if not url:
                raise SystemExit("The portable editor did not start.\n" + "\n".join(lines))
            parsed = urlsplit(url)
            conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=15)
            conn.request("GET", parsed.path)
            page = conn.getresponse()
            body = page.read()
            conn.close()
            if page.status != 200 or b"COD26" not in body:
                raise SystemExit("The portable editor page did not load.")
            conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=15)
            conn.request("GET", parsed.path + "state")
            state = conn.getresponse()
            payload = state.read()
            conn.close()
            if state.status not in (200, 409):
                raise SystemExit("The portable editor state request failed: " + payload[:200].decode())
            conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=15)
            conn.request("POST", parsed.path + "shutdown", b"{}",
                         {"Origin": "http://" + parsed.netloc, "Content-Type": "application/json"})
            conn.getresponse().read()
            conn.close()
            proc.wait(10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(5)
    print("Smoke test passed:", url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="ZIP path (default %%LOCALAPPDATA%%\\COD26-Research\\dist)")
    parser.add_argument("--smoke", action="store_true", help="start the built editor against a temporary players folder")
    args = parser.parse_args()
    cache = cache_dir()
    runtime = embed_zip(cache)
    folder = cache / APP
    assemble(folder, runtime)
    dest = args.out or (cache.parent / "dist" / (APP + "-portable.zip"))
    write_zip(folder, dest)
    print(dest, dest.stat().st_size)
    if args.smoke:
        smoke(folder)


if __name__ == "__main__":
    main()
