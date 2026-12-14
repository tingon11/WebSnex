# WebSnex — eseguibile Windows x64 in un solo file e pacchetto zip.
"""Dalla cartella del progetto, con le dipendenze e PyInstaller installati:

    python dev/build.py

Crea dist/WebSnex.exe (PyInstaller --onefile, senza console, con il manuale e le sue immagini dentro)
e dist/WebSnex-<versione>-win-x64.zip con il suo .sha256. Il programma resta portable: config.json,
tools/, work/ e cases/ nascono accanto all'exe al primo avvio.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import struct
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from websnex import __version__  # noqa: E402

DIST = os.path.join(ROOT, "dist")
WORK = os.path.join(ROOT, "build")
SEP = os.pathsep


def version_file() -> str:
    """Risorsa di versione di Windows (Proprietà > Dettagli dell'exe)."""
    nums = [int(x) for x in __version__.split(".")] + [0] * 4
    tup = tuple(nums[:4])
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={tup}, prodvers={tup}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1,
                    subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Andrea Cumini'),
      StringStruct('FileDescription', 'WebSnex - acquisizione forense di pagine web'),
      StringStruct('FileVersion', '{__version__}'),
      StringStruct('InternalName', 'WebSnex'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026 Andrea Cumini'),
      StringStruct('OriginalFilename', 'WebSnex.exe'),
      StringStruct('ProductName', 'WebSnex'),
      StringStruct('ProductVersion', '{__version__}')])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
"""
    os.makedirs(WORK, exist_ok=True)
    path = os.path.join(WORK, "version_info.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if struct.calcsize("P") * 8 != 64:
        sys.exit("Serve un Python a 64 bit per il pacchetto x64.")
    manual = os.path.join(ROOT, "docs", "manual")
    if not os.path.isfile(os.path.join(manual, "it", "MANUAL.md")):
        sys.exit("Manca docs/manual: genera prima il manuale (dev/manual).")
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
           "--name", "WebSnex",
           "--icon", os.path.join(ROOT, "websnex", "gui", "assets", "websnex.ico"),
           "--version-file", version_file(),
           "--distpath", DIST, "--workpath", WORK, "--specpath", WORK,
           "--add-data", os.path.join(ROOT, "websnex", "gui", "assets") + SEP + "websnex/gui/assets",
           "--add-data", manual + SEP + "docs/manual",
           "--collect-data", "customtkinter",
           os.path.join(ROOT, "gui.py")]
    subprocess.run(cmd, cwd=ROOT, check=True)
    exe = os.path.join(DIST, "WebSnex.exe")
    name = f"WebSnex-{__version__}-win-x64"
    zpath = os.path.join(DIST, name + ".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(exe, f"{name}/WebSnex.exe")
        z.write(os.path.join(ROOT, "README.md"), f"{name}/README.md")
        z.write(os.path.join(ROOT, "README.it.md"), f"{name}/README.it.md")
        z.write(os.path.join(ROOT, "LICENSE"), f"{name}/LICENSE")
        z.write(os.path.join(ROOT, "NOTICE"), f"{name}/NOTICE")
        notes = os.path.join(DIST, f"RELEASE_NOTES-{__version__}.md")
        if os.path.isfile(notes):
            z.write(notes, f"{name}/RELEASE_NOTES-{__version__}.md")
    with open(zpath + ".sha256", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"{sha256(zpath)}  {os.path.basename(zpath)}\n")
    print("exe ", exe, os.path.getsize(exe), sha256(exe))
    print("zip ", zpath, os.path.getsize(zpath))
    shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
