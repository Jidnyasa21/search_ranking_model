"""Run with Python 3.10+; no third-party dependencies."""
import argparse, json, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from ranker import Search,NAMES

def start():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8077)
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--evaluate",action="store_true")
    a=p.parse_args()
    engine=Search(); fit=engine.train()
    test=engine.metrics("test"); val=engine.metrics("validation")
    report={"test":test,"validation":val,"training":fit,
            "documents":len(engine.docs),"families":len({x['family'] for x in engine.docs}),
            "weights":dict(zip(NAMES,engine.weights))}
    if a.evaluate:
        print(json.dumps(report,indent=2)); return
    index=(Path(__file__).parent/"index.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def reply(self,code,body,mime="application/json; charset=UTF-8"):
            if not isinstance(body,bytes): body=json.dumps(body).encode("utf-8")
            self.send_response(code); self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            path=urlsplit(self.path)
            if path.path=="/": return self.reply(200,index,"text/html; charset=UTF-8")
            if path.path=="/api/evaluation": return self.reply(200,report)
            if path.path=="/api/search":
                q=parse_qs(path.query).get("q",[""])[0].strip()
                if not q or len(q)>140: return self.reply(400,{"error":"Enter a query between 1 and 140 characters."})
                result=engine.search(q)
                match=next((v for v in test["examples"] if v["query"].lower()==q.lower()),None)
                return self.reply(200,dict(result,graded=match))
            self.reply(404,{"error":"Not found"})
        def log_message(self,*args): pass
    address=f"http://127.0.0.1:{a.port}"
    with ThreadingHTTPServer(("127.0.0.1",a.port),Handler) as server:
        print(f"RankLab ready at {address} (Ctrl+C to stop)",flush=True)
        if not a.no_browser:
            launch=threading.Timer(.45,webbrowser.open,args=(address,)); launch.daemon=True; launch.start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
if __name__=="__main__": start()
