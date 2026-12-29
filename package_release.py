# SPDX-License-Identifier: AGPL-3.0-only
"""Create the standalone client ZIP from an explicit runtime-only allowlist."""
from pathlib import Path
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parent
FILES = {
    'Play-Primera3D.ps1': 'Play-Primera3D.ps1',
    'Start-NativeClient.ps1': 'Start-NativeClient.ps1',
    'compatibility.json': 'compatibility.json',
    'ss13_3d.ico': 'ss13_3d.ico',
    'bin/launch.exe': 'bin/launch.exe',
    'bin/scene_probe.dll': 'bin/scene_probe.dll',
    'licenses/LICENSE': 'LICENSE',
    'licenses/AUTHORS.md': 'AUTHORS.md',
    'licenses/THIRD_PARTY.md': 'THIRD_PARTY.md',
    'licenses/ASSET_CREDITS.txt': 'ASSET_CREDITS.txt',
    'README.md': 'README.md',
}
START = ('@echo off\r\n'
         'powershell.exe -NoLogo -NoProfile -STA -ExecutionPolicy Bypass '
         '-File "%~dp0Play-Primera3D.ps1"\r\n'
         'if errorlevel 1 pause\r\n')


def package(destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    for name,relative in FILES.items():
        path = ROOT / relative
        if not path.is_file() or path.resolve() != path or path.is_symlink():
            raise ValueError(f'Invalid runtime file: {name}')
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        archive.writestr('Start.cmd',START)
        for name,relative in FILES.items():
            archive.write(ROOT / relative,name)
    with zipfile.ZipFile(destination) as archive:
        assert set(archive.namelist())==set(FILES)|{'Start.cmd'}
        assert archive.testzip() is None
        for name,relative in FILES.items():
            assert archive.read(name)==(ROOT/relative).read_bytes()
    print(destination, destination.stat().st_size, hashlib.sha256(destination.read_bytes()).hexdigest())


if __name__=='__main__':
    package(ROOT/'package/Primera-3D.zip')
