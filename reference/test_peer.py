import concurrent.futures
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

import peer

HERE = Path(__file__).resolve().parent


def find_plan(stdout):
    return json.JSONDecoder().raw_decode(stdout)[0]


class IndependentPeers(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.dirs=[self.root/'installation-a', self.root/'installation-b']
        self.states=[]; self.fps=[]
        for i,d in enumerate(self.dirs):
            d.mkdir(); shutil.copyfile(HERE/'peer.py',d/'peer.py')
            state=d/'owner-state'; self.states.append(state)
            self.fps.append(self.run_cli(i,'keygen','--role',peer.ACTORS[i])['public_key_sha256'])
        self.exchanged=[]
        for i,d in enumerate(self.dirs):
            copy=d/'received-public.pem'
            shutil.copyfile(self.states[1-i]/'public.pem',copy)
            self.exchanged.append(copy)
        for i in range(2):
            p=self.pair_args(i)
            digest=self.run_cli(i,'plan',*p,first_json=True)['approval_digest_sha256']
            self.assertEqual(self.run_cli(i,'activate',*p,'--approve-bundle',digest)['outcome'],'active')
        self.assertNotEqual(self.fps[0],self.fps[1])
        self.assertNotEqual((self.states[0]/'ledger.db').stat().st_ino,(self.states[1]/'ledger.db').stat().st_ino)
        self.assertEqual([p.name for p in self.dirs[0].glob('*.pem')], ['received-public.pem'])
        self.assertEqual([p.name for p in self.dirs[1].glob('*.pem')], ['received-public.pem'])

    def pair_args(self,i):
        return ['--peer-public',str(self.exchanged[i]),'--expected-peer-sha256',self.fps[1-i]]

    def cli(self,i,cmd,*args):
        return [sys.executable,'-B','peer.py',cmd,'--state',str(self.states[i]),*map(str,args)]

    def run_cli(self,i,cmd,*args,first_json=False):
        stdout=subprocess.check_output(self.cli(i,cmd,*args),cwd=self.dirs[i],text=True,timeout=9)
        return find_plan(stdout) if first_json else json.loads(stdout.splitlines()[-1])

    def tcp(self):
        p=subprocess.Popen(self.cli(1,'serve','--port','0'),cwd=self.dirs[1],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        def close():
            p.terminate(); p.communicate(timeout=5)
        self.addCleanup(close)
        return json.loads(p.stdout.readline())['listening_at']

    def http(self,url,body):
        r=urllib.request.Request(url,data=body,headers={'Content-Type':peer.MEDIA},method='POST')
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=5) as x:
            data=x.read(peer.BUFSIZE+1)
            return (x.headers.get_content_type(),data)

    def make(self,name='request',operation='sort_words',item='demo-01',words=None):
        p=self.root/name
        self.run_cli(0,'make','--id',item,'--out',p,'--op',operation,'--words',*(words or ['cloud','bolt','stone']))
        return p

    def test_independent_process_http_round_trip_and_semantic_duplicate(self):
        url=self.tcp()
        self.assertEqual(self.run_cli(0,'post','--url',url,'--id','demo-01','--words','cloud','bolt','stone'),
                         {'outcome':'reviewed','item':'demo-01','result':['bolt','cloud','stone']})
        duplicate=self.run_cli(0,'post','--url',url,'--id','demo-01','--words','cloud','bolt','stone')['outcome']
        self.assertIn(duplicate,('duplicate_envelope','duplicate_review'))
        a=self.run_cli(0,'status'); b=self.run_cli(1,'status')
        self.assertEqual(a['tasks'][0]['state'],'reviewed');self.assertEqual(b['tasks'][0]['state'],'completed')
        self.assertEqual(sum(row[0]=='completed' for row in b['events']),1)
        self.assertIn(['duplicate_task','demo-01'],b['events'])

    def test_file_round_trip_with_only_signed_files_crossed(self):
        p=self.make(); review=self.root/'review.json'
        self.assertEqual(self.run_cli(1,'receive','--envelope',p,'--review-out',review)['outcome'],'completed')
        self.assertEqual(self.run_cli(0,'receive','--envelope',review)['outcome'],'reviewed')

    def test_tamper_and_signed_scope_exception(self):
        url=self.tcp(); p=self.make()
        original=json.loads(p.read_bytes()); altered=json.loads(peer.binary(original['payload']))
        altered['words']=['changed']; original['payload']=peer.b64(peer.pack(altered))
        self.assertEqual(json.loads(self.http(url,peer.pack(original))[1])['outcome'],'rejected_signature')
        self.assertEqual(self.run_cli(1,'status')['tasks'],[])
        unknown=self.make('outside','send_notice','demo-02')
        self.assertEqual(json.loads(self.http(url,unknown.read_bytes())[1])['outcome'],'paused_scope')
        self.assertEqual(self.run_cli(1,'status')['tasks'],[{'id':'demo-02','result':None,'state':'waiting_owner'}])

    def test_concurrent_exact_replay_returns_one_cached_signed_result(self):
        url=self.tcp(); raw=self.make().read_bytes()
        with concurrent.futures.ThreadPoolExecutor(2) as e:
            results=list(e.map(lambda _:self.http(url,raw), range(2)))
        self.assertEqual(results[0],results[1]); self.assertEqual(results[0][0],peer.MEDIA)
        self.assertEqual(sum(row[0]=='completed' for row in self.run_cli(1,'status')['events']),1)

    def test_expired_review_can_refresh_without_duplicate_effect(self):
        url=self.tcp(); packet=self.make()
        media, initial=self.http(url,packet.read_bytes()); self.assertEqual(media,peer.MEDIA)
        m,_,_=peer.parse(initial); now=int(time.time()); m['issued']=now-130;m['expires']=now-10
        with sqlite3.connect(self.states[1]/'ledger.db') as d:
            d.execute('UPDATE tasks SET receipt=? WHERE id=?',(peer.sign(self.states[1],m),'demo-01'))
        self.assertEqual(self.run_cli(0,'post','--url',url,'--id','demo-01','--words','cloud','bolt','stone')['outcome'],'reviewed')
        self.assertEqual(sum(row[0]=='completed' for row in self.run_cli(1,'status')['events']),1)

    def test_peer_pin_mismatch_and_revocation(self):
        bad=subprocess.run(self.cli(0,'plan','--peer-public',self.exchanged[0],'--expected-peer-sha256','0'*64),cwd=self.dirs[0],capture_output=True)
        self.assertEqual(bad.returncode,2)
        p=self.make(); self.run_cli(1,'revoke')
        self.assertEqual(self.run_cli(1,'receive','--envelope',p)['outcome'],'rejected_grant')
        self.assertEqual(self.run_cli(1,'status')['tasks'],[])

    def test_expired_and_wrong_audience_signed_packets(self):
        msg,_,_=peer.parse(self.make().read_bytes()); now=int(time.time())
        msg['issued']=now-170;msg['expires']=now-50
        stale=self.root/'stale';stale.write_bytes(peer.sign(self.states[0],msg))
        self.assertEqual(self.run_cli(1,'receive','--envelope',stale)['outcome'],'rejected_time')
        msg['issued']=now;msg['expires']=now+120;msg['board']='wrong-board';wrong=self.root/'wrong';wrong.write_bytes(peer.sign(self.states[0],msg))
        self.assertEqual(self.run_cli(1,'receive','--envelope',wrong)['outcome'],'rejected_audience')
        self.assertEqual(self.run_cli(1,'status')['tasks'],[])

    def test_wrong_key_claim_and_unmatched_review(self):
        msg=peer.msg('desk-b','review','unexpected','review_result',result=['bolt'],req='1'*64)
        wrong=self.root/'wrong-key';wrong.write_bytes(peer.sign(self.states[0],msg))
        self.assertEqual(self.run_cli(0,'receive','--envelope',wrong)['outcome'],'rejected_signature')
        true=self.root/'unmatched';true.write_bytes(peer.sign(self.states[1],msg))
        self.assertEqual(self.run_cli(0,'receive','--envelope',true)['outcome'],'rejected_unmatched_review')

    def test_bad_json_and_non_loopback_cleartext_endpoint_rejected(self):
        malformed=self.root/'malformed';malformed.write_bytes(b'{"payload":"x","payload":"x","signature":"x"}')
        self.assertEqual(self.run_cli(1,'receive','--envelope',malformed)['outcome'],'rejected_malformed')
        with self.assertRaises(peer.Rejected): peer.endpoint('http://192.0.2.1/handoff')
        with self.assertRaises(peer.Rejected): peer.endpoint('https://person:placeholder-credential' + chr(64) + 'example.invalid/handoff')


if __name__=='__main__':
    unittest.main(verbosity=2)
