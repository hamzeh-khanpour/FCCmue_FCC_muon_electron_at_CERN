"""Streaming, strict LHE reader (plain or gzip). E,px,py,pz convention."""
import gzip
import math
import re
from dataclasses import dataclass
from pathlib import Path
import numpy as np

def number(s):
    v=float(s.replace("D","E").replace("d","e"))
    if not math.isfinite(v):
        raise ValueError("Nonfinite LHE numeric value")
    return v

@dataclass
class Particle:
    index: int
    pdg: int
    status: int
    mothers: tuple
    p: np.ndarray
    mass: float

@dataclass
class Event:
    index: int
    process: int
    weight: float
    particles: list

class LHE:
    def __init__(self,path):
        self.path=Path(path)
    def __enter__(self):
        opener=gzip.open if self.path.suffix==".gz" else open
        self.f=opener(self.path,"rt",encoding="utf-8",errors="strict")
        try:
            header=[]
            for line in self.f:
                if re.match(r"\s*<init(?:\s[^>]*)?>\s*$",line):
                    break
                header.append(line)
            else:
                raise ValueError("Missing LHE init block")
            self.header="".join(header)
            rows=[]
            for line in self.f:
                t=line.strip()
                if t=="</init>":
                    break
                if t and not t.startswith(("#","<")):
                    rows.append(t.split("#",1)[0].split())
            else:
                raise ValueError("Incomplete init")
            a=rows[0]
            if len(a)<10 or len(rows)!=1+int(a[9]):
                raise ValueError("Malformed init")
            self.beams=(int(a[0]),int(a[1]))
            self.energies=(number(a[2]),number(a[3]))
            self.idwtup=int(a[8])
            self.processes=[(number(r[0]),number(r[1]),number(r[2]),int(r[3])) for r in rows[1:]]
            if not self.processes or any(r[1]<0 for r in self.processes):
                raise ValueError("Invalid LHE process normalization")
            self.sigma_pb=sum(r[0] for r in self.processes)
            self.error_pb=math.sqrt(sum(r[1]**2 for r in self.processes))
            return self
        except Exception:
            self.f.close()
            raise
    def __exit__(self,*args):
        self.f.close()
    def events(self):
        count=0; complete=False
        for line in self.f:
            t=line.strip()
            if t=="</LesHouchesEvents>":
                complete=True
                break
            if not re.match(r"<event(?:\s[^>]*)?>$",t):
                continue
            rows=[]
            for line in self.f:
                s=line.strip()
                if s=="</event>":
                    break
                if s.startswith("<event") or s=="</LesHouchesEvents>":
                    raise ValueError("Truncated event")
                if s and not s.startswith(("#","<")):
                    rows.append(s.split())
            else:
                raise ValueError("Truncated event at EOF")
            if not rows or len(rows[0])<6:
                raise ValueError("Missing event header")
            n=int(rows[0][0])
            if n<=0 or len(rows)<n+1:
                raise ValueError("Truncated particle rows")
            particles=[]
            for i,r in enumerate(rows[1:n+1],1):
                if len(r)<13:
                    raise ValueError("Malformed particle line")
                pdg,status,m1,m2=map(int,r[:4])
                if not (0<=m1<=n and 0<=m2<=n):
                    raise ValueError("Invalid mother index")
                px,py,pz,E,m=map(number,r[6:11])
                if E<0 or m<0:
                    raise ValueError("Negative energy/mass")
                particles.append(Particle(i,pdg,status,(m1,m2),np.array([E,px,py,pz]),m))
            count+=1
            yield Event(count,int(rows[0][1]),number(rows[0][2]),particles)
        if not complete:
            raise ValueError("Missing terminating LesHouchesEvents tag")

def banner_card(header,tag):
    found=re.findall(rf"<{tag}>(.*?)</{tag}>",header,re.I|re.S)
    if len(found)!=1:
        raise ValueError("Missing or duplicate LHE banner "+tag)
    return found[0].replace("<![CDATA[","").replace("]]>","")
