"""Dimensionless two-body dynamics for numerical-method experiments."""
import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

VERSION = "0.3.1"

@dataclass(frozen=True)
class State:
    x: float
    y: float
    vx: float
    vy: float

def acceleration(x,y):
    r=math.hypot(x,y)
    if r<1e-8 or not math.isfinite(r):
        raise ValueError("singular or nonfinite radius")
    return -x/r**3,-y/r**3

def derivative(s):
    ax,ay=acceleration(s.x,s.y)
    return State(s.vx,s.vy,ax,ay)

def add(s,k,h):
    return State(s.x+h*k.x,s.y+h*k.y,s.vx+h*k.vx,s.vy+h*k.vy)

def rk4(s,h):
    k1=derivative(s)
    k2=derivative(add(s,k1,h/2))
    k3=derivative(add(s,k2,h/2))
    k4=derivative(add(s,k3,h))
    return State(*(a+h*(b+2*c+2*d+e)/6 for a,b,c,d,e in zip(vars(s).values(),vars(k1).values(),vars(k2).values(),vars(k3).values(),vars(k4).values())))

def verlet(s,h):
    ax,ay=acceleration(s.x,s.y)
    x=s.x+s.vx*h+ax*h*h/2
    y=s.y+s.vy*h+ay*h*h/2
    bx,by=acceleration(x,y)
    return State(x,y,s.vx+(ax+bx)*h/2,s.vy+(ay+by)*h/2)

def invariants(s):
    return .5*(s.vx*s.vx+s.vy*s.vy)-1/math.hypot(s.x,s.y),s.x*s.vy-s.y*s.vx

def initial(e):
    if type(e) not in (int,float) or not math.isfinite(e) or not 0<=e<=.9:
        raise ValueError("eccentricity must be within [0,0.9]")
    return State(1-e,0,0,math.sqrt((1+e)/(1-e)))

def kepler_reference(e, t):
    """Analytical elliptic orbit via a bracketed solution of Kepler's equation.

    Units: gravitational parameter and semimajor axis are both 1.
    Time zero is periapsis. Valid only for the initial conditions in initial().
    """
    initial(e)
    if type(t) not in (int,float) or not math.isfinite(t):
        raise ValueError("time must be finite")
    M = math.remainder(t, 2*math.pi)
    lo, hi = -math.pi, math.pi
    E = M
    for _ in range(64):
        residual = E-e*math.sin(E)-M
        if abs(residual) <= 2e-15:
            break
        if residual > 0:
            hi = E
        else:
            lo = E
        trial = E-residual/(1-e*math.cos(E))
        E = trial if lo < trial < hi else (lo+hi)/2
    else:
        raise ValueError("Kepler solver failed to converge")
    c, sn = math.cos(E), math.sin(E)
    q = math.sqrt(1-e*e)
    r = 1-e*c
    return State(c-e,q*sn,-sn/r,q*c/r)

def state_error(actual, reference):
    return (math.hypot(actual.x-reference.x,actual.y-reference.y),
            math.hypot(actual.vx-reference.vx,actual.vy-reference.vy))

def simulate(e=0,steps=1000,periods=1,method="verlet"):
    if type(steps)!=int or not 8<=steps<=100000 or type(periods) not in (float,int) or not math.isfinite(periods) or not 0<periods<=100:
        raise ValueError("invalid step count or duration")
    methods={"verlet":verlet,"rk4":rk4}
    if method not in methods:
        raise ValueError("unknown method")
    s0=initial(e)
    s=s0
    h=2*math.pi*periods/steps
    E0,L0=invariants(s0)
    errE=errL=errP=errV=sumP2=0.
    for i in range(steps+1):
        E,L=invariants(s)
        errE=max(errE,abs((E-E0)/E0))
        errL=max(errL,abs((L-L0)/L0))
        if not all(math.isfinite(v) for v in (*vars(s).values(),E,L)):
            raise ValueError("nonfinite numerical trajectory; reduce the step size")
        ep,ev=state_error(s,kepler_reference(e,i*h))
        errP=max(errP,ep)
        errV=max(errV,ev)
        sumP2+=ep*ep
        yield {"t":i*h,**vars(s),"energy":E,"angular_momentum":L,
               "max_relative_energy_error":errE,"max_relative_momentum_error":errL,
               "position_error":ep,"velocity_error":ev,
               "max_position_error":errP,"max_velocity_error":errV,
               "rms_position_error":math.sqrt(sumP2/(i+1))}
        if i<steps:
            s=methods[method](s,h)

def benchmark(e=0,periods=1,steps=(128,256,512,1024)):
    result=[]
    steps=tuple(steps)
    if not steps or any(type(n)!=int for n in steps) or any(a>=b for a,b in zip(steps,steps[1:])):
        raise ValueError("benchmark steps must be strictly increasing integers")
    for method in ("verlet","rk4"):
        previous=None
        for n in steps:
            first=last=None
            for row in simulate(e,n,periods,method):
                if first is None:
                    first=row
                last=row
            closure=math.hypot(last["x"]-first["x"],last["y"]-first["y"]) if float(periods).is_integer() else None
            err=last["max_position_error"]
            order=None
            if previous and err>0 and previous[1]>0:
                order=math.log(previous[1]/err)/math.log(n/previous[0])
            result.append({"method":method,"steps":n,"periods":periods,"eccentricity":e,
                           "position_closure_error":closure,"max_relative_energy_error":last["max_relative_energy_error"],
                           "max_relative_momentum_error":last["max_relative_momentum_error"],
                           "max_position_error":err,"rms_position_error":last["rms_position_error"],
                           "max_velocity_error":last["max_velocity_error"],
                           "observed_position_order":order})
            previous=(n,err)
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version",action="version",version=VERSION)
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("simulate")
    b=sub.add_parser("benchmark")
    for parser in (s,b):
        parser.add_argument("--eccentricity",type=float,default=0.)
        parser.add_argument("--periods",type=float,default=1.)
    s.add_argument("--method",choices=["verlet","rk4"],default="verlet")
    s.add_argument("--steps",type=int,default=1000)
    s.add_argument("--csv",type=Path)
    args=p.parse_args(argv)
    try:
        if args.cmd=="benchmark":
            print(json.dumps(benchmark(args.eccentricity,args.periods),indent=2,allow_nan=False))
        else:
            rows=simulate(args.eccentricity,args.steps,args.periods,args.method)
            first=next(rows)
            last=first
            if args.csv:
                with args.csv.open("x",encoding="utf-8",newline="") as f:
                    w=csv.DictWriter(f,fieldnames=list(first))
                    w.writeheader()
                    w.writerow(first)
                    for last in rows:
                        w.writerow(last)
            else:
                for last in rows:
                    pass
            print(json.dumps(last,indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,OverflowError) as exc:
        print(f"orbitlab: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
