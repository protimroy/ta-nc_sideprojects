"""Local-only demo server. Standard-library HTTP; no external API calls."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import base64,json,os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parent.parent
HERE=Path(__file__).resolve().parent
LIMIT=8*1024*1024
def run(args,**kw):
    return subprocess.run(args,capture_output=True,timeout=90,**kw)
def invert_image(raw):
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("PNG required")
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder);(d/"input.png").write_bytes(raw)
        r=run(["node",str(ROOT/"problem1/demo_inverse.mjs"),str(d/"input.png"),str(d/"result.json"),str(d/"preview.png")])
        if r.returncode:raise ValueError(r.stderr.decode(errors="replace")[-500:])
        result=json.loads((d/"result.json").read_text())
        if (d/"preview.png").exists():result["preview"]=base64.b64encode((d/"preview.png").read_bytes()).decode()
        return result
def simulate(trace,initialized):
    if type(initialized) is not bool:raise ValueError("initialized must be boolean")
    if not isinstance(trace,str) or len(trace.splitlines())>200000:raise ValueError("trace limit: 200000 lines")
    args=[sys.executable,str(ROOT/"problem2/simulator.py")]
    if initialized:args.append("--initialized")
    r=run(args,input=trace.encode())
    rows=[json.loads(line) for line in r.stdout.splitlines()]
    if not rows:raise ValueError("empty trace or simulator failure")
    return {"status":"pass" if r.returncode==0 else "error","rows":rows}
class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200,kind="application/json"):
        self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff");self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
    def reply(self,obj,status=200):
        self.send(json.dumps(obj).encode(),status)
    def do_GET(self):
        if self.path=="/":self.send((HERE/"index.html").read_bytes(),kind="text/html; charset=utf-8")
        elif self.path=="/sample":
            r=run(["node",str(ROOT/"problem1/demo_sample.mjs")])
            if r.returncode:self.reply({"error":"sample generation failed"},500)
            else:self.send(r.stdout,kind="image/png")
        elif self.path=="/example":self.reply({"trace":(ROOT/"problem2/fixtures/write_read.jsonl").read_text()})
        elif self.path=="/writeup":self.send((ROOT/"SOLUTIONS.md").read_bytes(),kind="text/plain; charset=utf-8")
        else:self.reply({"error":"not found"},404)
    def do_POST(self):
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=LIMIT:raise ValueError("invalid body size (8 MiB maximum)")
            raw=self.rfile.read(size)
            if self.path=="/invert":result=invert_image(raw)
            elif self.path=="/simulate":
                obj=json.loads(raw);result=simulate(obj["trace"],obj.get("initialized",True))
            else:self.reply({"error":"not found"},404);return
            self.reply(result)
        except (ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as exc:self.reply({"error":str(exc)},400)
if __name__=="__main__":
    port=int(os.environ.get("PORT","8765"))
    print(f"Demo: http://127.0.0.1:{port}",flush=True)
    HTTPServer(("127.0.0.1",port),Handler).serve_forever()
