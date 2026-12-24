"""Independent SciPy DOP853 verification and computed correction media.

Run after shooting.py; no changes to the core runtime requirements.
"""
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
import numpy as np
import scipy
from scipy.integrate import solve_ivp
from scipy.optimize import root
from render_diagnostics import canvas,axes,line,card,media

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"benchmarks/shooting-earth-moon.json"

def dynamics(mu):
    def f(t,s):
        r=s[:3];v=s[3:]
        d1=r+np.array([mu,0,0]);d2=r+np.array([mu-1,0,0])
        a=np.array([r[0]+2*v[1],r[1]-2*v[0],0.])
        a-= (1-mu)*d1/np.linalg.norm(d1)**3+mu*d2/np.linalg.norm(d2)**3
        return np.concatenate((v,a))
    return f

def propagate(mu,state,duration,times=None):
    r=solve_ivp(dynamics(mu),(0,duration),state,method="DOP853",
                rtol=2e-13,atol=2e-15,t_eval=times)
    if not r.success:raise RuntimeError(r.message)
    return r

def verify(data):
    mu=data["mu"];c=data["correction"];z=c["state"][2]
    # Independently solve the same boundary equations using finite-difference
    # Jacobians from SciPy's HYBR solver, starting from the perturbed seed.
    def residual(q):
        x,vy,t=q
        r=propagate(mu,[x,0,z,0,vy,0],t)
        return r.y[[1,3,5],-1]
    q0=[data["seed"][0],data["seed"][4],data["seed_period"]/2]
    reference=root(residual,q0,method="hybr",options={"xtol":1e-10})
    if not reference.success or np.linalg.norm(reference.fun)>1e-9:
        raise RuntimeError("Independent root solve failed")
    q=np.array([c["state"][0],c["state"][4],c["period"]/2])
    rows={}
    for label,state,period in [("before",data["seed"],data["seed_period"]),("after",c["state"],c["period"])]:
        native=data[label]
        times=np.array([p["t"] for p in native["trajectory"]])
        a=np.array([p["state"] for p in native["trajectory"]])
        r=propagate(mu,state,period,times)
        rows[label]={"position_closure_lu":float(np.linalg.norm(r.y[:3,-1]-state[:3])),
                     "state_closure_norm":float(np.linalg.norm(r.y[:,-1]-state)),
                     "max_position_difference_lu":float(np.max(np.linalg.norm(r.y[:3,:].T-a[:,:3],axis=1))),
                     "function_evaluations":r.nfev}
    if rows["after"]["state_closure_norm"]>1e-7 or np.linalg.norm(q-reference.x)>1e-7:
        raise RuntimeError("Independent verification threshold not met")
    return {"schema":1,"input_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,
            "method":"Independent DOP853 and finite-difference HYBR",
            "reference_variables":reference.x.tolist(),"variable_difference_norm":float(np.linalg.norm(q-reference.x)),
            "reference_residual_norm":float(np.linalg.norm(reference.fun)),"cases":rows}

def draw(data,report):
    before=[x["state"] for x in data["before"]["trajectory"]]
    after=[x["state"] for x in data["after"]["trajectory"]]
    log=data["correction"]["iterations"]
    x0=min(s[0] for s in before+after);x1=max(s[0] for s in before+after)
    y0=min(s[1] for s in before+after);y1=max(s[1] for s in before+after)
    cx,cy=(x0+x1)/2,(y0+y1)/2;span=.6*max(x1-x0,y1-y0)
    logs=[math.log10(max(r["norm"],1e-16)) for r in log]
    images=[]
    for i in range(len(log)):
        im,d,tx=canvas("Periodic orbit correction","Earth-Moon CR3BP / symmetry-constrained shooting","Numerical model only. Independent DOP853 / HYBR check; not operational flight guidance.")
        xy=axes(d,tx,(115,270,545,700),(cx-span,cx+span),(cy-span,cy+span),"x (LU)","Orbit projection")
        line(d,xy,[(s[0],s[1]) for s in before],"#f4b876",3)
        if i==len(log)-1:line(d,xy,[(s[0],s[1]) for s in after],"#62d3b7",3)
        xy2=axes(d,tx,(790,270,1380,570),(0,max(1,len(log)-1)),(min(logs)-.5,max(logs)+.5),"Iteration","log10 residual norm")
        line(d,xy2,list(enumerate(logs[:i+1])),"#62d3b7")
        for j,v in enumerate(logs[:i+1]):
            x,y=xy2(j,v);d.ellipse((x-5,y-5,x+5,y+5),fill="#62d3b7")
        card(d,tx,775,670,"Half-period residual",f"{log[i]['norm']:.3e}",305)
        card(d,tx,1090,670,"Independent closure",f"{report['cases']['after']['position_closure_lu']:.3e} LU" if i==len(log)-1 else "Pending",310)
        images.append(im)
    media(images,"shooting")

if __name__=="__main__":
    data=json.loads(SOURCE.read_text(encoding="utf-8"))
    report=verify(data)
    (ROOT/"benchmarks/shooting-verification.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2),flush=True)
    draw(data,report)
