"""Bounded local spatial experiments based on a selected catalog system."""
import hashlib
import json
from pathlib import Path
import time
import cr3bp

ROOT=Path(__file__).resolve().parent
SYSTEMS=("earth-moon","saturn-titan")
KEYS={"system","state","duration","rtol","samples"}
def run_experiment(payload):
    if not isinstance(payload,dict) or set(payload)!=KEYS:
        raise ValueError("Expected system, state, duration, rtol and samples.")
    key=payload["system"]
    if key not in SYSTEMS:raise ValueError("Unknown catalog system.")
    state=payload["state"]
    if not isinstance(state,list) or len(state)!=6 or any(type(v) not in (float,int) for v in state):
        raise ValueError("Expected six numerical state components.")
    duration,rtol=payload["duration"],payload["rtol"]
    if type(duration) not in (float,int) or type(rtol) not in (float,int):
        raise ValueError("Duration and tolerance must be numbers.")
    duration,rtol=map(cr3bp.finite,(duration,rtol))
    samples=payload["samples"]
    if not .001<=duration<=10 or not 1e-11<=rtol<=1e-5 or type(samples) is not int or not 64<=samples<=1024:
        raise ValueError("Use 0.001–10 TU, tolerance 1e-11–1e-5 and 64–1024 intervals.")
    state=list(map(cr3bp.finite,state))
    if max(map(abs,state))>10:raise ValueError("State components must be within ±10.")
    raw=(ROOT/"examples"/("jpl-"+key+".json")).read_bytes()
    cat=cr3bp.catalog(json.loads(raw,object_pairs_hook=cr3bp.unique))
    atol=rtol*.01
    result=cr3bp.propagate(cat["mu"],state,duration,rtol=rtol,atol=atol,samples=samples,
        variational=True,attempt_limit=12000,deadline=time.monotonic()+12)
    result.update(system=cat["system"],family="custom experiment",mass_ratio=cat["mu"],
        duration_days=duration*cat["time_unit_s"]/86400,
        position_return_error_km=result["position_return_error"]*cat["length_unit_km"],
        velocity_return_error_m_s=result["velocity_return_error"]*cat["length_unit_km"]/cat["time_unit_s"]*1000)
    params={"system":key,"state":state,"duration":duration,"rtol":rtol,"atol":atol,"samples":samples}
    canonical=json.dumps(params,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return {"schema":1,"version":cr3bp.VERSION,"mode":"custom","parameters":params,
            "parameters_sha256":hashlib.sha256(canonical).hexdigest(),
            "catalog_source_sha256":hashlib.sha256(raw).hexdigest(),"result":result}


def compare_tolerances(payload):
    """Compare two independently propagated trajectories at shared sample times."""
    import math
    if not isinstance(payload,dict) or type(payload.get("rtol")) not in (int,float) or not 1e-10<=payload["rtol"]<=1e-5:
        raise ValueError("comparison requires tolerance in [1e-10, 1e-5]")
    coarse=run_experiment(payload)
    fine=run_experiment({**payload,"rtol":max(1e-11,payload["rtol"]/10)})
    rows=[]
    for a,b in zip(coarse["result"]["trajectory"],fine["result"]["trajectory"]):
        if a["t"]!=b["t"]:raise ValueError("sample time mismatch")
        rows.append({"t":a["t"],"position_difference_lu":math.dist(a["state"][:3],b["state"][:3]),
                     "velocity_difference":math.dist(a["state"][3:],b["state"][3:])})
    return {"coarse":coarse,"fine":fine,"samples":rows,
            "max_position_difference_lu":max(r["position_difference_lu"] for r in rows),
            "max_velocity_difference":max(r["velocity_difference"] for r in rows),
            "interpretation":"self-comparison, not an absolute error bound"}
