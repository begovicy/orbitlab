"""Spatial circular restricted three-body dynamics and variational propagation.

Units: primary separation = 1, angular speed = 1, total mass parameter = 1.
States are rotating barycentric [x,y,z,vx,vy,vz]. No external dependencies.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

VERSION = "0.5.0"
MIN_RADIUS = 1e-6
MAX_ATTEMPTS = 200_000
FIELDS = ("x", "y", "z", "vx", "vy", "vz", "jacobi", "period", "stability")

def finite(value):
    if isinstance(value, bool):
        raise ValueError("Boolean is not a numerical parameter")
    try:
        v = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("Invalid numerical parameter") from exc
    if not math.isfinite(v):
        raise ValueError("Nonfinite parameter")
    return v

def mass_ratio(mu):
    mu = finite(mu)
    if not 0 < mu <= 0.5:
        raise ValueError("mass ratio must be in (0, 0.5]")
    return mu

def gravity(mu, state):
    x,y,z = state[:3]
    vectors = ((1-mu,(x+mu,y,z)), (mu,(x-1+mu,y,z)))
    grad = [x,y,0.]
    hessian = [[1.,0.,0.],[0.,1.,0.],[0.,0.,0.]]
    potential = (x*x+y*y)/2
    for m,d in vectors:
        r = math.hypot(*d)
        if r < MIN_RADIUS or not math.isfinite(r):
            raise ValueError("Point-mass singularity guard triggered")
        potential += m/r
        inv3 = m/r**3
        for i in range(3):
            grad[i] -= inv3*d[i]
            for j in range(3):
                hessian[i][j] += inv3*(3*d[i]*d[j]/r**2-(i==j))
    return potential,grad,hessian

def jacobi(mu,state):
    return 2*gravity(mu,state)[0]-sum(v*v for v in state[3:6])

def rhs(mu,state):
    _,g,h = gravity(mu,state)
    x,y,z,vx,vy,vz = state[:6]
    result = [vx,vy,vz,g[0]+2*vy,g[1]-2*vx,g[2]]
    if len(state)==42:
        # dPhi/dt=A Phi, using analytic potential Hessian.
        a = [[0.]*6 for _ in range(6)]
        for i in range(3):
            a[i][i+3]=1.
            a[i+3][:3]=h[i]
        a[3][4]=2.;a[4][3]=-2.
        result.extend(sum(a[i][k]*state[6+6*k+j] for k in range(6))
                      for i in range(6) for j in range(6))
    return result

# Dormand-Prince embedded 5(4), with separate absolute and relative tolerances.
A = ((),(1/5,),(3/40,9/40),(44/45,-56/15,32/9),
     (19372/6561,-25360/2187,64448/6561,-212/729),
     (9017/3168,-355/33,46732/5247,49/176,-5103/18656),
     (35/384,0,500/1113,125/192,-2187/6784,11/84))
B5 = (35/384,0,500/1113,125/192,-2187/6784,11/84,0)
B4 = (5179/57600,0,7571/16695,393/640,-92097/339200,187/2100,1/40)

def step(mu,y,h,rtol,atol):
    ks=[]
    for coefficients in A:
        trial=[v+h*sum(w*k[i] for w,k in zip(coefficients,ks)) for i,v in enumerate(y)]
        ks.append(rhs(mu,trial))
    new=[v+h*sum(w*k[i] for w,k in zip(B5,ks)) for i,v in enumerate(y)]
    err=max(abs(h*sum((w-u)*k[i] for w,u,k in zip(B5,B4,ks)))/
            (atol+rtol*max(abs(v),abs(new[i]))) for i,v in enumerate(y))
    if not math.isfinite(err) or not all(map(math.isfinite,new)):
        raise ValueError("Nonfinite integration result")
    return new,err

def symplectic_defect(phi):
    # In rotating velocity coordinates p=v+Omega cross r.
    # T^T J T = [[2B,I],[-I,0]], B=skew(0,0,1).
    k=[[0.]*6 for _ in range(6)]
    k[0][1]=-2.;k[1][0]=2.
    for i in range(3):k[i][i+3]=1.;k[i+3][i]=-1.
    prod=[[sum(k[i][l]*phi[l][j] for l in range(6)) for j in range(6)] for i in range(6)]
    return max(abs(sum(phi[l][i]*prod[l][j] for l in range(6))-k[i][j])
               for i in range(6) for j in range(6))

def propagate(mu,state,duration,*,rtol=1e-10,atol=1e-12,samples=256,variational=False,attempt_limit=MAX_ATTEMPTS,deadline=None):
    mu=mass_ratio(mu)
    if len(state)!=6:raise ValueError("Expected six state components")
    y=[finite(v) for v in state]
    if max(map(abs,y))>100:raise ValueError("Initial state outside supported range")
    duration,rtol,atol=map(finite,(duration,rtol,atol))
    if not 0<duration<=100 or not 1e-13<=rtol<=1e-3 or not 1e-15<=atol<=1e-4:
        raise ValueError("Duration or tolerances outside supported range")
    if type(samples) is not int or not 1<=samples<=8192:
        raise ValueError("samples must be 1..8192")
    if type(attempt_limit) is not int or not 1<=attempt_limit<=MAX_ATTEMPTS:
        raise ValueError("Invalid integration budget")
    initial=y[:]
    if variational:y.extend(float(i==j) for i in range(6) for j in range(6))
    c0=jacobi(mu,y)
    history=[{"t":0.,"state":initial,"jacobi":c0}]
    drift=0.;t=0.;h=min(0.02,duration/samples)
    accepted=rejected=0
    for i in range(1,samples+1):
        target=duration*i/samples
        while t<target:
            if deadline is not None and time.monotonic()>=deadline:
                raise ValueError("Integration time budget exhausted")
            if accepted+rejected>=attempt_limit:
                raise ValueError("Integration attempt budget exhausted")
            dt=min(h,target-t)
            if dt<=0 or t+dt==t:
                raise ValueError("Integration step underflow")
            candidate,error=step(mu,y,dt,rtol,atol)
            factor=5. if error==0 else min(5.,max(.1,.9*error**(-.2)))
            if error<=1:
                y=candidate
                t=target if dt==target-t else t+dt
                accepted+=1
                drift=max(drift,abs(jacobi(mu,y)-c0))
                h=min(.1,dt*factor)
            else:
                rejected+=1;h=dt*min(1.,factor)
                if h<1e-14:raise ValueError("Requested tolerance not attainable")
        history.append({"t":target,"state":y[:6],"jacobi":jacobi(mu,y)})
    result={"initial_state":initial,"final_state":y[:6],"duration":duration,
            "rtol":rtol,"atol":atol,"accepted_steps":accepted,"rejected_steps":rejected,
            "initial_jacobi":c0,"max_jacobi_drift":drift,
            "position_return_error":math.dist(initial[:3],y[:3]),
            "velocity_return_error":math.dist(initial[3:],y[3:6]),
            "trajectory":history}
    if variational:
        phi=[y[6+6*i:12+6*i] for i in range(6)]
        result["state_transition_matrix"]=phi
        result["symplectic_defect"]=symplectic_defect(phi)
    return result

def catalog(payload):
    if not isinstance(payload,dict) or payload.get("signature",{}).get("version")!="1.0":
        raise ValueError("Expected JPL API version 1.0")
    system=payload["system"];mu=mass_ratio(system["mass_ratio"])
    lu,tu=map(finite,(system["lunit"],system["tunit"]))
    if lu<=0 or tu<=0:raise ValueError("Invalid normalization units")
    fields=payload["fields"];rows=payload["data"]
    if not isinstance(fields,list) or len(fields)!=len(set(fields)) or not set(FIELDS)<=set(fields):
        raise ValueError("Missing or duplicate catalog fields")
    if not isinstance(rows,list) or not 1<=len(rows)<=20000 or int(payload["count"])!=len(rows):
        raise ValueError("Unexpected catalog row count")
    selected=[]
    for row in rows:
        if not isinstance(row,list) or len(row)!=len(fields):raise ValueError("Invalid row width")
        d={f:finite(row[fields.index(f)]) for f in FIELDS}
        if not 0<d["period"]<=100 or d["stability"]<=0:raise ValueError("Invalid orbit period or stability")
        selected.append(d)
    return {"system":system["name"],"mu":mu,"length_unit_km":lu,"time_unit_s":tu,
            "family":payload.get("family"),"records":selected}

def check_record(data,index,rtol=1e-10,atol=1e-12,samples=256):
    if type(index) is not int or not 0<=index<len(data["records"]):
        raise ValueError("Invalid record index")
    row=data["records"][index]
    result=propagate(data["mu"],[row[f] for f in FIELDS[:6]],row["period"],
                     rtol=rtol,atol=atol,samples=samples,variational=True)
    result.update({"record_index":index,"system":data["system"],"family":data["family"],
                   "mass_ratio":data["mu"],"catalog_jacobi":row["jacobi"],
                   "catalog_stability_index":row["stability"],
                   "initial_jacobi_error":abs(result["initial_jacobi"]-row["jacobi"]),
                   "position_return_error_km":result["position_return_error"]*data["length_unit_km"],
                   "velocity_return_error_m_s":result["velocity_return_error"]*data["length_unit_km"]/data["time_unit_s"]*1000,
                   "period_days":row["period"]*data["time_unit_s"]/86400})
    return result

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate JSON key")
        d[k]=v
    return d

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalog",type=Path,help="Saved JPL periodic-orbit API JSON")
    p.add_argument("--index",type=int,default=0)
    p.add_argument("--samples",type=int,default=256)
    p.add_argument("--rtol",type=float,default=1e-10)
    p.add_argument("--atol",type=float,default=1e-12)
    p.add_argument("--output",type=Path)
    a=p.parse_args(argv)
    try:
        with a.catalog.open("rb") as f:raw=f.read(16*1024*1024+1)
        if len(raw)>16*1024*1024:raise ValueError("Catalog exceeds 16 MiB")
        data=catalog(json.loads(raw,object_pairs_hook=unique))
        result={"schema":1,"version":VERSION,"input_sha256":hashlib.sha256(raw).hexdigest(),
                "result":check_record(data,a.index,a.rtol,a.atol,a.samples)}
        encoded=json.dumps(result,indent=2,allow_nan=False)+"\n"
        if a.output:
            with a.output.open("x",encoding="utf-8",newline="\n") as f:f.write(encoded)
        else:print(encoded,end="")
        return 0
    except (ValueError,TypeError,KeyError,AttributeError,OSError,OverflowError) as exc:
        print(f"cr3bp: {exc}",file=sys.stderr);return 2

if __name__=="__main__":sys.exit(main())
