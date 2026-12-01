"""Build manager_config.json with an *existing* paired agent_config.json.

Never generate or rotate the shared key after agents have been deployed.
"""
import json
from pathlib import Path
from cryptography.fernet import Fernet

folder = Path(__file__).resolve().parent
manager = folder / 'manager_config.json'
agent = folder / 'agent_config.json'
if manager.exists():
    print('manager_config.json zaten mevcut. Herhangi bir sey degistirilmedi.')
    raise SystemExit(0)
if not agent.is_file():
    print('agent_config.json bulunamadi. Eski proje klasorunden alin.')
    raise SystemExit(1)
try:
    data = json.loads(agent.read_text(encoding='utf-8-sig'))
    Fernet(data['shared_key'].encode('ascii'))
    value = {'bind':'0.0.0.0','port':int(data.get('port',8765)),
             'shared_key':data['shared_key'],'allowed_network':'192.168.1.0/24'}
except (KeyError,ValueError,TypeError) as exc:
    raise SystemExit('Eski agent_config.json gecersiz: '+str(exc))
manager.write_text(json.dumps(value,indent=2),encoding='utf-8')
print('manager_config.json mevcut agent anahtari korunarak olusturuldu.')
