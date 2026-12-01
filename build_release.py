
"""Build a key-free Windows executable, setup and matching update manifest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

parser = argparse.ArgumentParser()
parser.add_argument(
    '--repo',
    default=os.environ.get('GITHUB_REPOSITORY', '')
)
args = parser.parse_args()

if args.repo and not re.fullmatch(
    r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',
    args.repo
):
    parser.error('GitHub repository must be owner/repo.')

version = (ROOT / 'version.txt').read_text(
    encoding='utf-8'
).strip()

if not re.fullmatch(
    r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)',
    version
):
    parser.error('version.txt must use x.y.z format.')

if os.name != 'nt':
    parser.error('Windows x64 is required.')

(ROOT / 'update_settings.json').write_text(
    json.dumps({'repository': args.repo}),
    encoding='utf-8'
)

subprocess.run([
    sys.executable,
    '-m',
    'PyInstaller',
    '--noconfirm',
    '--clean',
    '--onefile',
    '--windowed',
    '--name',
    'NodeDeskManager',
    '--icon',
    'nodedesk.ico',
    '--add-data',
    'nodedesk.ico;.',
    '--add-data',
    'version.txt;.',
    '--add-data',
    'update_settings.json;.',
    'manager_gui.py'
], check=True)

possible = [
    shutil.which('ISCC.exe'),
    str(
        Path(
            os.environ.get(
                'ProgramFiles(x86)',
                r'C:\Program Files (x86)'
            )
        ) / 'Inno Setup 6' / 'ISCC.exe'
    ),
    str(
        Path(os.environ.get('LOCALAPPDATA', ''))
        / 'Programs'
        / 'Inno Setup 6'
        / 'ISCC.exe'
    )
]

iscc = next(
    (x for x in possible if x and Path(x).is_file()),
    None
)

if not iscc:
    raise SystemExit('Inno Setup 6 (ISCC.exe) not found.')

subprocess.run([
    iscc,
    f'/DAppVersion={version}',
    'NodeDeskManager.iss'
], check=True)

asset = ROOT / 'release' / 'NodeDeskManager-Setup.exe'

if not asset.is_file():
    raise SystemExit('Setup executable was not created.')

if args.repo:
    manifest = {
        'version': version,
        'url': (
            f'https://github.com/{args.repo}'
            f'/releases/download/v{version}/{asset.name}'
        ),
        'sha256': hashlib.sha256(
            asset.read_bytes()
        ).hexdigest(),
        'size': asset.stat().st_size,
        'notes': (
            ROOT / 'release_notes.txt'
        ).read_text(encoding='utf-8').strip()
    }

    (asset.parent / 'latest.json').write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2
        ),
        encoding='utf-8'
    )

    print('Update manifest created successfully.')

else:
    (asset.parent / 'latest.json').unlink(
        missing_ok=True
    )

    print(
        'Repository not configured. '
        'Local installer created. Online updates disabled.'
    )

print(f'Ready: {asset}')
print(f'Version: {version}')
print('Build completed successfully.')
