"""WebSocket command router and encrypted file transfer backend for local lab."""
import asyncio
import base64
import ipaddress
import os
from pathlib import Path
import queue
import re
import threading
import time
import uuid

from websockets.asyncio.server import serve
from common import SecureCodec, load_config, CHUNK


def safe_file_name(value):
    return re.sub(r'[^a-zA-Z0-9_. -]', '_', str(value).replace('\\','/').split('/')[-1])[:120] or 'dosya'


class ManagerBackend(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True,name='HomeLabControl-Server')
        self.config=load_config('manager_config.json')
        self.codec=SecureCodec(self.config['shared_key'])
        self.events=queue.Queue()
        self.loop=None
        self.clients={}
        self.pending={}
        self.ready=threading.Event()
        self.allowed=ipaddress.ip_network(self.config.get('allowed_network','192.168.1.0/24'),strict=False)

    def event(self,kind,**data):
        self.events.put({'kind':kind,**data})

    async def _server_main(self):
        self.stop_event=asyncio.Event()
        async with serve(self._handler,self.config['bind'],int(self.config['port']),
                         max_size=2*1024*1024,ping_interval=20,ping_timeout=20):
            self.ready.set()
            self.event('server_ready',port=self.config['port'])
            await self.stop_event.wait()
            # Gracefully close active sessions before leaving context.
            for conn in list(self.clients.values()):
                await conn['ws'].close(code=1001,reason='Yonetici kapatildi')

    def run(self):
        self.loop=asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._server_main())
        except Exception as exc:
            self.event('server_error',error=str(exc))
            self.ready.set()
        finally:
            self.loop.close()

    async def _handler(self,ws):
        peer=ws.remote_address[0] if ws.remote_address else ''
        try:
            ip=ipaddress.ip_address(peer)
            if getattr(ip,'ipv4_mapped',None):
                ip=ip.ipv4_mapped
            if ip not in self.allowed:
                await ws.close(code=1008,reason='LAN disi erisim engellendi')
                return
        except ValueError:
            await ws.close(code=1008,reason='Gecersiz IP')
            return
        agent_id=None
        try:
            hello=self.codec.decode(await asyncio.wait_for(ws.recv(),timeout=10))
            if hello.get('type')!='hello' or not hello.get('id'):
                await ws.close(code=1008,reason='Gecersiz oturum')
                return
            agent_id=str(hello['id'])[:80]
            old=self.clients.get(agent_id)
            if old and old['ws'] is not ws:
                await old['ws'].close(code=4000,reason='Ayni agent yeniden baglandi')
            info=hello.get('info') or {}
            self.clients[agent_id]={'ws':ws,'ip':peer,'info':info,'seen':time.time()}
            await ws.send(self.codec.encode({'type':'welcome'}))
            self.event('connected',id=agent_id,ip=peer,info=info)
            async for raw in ws:
                message=self.codec.decode(raw)
                kind=message.get('type')
                if kind=='heartbeat':
                    self.clients[agent_id]['seen']=time.time()
                    self.event('heartbeat',id=agent_id,metrics=message.get('metrics',{}))
                elif kind=='response':
                    meta=self.pending.pop(message.get('rid'),{})
                    self.event('response',id=agent_id,action=meta.get('action'),
                               rid=message.get('rid'),ok=message.get('ok'),
                               result=message.get('result'),error=message.get('error'))
                elif kind=='file_start':
                    await self._file_start(agent_id,message)
                elif kind=='file_chunk':
                    await self._file_chunk(agent_id,message)
                elif kind=='file_end':
                    await self._file_end(agent_id,message)
        except Exception as exc:
            self.event('notice',message=f'{peer}: baglanti sonlandi: {exc}')
        finally:
            # An older connection must never clean up the newer session's jobs.
            if agent_id and self.clients.get(agent_id,{}).get('ws') is ws:
                self.clients.pop(agent_id,None)
                self.event('disconnected',id=agent_id)
                for rid,meta in list(self.pending.items()):
                    if meta.get('id')==agent_id:
                        self.pending.pop(rid,None)
                        obj=meta.get('file')
                        if obj:
                            obj.close()
                            Path(meta['path']).unlink(missing_ok=True)
                        self.event('transfer_error',id=agent_id,error='Baglanti kesildi',rid=rid)

    def submit(self, ids, action, params=None, **metadata):
        if not self.loop or not self.loop.is_running():
            self.event('notice',message='Sunucu henuz hazir degil')
            return
        asyncio.run_coroutine_threadsafe(self._dispatch(list(ids),action,params or {},metadata),self.loop)

    async def _dispatch(self,ids,action,params,metadata):
        for id_ in ids:
            client=self.clients.get(id_)
            if not client:
                self.event('notice',message=f'{id_}: cevrimdisi')
                continue
            rid=uuid.uuid4().hex
            self.pending[rid]={'id':id_,'action':action,**metadata}
            try:
                await client['ws'].send(self.codec.encode({'type':'request','rid':rid,'action':action,'params':params}))
                self.event('sent',id=id_,action=action,rid=rid)
            except Exception as exc:
                self.pending.pop(rid,None)
                self.event('notice',message=f'{id_}: gonderilemedi: {exc}')

    def upload(self,agent_id,local_file,remote_dir,remote_name=None,overwrite=False):
        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self._upload(agent_id,local_file,remote_dir,remote_name,overwrite),self.loop)

    async def _upload(self,agent_id,local_file,remote_dir,remote_name=None,overwrite=False):
        client=self.clients.get(agent_id)
        if not client:
            self.event('notice',message='Hedef PC cevrimdisi')
            return
        src=Path(local_file)
        if not src.is_file():
            self.event('notice',message=f'Dosya bulunamadi: {src}')
            return
        rid=uuid.uuid4().hex
        size=src.stat().st_size
        self.pending[rid]={'id':agent_id,'action':'upload'}
        try:
            await client['ws'].send(self.codec.encode({'type':'upload_start','rid':rid,'dest':remote_dir,
                                                    'name':remote_name or src.name,'size':size,
                                                    'overwrite':bool(overwrite)}))
            transferred=0
            with src.open('rb') as f:
                while True:
                    block=await asyncio.to_thread(f.read,CHUNK)
                    if not block:
                        break
                    await client['ws'].send(self.codec.encode({'type':'upload_chunk','rid':rid,
                                     'data':base64.b64encode(block).decode('ascii')}))
                    transferred+=len(block)
                    self.event('transfer_progress',id=agent_id,mode='upload',name=src.name,
                               current=transferred,total=size)
            await client['ws'].send(self.codec.encode({'type':'upload_end','rid':rid}))
            self.event('sent',id=agent_id,action='upload',rid=rid)
        except Exception as exc:
            self.pending.pop(rid,None)
            self.event('transfer_error',id=agent_id,error=str(exc),rid=rid)

    async def _file_start(self,id_,message):
        rid=message['rid']
        pending=self.pending.get(rid)
        if not pending or pending.get('id')!=id_ or pending.get('action')!='download':
            return
        dir_=Path(pending['download_dir'])
        dir_.mkdir(parents=True,exist_ok=True)
        name=safe_file_name(message['name'])
        device=safe_file_name(self.clients.get(id_,{}).get('info',{}).get('name',id_))
        target=dir_/(device+'_'+name)
        counter=2
        while target.exists():
            target=dir_/(device+f'_{counter}_'+name)
            counter+=1
        pending.update({'file':target.open('wb'),'path':str(target),'current':0,'total':int(message['size'])})
        self.event('transfer_start',id=id_,name=name,path=str(target),total=pending['total'])

    async def _file_chunk(self,id_,message):
        pending=self.pending.get(message.get('rid'))
        if not pending or pending.get('id')!=id_ or 'file' not in pending:
            return
        block=base64.b64decode(message['data'],validate=True)
        pending['current']+=len(block)
        if pending['current']>pending['total']:
            pending['file'].close()
            Path(pending['path']).unlink(missing_ok=True)
            self.pending.pop(message['rid'],None)
            self.event('transfer_error',id=id_,error='Bildirilen dosya boyutu asildi')
            return
        pending['file'].write(block)
        self.event('transfer_progress',id=id_,mode='download',name=Path(pending['path']).name,
                  current=pending['current'],total=pending['total'])

    async def _file_end(self,id_,message):
        pending=self.pending.pop(message.get('rid'),None)
        if not pending or pending.get('id')!=id_ or 'file' not in pending:
            return
        pending['file'].close()
        if pending['current']!=pending['total'] or not message.get('ok'):
            Path(pending['path']).unlink(missing_ok=True)
            self.event('transfer_error',id=id_,error='Indirme eksik veya hatali')
        else:
            self.event('transfer_done',id=id_,path=pending['path'],bytes=pending['current'])

    def stop(self):
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.stop_event.set)
