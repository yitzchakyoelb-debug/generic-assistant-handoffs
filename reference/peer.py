#!/usr/bin/env python3
"""A two-peer, signed, low-risk handoff reference using separate local ledgers."""
import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import ssl
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request

os.umask(0o077)
ACTORS = ('desk-a', 'desk-b')
DOMAIN = b'fictional-signed-handoff-rc1\0'
BUFSIZE = 8192
KEY_MAX = 256
GRANT_SECS = 86400
MSG_SECS = 120
ALLOWED_SKEW = 5
MAX_ITEMS = 12
BOARD = 'fictional-demo'
MEDIA = 'application/vnd.fictional-handoff+json'
MSG_KEYS = set('v kind actor audience board task nonce issued expires operation words result request_sha256'.split())
SCHEMA = '''
CREATE TABLE grant_state (config TEXT NOT NULL, deadline INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE seen(nonce TEXT PRIMARY KEY, digest TEXT NOT NULL);
CREATE TABLE tasks(id TEXT PRIMARY KEY, digest TEXT NOT NULL, state TEXT NOT NULL, result TEXT, receipt BLOB);
CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, outcome TEXT NOT NULL, item TEXT);
'''


class Rejected(ValueError):
    pass


def openssl(*args, input_data=None):
    return subprocess.run(['openssl', *map(str,args)], input=input_data, capture_output=True, check=True).stdout


def read(f, limit=BUFSIZE):
    with Path(f).open('rb') as reader:
        value=reader.read(limit+1)
    if len(value)>limit:
        raise Rejected('oversized input')
    return value


def binary(v):
    return base64.b64decode(v, validate=True)


def b64(s):
    return base64.b64encode(s).decode('ascii')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pack(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def json_load_raw(raw):
    def pairs(it):
        values={}
        for k,v in it:
            if k in values:
                raise Rejected('duplicate JSON field')
            values[k]=v
        return values
    def invalid(_):
        raise Rejected('invalid JSON number')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)


def role_of(s):
    name=read(s/'role',16).decode('ascii').strip()
    if name not in ACTORS:
        raise Rejected('unknown local role')
    return name


def other(role):
    return ACTORS[1] if role==ACTORS[0] else ACTORS[0]


def fingerprint(pem):
    # Normalize the public key to DER SPKI, and constrain it to Ed25519.
    if b'-----BEGIN PUBLIC KEY-----' not in pem or b'PRIVATE' in pem:
        raise Rejected('expected an Ed25519 public PEM')
    der=openssl('pkey','-pubin','-outform','DER',input_data=pem)
    if len(der)!=44 or not der.startswith(bytes.fromhex('302a300506032b6570032100')):
        raise Rejected('expected an Ed25519 public key')
    return sha(der)


def keygen(a):
    a.state.mkdir(mode=0o700,parents=False,exist_ok=False)
    key=a.state/'private.pem'
    openssl('genpkey','-algorithm','ED25519','-out',key)
    key.chmod(0o600)
    public=a.state/'public.pem'
    openssl('pkey','-in',key,'-pubout','-out',public)
    (a.state/'role').write_text(a.role+'\n')
    print(json.dumps({'role':a.role,'public_key_file':str(public),'public_key_sha256':fingerprint(read(public,KEY_MAX))}))


def scope(s, peer, expect):
    role=role_of(s)
    fp=fingerprint(peer)
    if not re.fullmatch(r'[0-9a-f]{64}',expect) or not secrets.compare_digest(expect,fp):
        raise Rejected('peer key does not match the independently verified fingerprint')
    mine=fingerprint(read(s/'public.pem',KEY_MAX))
    if mine==fp:
        raise Rejected('use two separate keys')
    return {
        'v':1,'local_role':role,'local_public_key_sha256':mine,
        'peer_role':other(role),'pinned_peer_public_key_sha256':fp,'board':BOARD,
        'approve_by':'the owner of this local endpoint, after independently confirming its peer public-key fingerprint',
        'grant_duration_seconds':GRANT_SECS,'message_lifetime_seconds':MSG_SECS,'maximum_future_clock_skew_seconds':ALLOWED_SKEW,
        'directions':[
            {'from':'desk-a','to':'desk-b','operation':'sort_words','scope':'one fictional local ledger result, at most 12 lowercase ASCII words; desk-b is sole executor'},
            {'from':'desk-b','to':'desk-a','operation':'review_result','scope':'return a signed result bound to an existing request; desk-a verifies it, never executes the request'}],
        'storage_and_transport':'endpoint owner permits access to its own key/ledger; files or explicit HTTP(S) destination only; binding loopback requires a separate start command',
        'exceptions':'signed out-of-scope operations wait for the owner; unsigned, tampered, expired or wrong-audience messages cannot act; no external side effects',
        'revocation':'each owner may revoke its local grant immediately; rotate keys by pairing fresh endpoint stores and revoking obsolete stores',
    }


def connect(s):
    return sqlite3.connect((s/'ledger.db').resolve().as_uri()+'?mode=rw',uri=True,timeout=6)


def setup(a):
    peer=read(a.peer_public,KEY_MAX)
    p=scope(a.state,peer,a.expected_peer_sha256)
    approval=sha(pack(p))
    print(json.dumps({'approval_digest_sha256':approval,'reciprocal_permission_bundle':p},indent=2),flush=True)
    if a.cmd=='plan':
        return
    if a.approve_bundle is None:
        if not sys.stdin.isatty():
            raise Rejected('approve interactively or supply the reviewed digest')
        try:
            answer=input('Approve this complete reciprocal bundle once? Type yes: ')
        except EOFError:
            answer=''
        if answer!='yes':
            print(json.dumps({'outcome':'not_approved'}))
            return
    elif not secrets.compare_digest(a.approve_bundle,approval):
        raise Rejected('approval must match the displayed bundle digest')
    # Exclusive creation prevents changing a peer or reviving a revoked endpoint silently.
    with (a.state/'peer.pem').open('xb') as f:
        f.write(peer)
    with (a.state/'ledger.db').open('xb'):
        pass
    with connect(a.state) as d:
        d.executescript(SCHEMA)
        deadline=int(time.time())+GRANT_SECS
        d.execute('INSERT INTO grant_state(config,deadline) VALUES (?,?)',(pack(p).decode(),deadline))
    print(json.dumps({'outcome':'active','expires_unix':deadline}))


def grant(d,state):
    r=d.execute('SELECT config,deadline,revoked FROM grant_state').fetchone()
    if not r or r[2] or int(time.time())>=r[1]:
        raise Rejected('endpoint grant expired or revoked')
    g=json.loads(r[0]); role=role_of(state)
    if (role!=g['local_role'] or fingerprint(read(state/'peer.pem',KEY_MAX))!=g['pinned_peer_public_key_sha256']
        or fingerprint(read(state/'public.pem',KEY_MAX))!=g['local_public_key_sha256']):
        raise Rejected('endpoint role or pinned key changed')
    return g


def sign(state, msg):
    raw=pack(msg)
    with tempfile.TemporaryDirectory(prefix='handoff-sign-') as t:
        p=Path(t)/'payload'
        p.write_bytes(DOMAIN+raw)
        sig=openssl('pkeyutl','-sign','-rawin','-inkey',state/'private.pem','-in',p)
    return pack({'payload':b64(raw),'signature':b64(sig)})+b'\n'


def verifies(state,raw,sig):
    with tempfile.TemporaryDirectory(prefix='handoff-verify-') as t:
        p=Path(t)/'payload'; q=Path(t)/'signature'
        p.write_bytes(DOMAIN+raw); q.write_bytes(sig)
        try:
            openssl('pkeyutl','-verify','-rawin','-pubin','-inkey',state/'peer.pem','-in',p,'-sigfile',q)
            return True
        except subprocess.CalledProcessError:
            return False


def msg(role,kind,item,op,words=None,result=None,req=None):
    now=int(time.time())
    return {'v':1,'kind':kind,'actor':role,'audience':other(role),'board':BOARD,'task':item,'nonce':secrets.token_hex(16),
            'issued':now,'expires':now+MSG_SECS,'operation':op,'words':words or [],'result':result or [],'request_sha256':req or ''}


def word_list(words):
    return type(words) is list and len(words)<=MAX_ITEMS and all(type(i) is str and re.fullmatch('[a-z]{1,24}',i) for i in words)


def match(s,pat):
    return type(s) is str and bool(re.fullmatch(pat,s))


def parse(envelope):
    if len(envelope)>BUFSIZE:
        raise Rejected('oversized envelope')
    e=json_load_raw(envelope)
    if type(e) is not dict or set(e)!= {'payload','signature'}:
        raise Rejected('invalid envelope')
    raw=binary(e['payload']); sig=binary(e['signature']); m=json_load_raw(raw)
    if len(sig)!=64 or type(m) is not dict or set(m)!=MSG_KEYS or type(m['v']) is not int or m['v']!=1:
        raise Rejected('invalid schema')
    if not (m['kind'] in ('request','review') and m['actor'] in ACTORS and m['audience'] in ACTORS and m['actor']!=m['audience']
       and all(type(m[n]) is int and 0<m[n]<2**40 for n in ('issued','expires')) and match(m['nonce'],'[a-f0-9]{32}')
       and match(m['board'],'[A-Za-z0-9-]{1,48}') and match(m['task'],'[A-Za-z0-9-]{1,48}') and match(m['operation'],'[a-z_]{1,32}')
       and word_list(m['words']) and word_list(m['result']) and match(m['request_sha256'],'(?:[a-f0-9]{64})?')):
        raise Rejected('invalid fields')
    return m,raw,sig


def body_digest(m):
    return sha(pack({k:m[k] for k in ('actor','audience','board','task','operation','words')}))


def record(d,out,item=None):
    d.execute('INSERT INTO events(outcome,item) VALUES (?,?)',(out,item))
    return {'outcome':out, **({'item':item} if item else {})}


def current_receipt(state,d,item,old):
    if not old or old[1]!='completed' or not old[3]:
        return None
    stored,_,_=parse(old[3])
    if int(time.time())<stored['expires']-ALLOWED_SKEW:
        return old[3]
    # A lost/expired receipt can be refreshed without re-running the task.
    receipt=sign(state,msg('desk-b','review',item,'review_result',result=json.loads(old[2]),req=old[0]))
    d.execute('UPDATE tasks SET receipt=? WHERE id=?',(receipt,item))
    return receipt


def accept(state,envelope):
    try:
        m,raw,sig=parse(envelope)
    except (ValueError,TypeError,RecursionError):
        return {'outcome':'rejected_malformed'},None
    with connect(state) as d:
        d.execute('BEGIN IMMEDIATE')
        try:
            g=grant(d,state)
        except (Rejected,OSError,subprocess.CalledProcessError):
            return record(d,'rejected_grant'),None
        if not verifies(state,raw,sig):
            return record(d,'rejected_signature'),None
        if m['actor']!=g['peer_role'] or m['audience']!=g['local_role'] or m['board']!=BOARD:
            return record(d,'rejected_audience'),None
        now=int(time.time()); item=m['task']
        if not (m['issued']-ALLOWED_SKEW<=now<m['expires'] and 0<m['expires']-m['issued']<=MSG_SECS):
            return record(d,'rejected_time'),None
        digest=sha(raw)
        seen=d.execute('SELECT digest FROM seen WHERE nonce=?',(m['nonce'],)).fetchone()
        old=d.execute('SELECT digest,state,result,receipt FROM tasks WHERE id=?',(item,)).fetchone()
        if seen:
            if seen[0]!=digest:
                return record(d,'rejected_nonce_conflict',item),None
            receipt=current_receipt(state,d,item,old) if old and m['kind']=='request' and old[0]==body_digest(m) else None
            return record(d,'duplicate_envelope',item),receipt
        d.execute('INSERT INTO seen VALUES (?,?)',(m['nonce'],digest))
        if m['kind']=='request' and g['local_role']=='desk-b':
            stable=body_digest(m)
            if old and old[0]!=stable:
                return record(d,'paused_task_conflict',item),None
            if m['operation']!='sort_words':
                if not old:
                    d.execute('INSERT INTO tasks VALUES (?,?,?,NULL,NULL)',(item,stable,'waiting_owner'))
                return record(d,'paused_scope',item),None
            if not m['words'] or m['result'] or m['request_sha256']:
                return record(d,'rejected_arguments',item),None
            if old:
                return record(d,'duplicate_task',item),current_receipt(state,d,item,old)
            result=sorted(m['words'])
            receipt=sign(state,msg('desk-b','review',item,'review_result',result=result,req=stable))
            d.execute('INSERT INTO tasks VALUES (?,?,?,?,?)',(item,stable,'completed',pack(result).decode(),receipt))
            return record(d,'completed',item),receipt
        if m['kind']=='review' and g['local_role']=='desk-a' and m['operation']=='review_result' and not m['words']:
            if not old or m['request_sha256']!=old[0] or pack(m['result']).decode()!=old[2]:
                return record(d,'rejected_unmatched_review',item),None
            if old[1]=='reviewed':
                return record(d,'duplicate_review',item),None
            if old[1]!='sent':
                return record(d,'paused_scope',item),None
            d.execute("UPDATE tasks SET state='reviewed' WHERE id=?",(item,))
            report=record(d,'reviewed',item); report['result']=m['result']
            return report,None
        return record(d,'paused_scope',item),None


def outbound(a):
    if role_of(a.state)!='desk-a':
        raise Rejected('only desk-a initiates requests')
    m=msg('desk-a','request',a.id,a.op,words=a.words)
    if not match(a.id,'[A-Za-z0-9-]{1,48}') or not match(a.op,'[a-z_]{1,32}') or not word_list(a.words):
        raise Rejected('invalid request words or identifiers')
    digest=body_digest(m)
    with connect(a.state) as d:
        d.execute('BEGIN IMMEDIATE'); grant(d,a.state)
        old=d.execute('SELECT digest FROM tasks WHERE id=?',(a.id,)).fetchone()
        if old and old[0]!=digest:
            raise Rejected('task ID already refers to different content')
        envelope=sign(a.state,m)
        if not old:
            d.execute('INSERT INTO tasks VALUES (?,?,?,?,NULL)',(a.id,digest,'sent',pack(sorted(a.words)).decode()))
    return envelope


def send_file(a):
    with a.out.open('xb') as f:
        f.write(outbound(a))
    print(json.dumps({'outcome':'signed_local_request','item':a.id}))


def receive_file(a):
    outcome, response=accept(a.state,read(a.envelope))
    if response is not None and a.review_out is not None:
        with a.review_out.open('xb') as f:
            f.write(response)
    print(json.dumps(outcome))


def status(a):
    with connect(a.state) as d:
        g=d.execute('SELECT deadline, revoked FROM grant_state').fetchone()
        print(json.dumps({'role':role_of(a.state),'grant_expires_unix':g[0],'revoked':bool(g[1]),
            'tasks':[{'id':i,'state':s,'result':json.loads(r) if r is not None and s in ('completed','reviewed') else None}
                     for i,s,r in d.execute('SELECT id,state,result FROM tasks ORDER BY id')],
            'events':d.execute('SELECT outcome,item FROM events ORDER BY id').fetchall()}))


def revoke(a):
    with connect(a.state) as d:
        d.execute('BEGIN IMMEDIATE'); d.execute('UPDATE grant_state SET revoked=1'); record(d,'revoked')
    print(json.dumps({'outcome':'revoked'}))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def endpoint(value):
    u=urlsplit(value)
    if not u.hostname or u.username or u.password or u.fragment or u.query or u.path!='/handoff':
        raise Rejected('use an explicitly chosen /handoff endpoint without embedded credentials')
    if u.scheme=='https':
        return value
    if u.scheme=='http':
        try:
            host=ip_address(u.hostname)
        except ValueError as e:
            raise Rejected('plain HTTP requires the literal loopback address 127.0.0.1') from e
        if str(host)=='127.0.0.1':
            return value
    raise Rejected('use loopback HTTP or HTTPS')


def post(a):
    url=endpoint(a.url)
    if a.ca_file and not url.startswith('https://'):
        raise Rejected('a CA file applies only to HTTPS')
    context=ssl.create_default_context(cafile=str(a.ca_file) if a.ca_file else None)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    request=outbound(a)
    # No redirects, ambient proxies, credentials or disabled certificate checks.
    opener=build_opener(ProxyHandler({}),NoRedirect(),HTTPSHandler(context=context))
    try:
        with opener.open(Request(url,data=request,headers={'Content-Type':MEDIA},method='POST'),timeout=6) as r:
            content=r.read(BUFSIZE+1); media=r.headers.get_content_type()
    except HTTPError as e:
        print(json.dumps({'outcome':'transport_http_error','status':e.code})); return
    except URLError as e:
        if isinstance(e.reason,ssl.SSLCertVerificationError):
            raise Rejected('TLS certificate rejected: no signed exchange occurred') from e
        raise Rejected('transport failed: no signed receipt; check the destination and retry with the same task ID') from e
    if len(content)>BUFSIZE:
        raise Rejected('oversized transport response')
    if media!=MEDIA:
        print(json.dumps({'outcome':'no_verified_receipt','detail':'transport status cannot authenticate the peer'})); return
    outcome,_=accept(a.state,content)
    print(json.dumps(outcome))


def serve(a):
    with connect(a.state) as d:
        grant(d,a.state)
    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.0'

        def setup(self):
            self.request.settimeout(4)
            super().setup()

        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path!='/handoff' or self.headers.get_content_type()!=MEDIA or self.headers.get('Transfer-Encoding'):
                self.send_error(404); return
            lengths=self.headers.get_all('Content-Length') or []
            if len(lengths)!=1 or not match(lengths[0],'[0-9]{1,4}') or not 0<int(lengths[0])<=BUFSIZE:
                self.send_error(413); return
            data=self.rfile.read(int(lengths[0]))
            if len(data)!=int(lengths[0]):
                self.send_error(400); return
            try:
                result, signed=accept(a.state,data)
            except (OSError,sqlite3.DatabaseError,subprocess.CalledProcessError):
                self.send_error(503); return
            body=signed if signed is not None else pack({'outcome':result['outcome']})
            self.send_response(200)
            self.send_header('Content-Type', MEDIA if signed is not None else 'application/json')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.end_headers(); self.wfile.write(body)
    with ThreadingHTTPServer(('127.0.0.1',a.port),Handler) as h:
        print(json.dumps({'listening_at':f'http://127.0.0.1:{h.server_port}/handoff'}),flush=True)
        h.serve_forever()


def cli():
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest='cmd',required=True)
    def add(n,f):
        c=subs.add_parser(n); c.set_defaults(func=f); c.add_argument('--state',type=Path,required=True); return c
    add('keygen',keygen).add_argument('--role',choices=ACTORS,required=True)
    for n in ('plan','activate'):
        c=add(n,setup); c.add_argument('--peer-public',type=Path,required=True); c.add_argument('--expected-peer-sha256',required=True)
        if n=='activate': c.add_argument('--approve-bundle')
    for n,f in [('make',send_file),('post',post)]:
        c=add(n,f); c.add_argument('--id',required=True); c.add_argument('--op',default='sort_words'); c.add_argument('--words',nargs='*',default=[])
        if n=='post':
            c.add_argument('--url',required=True)
            c.add_argument('--ca-file',type=Path,help='trust this CA for this HTTPS request only (e.g. an isolated private test)')
        else: c.add_argument('--out',type=Path,required=True)
    c=add('receive',receive_file); c.add_argument('--envelope',type=Path,required=True); c.add_argument('--review-out',type=Path)
    add('serve',serve).add_argument('--port',type=int,default=8765)
    add('status',status); add('revoke',revoke)
    a=p.parse_args()
    try:
        a.func(a)
    except Rejected as e:
        print(str(e),file=sys.stderr); return 2
    except (OSError,ValueError,sqlite3.DatabaseError,subprocess.CalledProcessError) as e:
        print(f'operation failed: {type(e).__name__}',file=sys.stderr); return 2
    return 0


if __name__=='__main__':
    sys.exit(cli())
