import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography.fernet import Fernet
import update_client as u
import manager_settings as settings

REPO = 'example/NodeDeskManager'
PAYLOAD = b'example installer'


def manifest(version='3.1.1', payload=PAYLOAD):
    return {'version': version, 'url': f'https://github.com/{REPO}/releases/download/v{version}/{u.ASSET}',
            'sha256': hashlib.sha256(payload).hexdigest(), 'size': len(payload), 'notes': 'Test'}


class Updates(unittest.TestCase):
    def test_numeric_versions(self):
        self.assertGreater(u.version_tuple('3.10.0'), u.version_tuple('3.9.9'))
        for value in ['3.1', 'v3.1.0', '3.01.0', '3.1.0-beta']:
            with self.assertRaises(ValueError):
                u.version_tuple(value)

    def test_update_and_no_downgrade(self):
        for installed, expected in [('3.1.0', True), ('3.1.1', False), ('3.2.0', False)]:
            with patch.object(u, 'open_url', return_value=io.BytesIO(json.dumps(manifest()).encode())):
                self.assertEqual(bool(u.check_update(REPO, installed)), expected)

    def test_wrong_repo_and_bad_hash(self):
        for value in [dict(manifest(), url='https://evil.example/a.exe'), dict(manifest(), sha256='bad'), dict(manifest(), size=0)]:
            with self.assertRaises(ValueError):
                u.validate_manifest(value, REPO)
        self.assertFalse(u.allowed_url('http://github.com/x'))
        self.assertFalse(u.allowed_url('https://github.com.evil.example/x'))
        self.assertFalse(u.allowed_url('https://evil@github.com/x'))
        self.assertTrue(u.allowed_url('https://release-assets.githubusercontent.com/x'))

    def test_verified_download(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(u.tempfile, 'mkdtemp', return_value=folder), patch.object(u, 'open_url', return_value=io.BytesIO(PAYLOAD)):
            target = u.download_update(manifest(), REPO)
            self.assertEqual(target.read_bytes(), PAYLOAD)

    def test_reject_corrupt_download(self):
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base)/'download'; folder.mkdir()
            with patch.object(u.tempfile, 'mkdtemp', return_value=str(folder)), patch.object(u, 'open_url', return_value=io.BytesIO(b'x'*len(PAYLOAD))):
                with self.assertRaises(ValueError):
                    u.download_update(manifest(), REPO)
            self.assertFalse(folder.exists())

    def test_config_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'APPDATA': folder}):
            source = Path(folder)/'old.json'
            value = {'bind': '0.0.0.0', 'port': 8765, 'shared_key': Fernet.generate_key().decode(), 'allowed_network': '192.168.1.0/24'}
            source.write_text(json.dumps(value))
            target = settings.import_config(source)
            self.assertEqual(settings.validate_config(target), value)
            value['shared_key'] = Fernet.generate_key().decode()
            source.write_text(json.dumps(value))
            with self.assertRaises(FileExistsError):
                settings.import_config(source)
            self.assertNotEqual(settings.validate_config(target)['shared_key'], value['shared_key'])
            self.assertEqual(settings.existing_config(), target)


if __name__ == '__main__':
    unittest.main()
