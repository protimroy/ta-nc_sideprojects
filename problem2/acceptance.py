"""Seeded black-box CLI benchmark. Independent literal pin and burst tables.
Not a vendor HDL comparison. Run from problem2: python acceptance.py
"""
import io
import json
import random
import sys
from simulator import run_trace

ADDR=("H8","H3","H7","J2","J8","J3","J7","K2","K8","K3","H2","K7","L2")
DQ=("C8","C2","D7","D3")
SEQ={4:((0,1,2,3),(1,2,3,0),(2,3,0,1),(3,0,1,2)),
     8:((0,1,2,3,4,5,6,7),(1,2,3,0,5,6,7,4),(2,3,0,1,6,7,4,5),
        (3,0,1,2,7,4,5,6),(4,5,6,7,0,1,2,3),(5,6,7,4,1,2,3,0),
        (6,7,4,5,2,3,0,1),(7,4,5,6,3,0,1,2))}
BITS={"ACT":(0,1,1),"WR":(1,0,0),"RD":(1,0,1),"PRE":(0,1,0),"LM":(0,0,0),"REF":(0,0,1)}
def column_bus(c):
    return c%1024+2048*(c//1024)
def order(c,bl,interleaved):
    off=c%bl
    return [c-off+x for x in (tuple(off^i for i in range(bl)) if interleaved else SEQ[bl][off])]
def case(seed):
    rng=random.Random(seed)
    bl=4 if seed%2==0 else 8
    cl=3+(seed//2)%2
    il=bool((seed//4)%2)
    bank=(seed//8)%4
    row=rng.choice([0,8191,rng.randrange(8192)])
    # Distinct start columns within the same aligned burst group.
    base=rng.choice([0,1024,2048-bl,rng.randrange(2048//bl)*bl])
    c1=base+rng.randrange(bl)
    c2=base+(c1-base+1)%bl
    cmd={0:("LM",0,(2 if bl==4 else 3)|(cl<<4)|(int(il)<<3)|0x400),
         3:("ACT",bank,row),6:("WR",bank,column_bus(c1)),
         24:("WR",bank,column_bus(c2)),42:("RD",bank,column_bus(c1)),
         60:("PRE",bank,0),65:("REF",0,0),82:("ACT",bank,row),
         85:("RD",bank,column_bus(c2))}
    host={}
    mem={}
    for cy,c,masked in [(6,c1,False),(24,c2,True)]:
        start=2*(cy+cl-1)
        host[start-1]={"B7":0,"A8":1}
        for j,col in enumerate(order(c,bl,il)):
            v=rng.randrange(16); mask=masked and j%2==0
            host[start+j]={"B7":1-j%2,"A8":j%2,"B3":int(mask),**{p:(v>>i)&1 for i,p in enumerate(DQ)}}
            if not mask:mem[col]=v
    expected={}
    for cy,c in [(42,c1),(85,c2)]:
        start=2*(cy+cl)
        for h in [start-2,start-1]:
            expected[h]=[None,None,None,None,0,1]
        for j,col in enumerate(order(c,bl,il)):
            v=mem[col]
            expected[start+j]=[(v>>i)&1 for i in range(4)]+[1-j%2,j%2]
    inputs=[]
    for h in range(2*(85+cl)+bl+2):
        p={"E8":int(h%2==0),"F8":h%2}
        if h%2==0:
            p.update({"F2":1,"G8":1})
            if h//2 in cmd:
                name,b,a=cmd[h//2]
                r,c,w=BITS[name]
                p.update({"G8":0,"F7":r,"G7":c,"F3":w,"G2":b&1,"G3":b>>1})
                p.update({pin:(a>>i)&1 for i,pin in enumerate(ADDR)})
        p.update(host.get(h,{}));inputs.append(p)
    out=io.StringIO()
    rc=run_trace(io.StringIO("\n".join(map(json.dumps,inputs))),out,initialized=True)
    rows=[json.loads(s) for s in out.getvalue().splitlines()]
    if rc or len(rows)!=len(inputs):
        raise AssertionError((seed,rows[-1]))
    for h,r in enumerate(rows):
        actual=[r["pins"][p] for p in DQ+("B7","A8")]
        want=expected.get(h,[None]*6)
        if actual!=want or r["time_ns"]!=2.5*h:
            raise AssertionError((seed,h,want,actual))
    return len(rows),2*bl

def main():
    samples=words=0
    for seed in range(61000,61064):
        n,w=case(seed);samples+=n;words+=w
    print(json.dumps({"cases":64,"passed":64,"half_cycles":samples,"read_words":words,
                      "banks":4,"burst_lengths":[4,8],"cas":[3,4],
                      "oracle":"literal pin mapping and burst tables; not external HDL"}))
    return 0

if __name__=="__main__":sys.exit(main())
