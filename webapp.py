"""Optional loopback-only browser interface for ORBITLAB."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import argparse
import json
import math
import threading
from experiment import run_experiment
from orbitlab import simulate, kepler_reference

HTML = Path(__file__).with_name("webapp.html")
SPATIAL = HTML.with_name("spatial.html")
CATALOGS = {name: HTML.parent / "benchmarks" / ("cr3bp-"+name+".json")
            for name in ("earth-moon","saturn-titan")}


EXPERIMENT_SLOT = threading.BoundedSemaphore(1)

class Handler(BaseHTTPRequestHandler):
    def send(self, data, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        host=self.headers.get("Host")
        allowed={f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
        if host not in allowed or self.headers.get("Origin")!="http://"+host:
            self.send(b"Invalid origin","text/plain",403);return
        if self.path!="/api/experiment":
            self.send(b"Not found","text/plain",404);return
        if self.headers.get("Transfer-Encoding") or self.headers.get_content_type()!="application/json":
            self.send(b"Expected JSON","text/plain",415);return
        def error(message,code=400):
            self.send(json.dumps({"error":message}).encode(),"application/json",code)
        try:
            size=int(self.headers.get("Content-Length","-1"))
            if not 1<=size<=4096:raise ValueError("Invalid request size.")
        except ValueError:
            error("Request size must be 1?4096 bytes.");return
        if not EXPERIMENT_SLOT.acquire(blocking=False):
            error("Another spatial experiment is running.",429);return
        try:
            self.connection.settimeout(5)
            raw=self.rfile.read(size)
            if len(raw)!=size:raise ValueError("Incomplete request.")
            from cr3bp import unique
            payload=json.loads(raw,object_pairs_hook=unique)
            result=run_experiment(payload)
            data=json.dumps(result,allow_nan=False).encode()
        except (ValueError,TypeError,KeyError,OverflowError,OSError) as exc:
            error(str(exc));return
        finally:
            EXPERIMENT_SLOT.release()
        self.send(data,"application/json")

    def do_GET(self):
        # Prevent DNS-rebinding requests from untrusted origins.
        if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
            self.send(b"Invalid host","text/plain",403)
            return
        url=urlsplit(self.path)
        if url.path=="/":
            self.send(HTML.read_bytes(),"text/html; charset=utf-8")
        elif url.path=="/spatial":
            self.send(SPATIAL.read_bytes(),"text/html; charset=utf-8")
        elif url.path.startswith("/api/catalog/"):
            key=url.path[len("/api/catalog/"):]
            if key not in CATALOGS or url.query:
                self.send(b"Unknown catalog case","text/plain",404)
            else:
                self.send(CATALOGS[key].read_bytes(),"application/json")
        elif url.path=="/api/simulate":
            try:
                q=parse_qs(url.query,strict_parsing=True,max_num_fields=4)
                if set(q)!={"e","steps","periods","method"} or any(len(v)!=1 for v in q.values()):
                    raise ValueError("invalid parameters")
                e=float(q["e"][0]); steps=int(q["steps"][0]); periods=float(q["periods"][0]); method=q["method"][0]
                if not (0<=e<=.85 and 128<=steps<=8192 and .25<=periods<=5):
                    raise ValueError("parameters outside interactive limits")
                rows=list(simulate(e,steps,periods,method))
                stride=max(1,math.ceil(steps/1024))
                sampled=rows[::stride]
                if sampled[-1] is not rows[-1]:sampled.append(rows[-1])
                points=[]
                for row in sampled:
                    ref=kepler_reference(e,row["t"])
                    points.append([row["t"],row["x"],row["y"],ref.x,ref.y,row["position_error"]])
                data=json.dumps({"points":points,"summary":rows[-1]},allow_nan=False).encode()
                self.send(data,"application/json")
            except (ValueError,OverflowError,TypeError):
                self.send(b'{"error":"Invalid inputs or unstable simulation. Increase steps or reduce eccentricity."}',"application/json",400)
        else:self.send(b"Not found","text/plain",404)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error("port must be 1024-65535")
    with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
        print(f"ORBITLAB: http://127.0.0.1:{args.port}",flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass

if __name__=="__main__":main()
