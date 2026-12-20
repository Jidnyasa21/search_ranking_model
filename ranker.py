"""Lexical retrieval with a learned, interpretable pairwise logistic reranker."""
from collections import Counter, defaultdict
from math import exp, log, log2
import random,re
from data import create
TOKEN=re.compile(r"[a-z0-9]+")
def tokens(s): return TOKEN.findall(s.lower())

class BM25:
    def __init__(self,docs,k1=1.5,b=.75):
        self.n=len(docs); self.k1=k1; self.b=b
        self.freq=[Counter(tokens(d["title"]+" "+d["body"]+" "+d["family"]+" "+d["kind"])) for d in docs]
        self.lens=[sum(c.values()) for c in self.freq]; self.av=sum(self.lens)/self.n
        df=Counter(t for counts in self.freq for t in counts)
        self.idf={t:log(1+(self.n-n+.5)/(n+.5)) for t,n in df.items()}
    def score(self,q):
        terms=set(tokens(q)); out=[]
        for c,l in zip(self.freq,self.lens):
            k=self.k1*(1-self.b+self.b*l/self.av)
            out.append(sum(self.idf[t]*(c[t]*(self.k1+1))/(c[t]+k) for t in terms if t in c))
        return out

NAMES=["BM25 (normalized)","Title term coverage","Feature term coverage","Exact phrase in title",
       "Guide intent match","Accessory intent match","Shop intent match","Budget price match","Family term match"]
ACC=set(tokens("case cover brush rest mat cable patch pouch tag stakes handle strap mount pad visor ink refill sleeve pack blade adapter filter bit chain tray laces bulb"))
GUIDE=set(tokens("guide advice comparison learn compare review"))
BUDGET=set(tokens("budget cheap affordable inexpensive low cost"))
def features(q,d,bm):
    qt=set(tokens(q)); title=set(tokens(d["title"])); kind=d["kind"]
    guide=bool(qt&GUIDE); accessory=bool(qt&ACC) and not guide; shop=not (guide or accessory)
    listed={t for f in d["features"] for t in tokens(f)}
    clean=" ".join(tokens(q))
    return [bm, len(qt&title)/max(1,len(qt)), len(qt&listed)/max(1,len(qt)),
            float(bool(clean) and clean in " ".join(tokens(d["title"]))),
            float(guide and kind=="Guide"),float(accessory and kind=="Accessory"),float(shop and kind=="Product"),
            float(kind=="Product" and bool(qt&BUDGET))*(1-min(d["price"]/250,1)),
            float(bool(qt&set(tokens(d["family"]))))]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def sigmoid_neg(x): return 1/(1+exp(max(-50,min(50,x))))

class Search:
    def __init__(self,candidate_count=16):
        self.docs,self.queries=create()
        self.bm=BM25(self.docs); self.candidate_count=candidate_count
        self.cached={q["id"]:self.candidates(q["q"]) for q in self.queries}
        self.weights=[0.]*len(NAMES)
    def candidates(self,q):
        scores=self.bm.score(q)
        chosen=sorted((i for i,s in enumerate(scores) if s>0),key=lambda i:(-scores[i],self.docs[i]["id"]))[:self.candidate_count]
        return [{"doc":self.docs[i],"bm25":scores[i],"f":features(q,self.docs[i],scores[i]/scores[chosen[0]])} for i in chosen]
    @staticmethod
    def rerank(rows,w):
        return sorted(rows,key=lambda x:(-dot(x["f"],w),-x["bm25"],x["doc"]["id"]))
    def train(self):
        pairs=[]
        for q in self.queries:
            if q["split"]!="train": continue
            work=self.cached[q["id"]]
            for a in work:
                for b in work:
                    diff=q["rel"].get(a["doc"]["id"],0)-q["rel"].get(b["doc"]["id"],0)
                    if diff>0: pairs.append(([x-y for x,y in zip(a["f"],b["f"])],diff))
        best=(-1,None,None); trace=[]
        for reg in (.001,.006,.018,.06):
            w=[0.]*len(NAMES); rng=random.Random(31)
            for epoch in range(18):
                rng.shuffle(pairs); lr=.025/(1+epoch*.13)
                for x,d in pairs:
                    z=sigmoid_neg(dot(x,w))*(1+(d-1)*.4)
                    w=[p+lr*(z*r-reg*p) for p,r in zip(w,x)]
            val=self.metrics("validation",w)["reranked"]["ndcg@10"]; trace.append({"l2":reg,"validation_ndcg@10":val})
            if val>best[0]+1e-10: best=(val,w,reg)
        self.weights=best[1]
        return {"train_pairs":len(pairs),"selected_l2":best[2],"validation_sweep":trace}
    def search(self,q):
        rows=self.candidates(q)
        def render(r):
            return dict(r["doc"],bm25=round(r["bm25"],3),score=round(dot(r["f"],self.weights),3),
                signals=[{"name":k,"value":round(v*w,3)} for k,v,w in zip(NAMES,r["f"],self.weights) if abs(v*w)>.005])
        return {"bm25":[render(r) for r in rows[:10]],"reranked":[render(r) for r in self.rerank(rows,self.weights)[:10]]}
    def metrics(self,split,w=None):
        w=self.weights if w is None else w; stats=defaultdict(list)
        examples=[]
        for q in self.queries:
            if q["split"]!=split: continue
            rows=self.cached[q["id"]]; old=[r["doc"]["id"] for r in rows]; new=[r["doc"]["id"] for r in self.rerank(rows,w)]
            b,m=score(old,q["rel"]),score(new,q["rel"])
            for name,ms in (("bm25",b),("reranked",m)):
                stats[name].append(ms)
            examples.append({"query":q["q"],"family":q["family"],"bm25":b["ndcg@10"],"reranked":m["ndcg@10"],
                "grades":q["rel"]})
        avg={key:{m:sum(p[m] for p in arr)/len(arr) for m in arr[0]} for key,arr in stats.items()}
        return dict(avg,query_count=len(examples),examples=examples)

def score(ids,rel,k=10):
    grades=[rel.get(i,0) for i in ids[:k]]
    def dcg(gr): return sum((2**g-1)/log2(i+2) for i,g in enumerate(gr))
    ideal=dcg(sorted(rel.values(),reverse=True)[:k])
    positive=sum(g>0 for g in rel.values())
    return {"ndcg@10":dcg(grades)/ideal if ideal else 0.0,
            "mrr@10":next((1/(i+1) for i,g in enumerate(grades) if g>0),0.0),
            "recall@10":sum(g>0 for g in grades)/positive if positive else 0.0}
