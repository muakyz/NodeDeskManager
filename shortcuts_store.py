"""Local quick command definitions and JSON validation."""
import json
import os
from pathlib import Path

def local_shortcut_path():
    directory=Path(os.environ.get('APPDATA', str(Path.home()))) / 'NodeDesk'
    directory.mkdir(parents=True,exist_ok=True)
    return directory / 'shortcuts.json'


def shortcuts_from_json(data):
    """Validate imported shortcut list before storing or displaying it."""
    if isinstance(data,dict):
        data=data.get('shortcuts',[])
    if not isinstance(data,list) or len(data)>250:
        raise ValueError('JSON en fazla 250 kisayol iceren bir liste olmali')
    result=[]
    seen=set()
    for i,item in enumerate(data):
        if not isinstance(item,dict):
            raise ValueError(f'{i+1}. kayit nesne olmali')
        alias=str(item.get('alias','')).strip()
        command=str(item.get('command','')).strip()
        shell=str(item.get('shell','cmd')).strip().lower()
        if not alias or len(alias)>45 or any(c.isspace() for c in alias) or not command or len(command)>12000:
            raise ValueError(f'{i+1}. kayit icin alias/command gecersiz')
        if shell not in ('cmd','powershell'):
            raise ValueError(f'{alias}: shell cmd veya powershell olmali')
        if alias.casefold() in seen:
            raise ValueError(f'Cift alias: {alias}')
        seen.add(alias.casefold())
        result.append({'alias':alias,'shell':shell,'command':command,
                       'description':str(item.get('description',''))[:140]})
    return result


DEFAULT_SHORTCUTS = [
    {'alias':'benkim','shell':'cmd','command':'whoami','description':'Oturumun kullanicisi'},
    {'alias':'bilgisayar','shell':'cmd','command':'hostname','description':'Bilgisayar adi'},
    {'alias':'ip','shell':'cmd','command':'ipconfig /all','description':'Ag adresleri'},
    {'alias':'disk','shell':'powershell','command':'Get-Volume | Select DriveLetter,FileSystemLabel,SizeRemaining,Size','description':'Disk birimleri'},
]


