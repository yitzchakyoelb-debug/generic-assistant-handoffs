#!/usr/bin/env python3
"""Offline Caddy/HTTPS smoke test. Run by an operator inside a new Linux user/net/mount namespace."""
import argparse
import json
import os
from pathlib import Path
import select
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
# RFC 5737 TEST-NET-1: scoped to the two namespaces; no route to the Internet.
CLIENT_IP, SERVER_IP = '192.0.2.1', '192.0.2.2'
TLS_PORT, BACKEND_PORT = 8443, 8765
URL = f'https://{SERVER_IP}:{TLS_PORT}/handoff'
MEDIA = 'application/vnd.fictional-handoff+json'


def cmd(*args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True, timeout=15, **kwargs).stdout


def line(proc, description):
    fd=proc.stdout.fileno()
    if not select.select([fd],[],[],8)[0]:
        raise RuntimeError('timed out waiting for '+description)
    s=proc.stdout.readline()
    if not s:
        detail=proc.stderr.read(1000) if proc.poll() is not None else ''
        raise RuntimeError(f'{description} stopped: {detail}')
    return json.loads(s)


def stop(p):
    if p.poll() is None:
        p.terminate()
    try:
        p.communicate(timeout=7)
    except subprocess.TimeoutExpired:
        p.kill(); p.communicate(timeout=3)


def endpoint(role, directory):
    d=directory/role
    d.mkdir(mode=0o700)
    shutil.copyfile(ROOT/'peer.py', d/'peer.py')
    return d


def cli(folder, command, *args):
    return [sys.executable,'-B',str(folder/'peer.py'),command,'--state',str(folder/'state'),*map(str,args)]


def snapshot(role, folder, opposite, empty):
    # Bind an empty directory over the other endpoint within this mount namespace only.
    cmd('mount','--bind',empty,opposite)
    assert not (opposite/'state/private.pem').exists()
    assert (folder/'state/private.pem').is_file()
    return {'role':role,'network_namespace':os.readlink('/proc/self/ns/net'),
            'mount_namespace':os.readlink('/proc/self/ns/mnt'),'other_key_hidden':True}


def configure(interface, addr):
    from pyroute2 import IPRoute
    with IPRoute() as i:
        lo=i.link_lookup(ifname='lo')[0]; i.link('set',index=lo,state='up')
        idx=i.link_lookup(ifname=interface)[0]
        i.addr('add',index=idx,address=addr,prefixlen=30)
        i.link('set',index=idx,state='up')
        if any(r.get('dst_len')==0 for r in i.get_routes(family=socket.AF_INET)):
            raise RuntimeError('unexpected default IPv4 route in private fixture')


def receiver(a):
    info=snapshot('desk-b',a.own,a.other,a.mask)
    print(json.dumps(info),flush=True)
    if sys.stdin.readline().strip()!='wire-ready':
        return
    configure('handoff-b',SERVER_IP)
    server=subprocess.Popen(cli(a.own,'serve','--port',BACKEND_PORT),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        line(server,'loopback application server')
        env=dict(os.environ,HANDOFF_TLS_SITE=f'{SERVER_IP}:{TLS_PORT}',HANDOFF_TLS_BIND=SERVER_IP,
                 HANDOFF_TLS_CERT=str(a.own/'server.pem'),HANDOFF_TLS_KEY=str(a.own/'server.key'),
                 HANDOFF_LOCAL_PORT=str(BACKEND_PORT),HOME=str(a.own),
                 XDG_DATA_HOME=str(a.own/'data'),XDG_CONFIG_HOME=str(a.own/'config'))
        cmd(a.caddy,'validate','--config',ROOT/'transport/Caddyfile','--adapter','caddyfile',env=env)
        logs=(a.own/'caddy.log').open('w+')
        with logs:
            caddy=subprocess.Popen([str(a.caddy),'run','--config',str(ROOT/'transport/Caddyfile'),'--adapter','caddyfile'],stdout=logs,stderr=logs,env=env,text=True)
            try:
                for _ in range(40):
                    if caddy.poll() is not None:
                        logs.seek(0); raise RuntimeError(logs.read(2000))
                    with socket.socket() as sock:
                        if sock.connect_ex((SERVER_IP,TLS_PORT))==0:
                            break
                    time.sleep(0.1)
                else:
                    raise RuntimeError('private Caddy listener did not start')
                print(json.dumps({'caddy':'ready','encrypted_listener':URL,'backend_loopback_only':True}),flush=True)
                if sys.stdin.readline().strip()=='inspect':
                    s=json.loads(cmd(*cli(a.own,'status')))
                    print(json.dumps(s),flush=True)
                    sys.stdin.readline()
            finally:
                stop(caddy)
    finally:
        stop(server)


def sender(a):
    info=snapshot('desk-a',a.own,a.other,a.mask)
    for clear_port in (80,BACKEND_PORT):
        with socket.socket() as sock:
            sock.settimeout(2)
            assert sock.connect_ex((SERVER_IP,clear_port))!=0, 'plaintext server was reachable directly'
    body=('--url',URL,'--id','tls-sort','--words','cloud','stone','bolt')
    invalid=subprocess.run(cli(a.own,'post',*body,'--ca-file',a.own/'wrong-ca.pem'),text=True,capture_output=True,timeout=10)
    assert invalid.returncode==2 and 'TLS certificate rejected' in invalid.stderr, invalid
    context=ssl.create_default_context(cafile=str(a.own/'trusted-ca.pem'))
    with socket.create_connection((SERVER_IP,TLS_PORT),timeout=5) as tcp:
        with context.wrap_socket(tcp,server_hostname=SERVER_IP) as tls:
            tls_version=tls.version()
            assert tls_version in {'TLSv1.2','TLSv1.3'}
    first=json.loads(cmd(*cli(a.own,'post',*body,'--ca-file',a.own/'trusted-ca.pem')))
    assert first['outcome']=='reviewed' and first['result']==['bolt','cloud','stone']
    again=json.loads(cmd(*cli(a.own,'post',*body,'--ca-file',a.own/'trusted-ca.pem')))
    assert again['outcome'] in {'duplicate_review','duplicate_envelope'}
    # Sign an out-of-scope fixture and change content without resigning in a separate test.
    sys.path.insert(0,str(a.own)); import peer
    p=a.own/'tamper.json'; cmd(*cli(a.own,'make','--id','altered','--out',p,'--words','ash'))
    original=json.loads(p.read_bytes()); edited=json.loads(peer.binary(original['payload'])); edited['words']=['different']
    original['payload']=peer.b64(peer.pack(edited))
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),peer.NoRedirect(),urllib.request.HTTPSHandler(context=context))
    def post_bytes(frame):
        req=urllib.request.Request(URL,data=frame,headers={'Content-Type':MEDIA},method='POST')
        with opener.open(req,timeout=8) as response:
            return response.read(8193)
    assert json.loads(post_bytes(peer.pack(original)))['outcome']=='rejected_signature'
    p=a.own/'hold.json'; cmd(*cli(a.own,'make','--id','owner-review','--out',p,'--op','send_notice'))
    assert json.loads(post_bytes(p.read_bytes()))['outcome']=='paused_scope'
    print(json.dumps({**info,'tls_version':tls_version,'wrong_ca_rejected':True,
                     'plaintext_backend_unreachable':True,'signed_result':first,'duplicate':again['outcome'],
                     'modified_message_rejected':True,'signed_scope_exception_paused':True}))


def certs(work,folder_a,folder_b):
    # All keys/certs are generated fresh and are scoped to this temporary facility.
    def ca(label):
        key=work/(label+'.key'); cert=work/(label+'.pem')
        cmd('openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=Fictional Temporary TLS Test CA',
            '-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign','-keyout',key,'-out',cert)
        return key,cert
    key,root=ca('trusted'); wrong,other=ca('untrusted')
    tls_key=folder_b/'server.key'; csr=work/'server.csr'; ext=work/'leaf.ext'
    cmd('openssl','req','-new','-newkey','rsa:2048','-nodes','-subj','/CN=fictional-private-handoff',
        '-keyout',tls_key,'-out',csr)
    ext.write_text(f'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=IP:{SERVER_IP}\n')
    cmd('openssl','x509','-req','-in',csr,'-CA',root,'-CAkey',key,'-CAcreateserial','-days','1','-extfile',ext,'-out',folder_b/'server.pem')
    shutil.copyfile(root,folder_a/'trusted-ca.pem'); shutil.copyfile(other,folder_a/'wrong-ca.pem')
    key.unlink(); wrong.unlink()


def run(a):
    from pyroute2 import IPRoute
    assert os.geteuid()==0 and read_net_is_isolated(), 'enter the isolated namespace first; see HTTPS.md'
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix='handoff-https-fixture-') as td:
        t=Path(td); mask=t/'empty';mask.mkdir(); folders=[endpoint(role,t) for role in ('desk-a','desk-b')]
        fp=[]
        for role,d in zip(('desk-a','desk-b'),folders):
            fp.append(json.loads(cmd(*cli(d,'keygen','--role',role)))['public_key_sha256'])
        for i,d in enumerate(folders):
            other=1-i; public=d/'received-public.pem'; shutil.copyfile(folders[other]/'state/public.pem',public)
            options=['--peer-public',public,'--expected-peer-sha256',fp[other]]
            plan=json.loads(cmd(*cli(d,'plan',*options)))
            # Automated assent applies only to this disposable test policy and keys.
            result=cmd(*cli(d,'activate',*options,'--approve-bundle',plan['approval_digest_sha256']))
            assert json.loads(result.splitlines()[-1])['outcome']=='active'
        certs(t,*folders)
        b_cmd=['unshare','--net','--mount','--propagation','private',sys.executable,'-B',str(Path(__file__).resolve()),
               '--mode','receiver','--own',str(folders[1]),'--other',str(folders[0]),'--mask',str(mask),'--caddy',str(a.caddy)]
        b=subprocess.Popen(b_cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            b_env=line(b,'receiver namespace')
            with IPRoute() as i:
                i.link('add',ifname='handoff-a',kind='veth',peer='handoff-b')
                idx=i.link_lookup(ifname='handoff-b')[0]
                with open(f'/proc/{b.pid}/ns/net','rb') as target:
                    i.link('set',index=idx,net_ns_fd=target.fileno())
            configure('handoff-a',CLIENT_IP)
            b.stdin.write('wire-ready\n');b.stdin.flush()
            ready=line(b,'private Caddy TLS proxy')
            out=cmd('unshare','--mount','--propagation','private',sys.executable,'-B',Path(__file__).resolve(),
                    '--mode','sender','--own',folders[0],'--other',folders[1],'--mask',mask)
            a_result=json.loads(out)
            assert a_result['network_namespace']!=b_env['network_namespace']
            assert a_result['mount_namespace']!=b_env['mount_namespace']
            assert a_result['other_key_hidden'] and b_env['other_key_hidden']
            b.stdin.write('inspect\n');b.stdin.flush()
            ledger=line(b,'receiver evidence')
            assert sum(event[0]=='completed' for event in ledger['events'])==1
            assert len(ledger['tasks'])==2 and {r['state'] for r in ledger['tasks']}=={'completed','waiting_owner'}
            print(json.dumps({'result':'passed','receiver_isolation':b_env,'sender':a_result,'network':ready,
                              'completed_result_count':1,'receiver_ledger':ledger['tasks']},indent=2))
        finally:
            if b.poll() is None:
                try:
                    b.stdin.write('stop\n');b.stdin.flush()
                    b.wait(timeout=8)
                except (OSError,subprocess.TimeoutExpired):
                    pass
            stop(b)


def read_net_is_isolated():
    # Fail before creating interfaces if an ordinary host route is in use.
    from pyroute2 import IPRoute
    with IPRoute() as i:
        names={l.get_attr('IFLA_IFNAME') for l in i.get_links()}
        default=any(r.get('dst_len')==0 for r in i.get_routes(family=socket.AF_INET))
    return 'lo' in names and not default and not (names-{'lo','tunl0','gre0','gretap0','erspan0','ip_vti0','ip6_vti0','sit0','ip6tnl0','ip6gre0'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['run','receiver','sender'],default='run')
    p.add_argument('--caddy',type=Path);p.add_argument('--own',type=Path);p.add_argument('--other',type=Path);p.add_argument('--mask',type=Path)
    a=p.parse_args()
    if a.mode in ('run','receiver'):
        if a.caddy is None or not a.caddy.is_file(): p.error('supply --caddy with the installed Caddy executable path')
        a.caddy=a.caddy.resolve()
    {'run':run,'receiver':receiver,'sender':sender}[a.mode](a)


if __name__=='__main__':
    main()
