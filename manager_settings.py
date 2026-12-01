"""Keep the existing paired Manager configuration outside distributable binaries."""
import ipaddress
import json
import os
import sys
from pathlib import Path
from cryptography.fernet import Fernet


def data_dir():
    return Path(os.environ.get('APPDATA', str(Path.home()))) / 'NodeDesk'


def config_path():
    return data_dir() / 'manager_config.json'


def validate_config(path):
    value = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    Fernet(value['shared_key'].encode('ascii'))
    if not isinstance(value['bind'], str) or not value['bind']:
        raise ValueError('Geçersiz bind değeri')
    if not 1 <= int(value['port']) <= 65535:
        raise ValueError('Geçersiz port')
    ipaddress.ip_network(value.get('allowed_network', '192.168.1.0/24'), strict=False)
    return value


def import_config(source):
    value = validate_config(source)
    target = config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    # Existing valid config must not be overwritten by installer or update.
    with target.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
    return target


def existing_config():
    target = config_path()
    if target.exists():
        validate_config(target)
        return target
    # Preserve source-mode and sidecar migration without embedding a key.
    root = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    old = root / 'manager_config.json'
    if old.is_file():
        return import_config(old)
    return None
