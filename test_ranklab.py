import subprocess, sys, time, unittest, json, socket
from urllib.request import urlopen
from urllib.error import HTTPError
from ranker import Search,score

class RankLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Search()
        cls.fit=cls.engine.train()
    def test_no_family_leakage(self):
        split={x:{q['family'] for q in self.engine.queries if q['split']==x} for x in ('train','validation','test')}
        self.assertFalse(split['train']&split['test'] or split['train']&split['validation'] or split['test']&split['validation'])
        self.assertEqual(len({q['id'] for q in self.engine.queries}),len(self.engine.queries))
    def test_metric_examples(self):
        self.assertEqual(score(['a','b'],{'a':3})['ndcg@10'],1)
        self.assertEqual(score(['b','a'],{'a':3})['mrr@10'],.5)
        self.assertEqual(score(['b'],{'a':3})['recall@10'],0)
    def test_empty_and_same_candidate_set(self):
        self.assertEqual(self.engine.search('nothingfitsranklabzzz')['bm25'],[])
        for q in self.engine.queries:
            c=self.engine.candidates(q['q'])
            self.assertEqual({x['doc']['id'] for x in c},{x['doc']['id'] for x in self.engine.rerank(c,self.engine.weights)})
    def test_heldout_and_deterministic(self):
        report=self.engine.metrics('test')
        self.assertEqual(report['query_count'],49)
        self.assertGreater(report['reranked']['ndcg@10'],report['bm25']['ndcg@10'])
        other=Search()
        self.assertEqual(other.train(),self.fit)
        self.assertEqual(other.weights,self.engine.weights)
    def test_user_http_entrypoint(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            port=s.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        with subprocess.Popen([sys.executable,'run.py','--no-browser','--port',str(port)],stdout=subprocess.PIPE,stderr=subprocess.PIPE) as process:
            try:
                for _ in range(60):
                    try:
                        with urlopen(base,timeout=.3) as response: self.assertIn(b'RankLab',response.read())
                        break
                    except OSError: time.sleep(.1)
                else:
                    self.fail('App did not start')
                with urlopen(base+'/api/search?q=budget%20desk') as r:
                    payload=json.load(r)
                    self.assertEqual(payload['reranked'][0]['id'],'desk:basic')
                    self.assertIn('grades',payload['graded'])
                with urlopen(base+'/api/evaluation') as r: self.assertEqual(json.load(r)['test']['query_count'],49)
                with self.assertRaises(HTTPError) as ctx: urlopen(base+'/api/search')
                self.assertEqual(ctx.exception.code,400)
            finally:
                process.terminate()
if __name__=='__main__': unittest.main()
