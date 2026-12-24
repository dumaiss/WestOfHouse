#!/usr/bin/env python3
"""Locate the KonaOS SDK, or download the release pinned in sdk.mk.

The dev container provides the SDK through KOS_SDK_ROOT. Run this script to
install the same published SDK under build/sdk/ on a host without it.
"""
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PIN = dict(re.findall(r'^KOS_SDK_(\w+) := (\S+)$', (ROOT/'sdk.mk').read_text(), re.M))
NAME = 'kos-sdk-' + PIN['VERSION']
LOCAL = ROOT/'build/sdk'/NAME


def sdk_root():
    """The SDK directory: KOS_SDK_ROOT when set, else the downloaded one."""
    return Path(os.environ.get('KOS_SDK_ROOT') or LOCAL)


def fetch():
    """Install the pinned release at LOCAL; keep an existing matching one."""
    expected = f"{PIN['VERSION']} abi {PIN['ABI']}"
    version = LOCAL/'VERSION'
    if version.is_file() and version.read_text().strip() == expected:
        return LOCAL
    with urllib.request.urlopen(PIN['URL'], timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != PIN['SHA256']:
        raise SystemExit(f"{PIN['URL']}: SHA-256 is {digest}, expected {PIN['SHA256']}")
    LOCAL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LOCAL.parent) as temp:
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(temp, filter='data')
        found = (Path(temp)/NAME/'VERSION').read_text().strip()
        if found != expected:
            raise SystemExit(f'The SDK reports {found!r}, expected {expected!r}')
        if LOCAL.exists():
            shutil.rmtree(LOCAL)
        (Path(temp)/NAME).rename(LOCAL)
    return LOCAL


if __name__ == '__main__':
    print(fetch())
