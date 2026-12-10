"""End-to-end HTTP tests of both real execution adapters."""
import base64,json,os,subprocess,sys,time,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parent.parent
port=18765
p=subprocess.Popen([sys.executable,str(root/"demo/server.py")],env={**os.environ,"PORT":str(port)})
def req(path,data=None,kind="application/json"):
    with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:"+str(port)+path,data=data,headers={"Content-Type":kind}),timeout=100) as r:return r.read()
try:
    for _ in range(50):
        try:
            assert b"Timing Lab" in req("/")
            break
        except OSError:time.sleep(.1)
    else:raise RuntimeError("server startup failed")
    sample=req("/sample")
    p1=json.loads(req("/invert",sample,"image/png"))
    assert p1["status"]=="pixel_match_candidate",p1
    assert p1["code"]["signal"][1]["data"]==["B8","3F","19"]
    assert base64.b64decode(p1["preview"])==sample
    trace=json.loads(req("/example"))["trace"]
    p2=json.loads(req("/simulate",json.dumps({"trace":trace,"initialized":True}).encode()))
    assert p2["status"]=="pass" and len(p2["rows"])==29,p2
    assert [sum(r["pins"][k]<<i for i,k in enumerate(("C8","C2","D7","D3"))) for r in p2["rows"][24:28]]==[10,5,15,0]
    assert b"Challenges, failure modes" in req("/writeup")
    print(json.dumps({"p1":p1["status"],"p1_preview_identical":True,"p2":p2["status"],"p2_samples":29,"p2_readback":[10,5,15,0],"writeup":True}))
finally:
    p.terminate();p.wait(timeout=5)
