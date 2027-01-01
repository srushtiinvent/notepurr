"""Writes latest.json, which installed cats read to find out about a new version.

Run by build.yml:  python3 .github/make_latest.py v0.1.0 owner/notepurr
"""
import json
import sys
from pathlib import Path

tag, repo = sys.argv[1:]


def download(name):
    return {
        "url": f"https://github.com/{repo}/releases/download/{tag}/{name}",
        "signature": Path(name + ".sig").read_text().strip(),
    }


mac = download("Notepurr-mac.app.tar.gz")  # works on Intel and Apple Macs
Path("latest.json").write_text(json.dumps({
    "version": tag.removeprefix("v"),
    "platforms": {
        "darwin-aarch64": mac,
        "darwin-x86_64": mac,
        "windows-x86_64": download("Notepurr-windows.exe"),
    },
}, indent=2))
