"""Symmetric halo-orbit correction in normalized rotating CR3BP coordinates.

Fix z0 and solve for x0, vy0 and half-period such that y, vx and vz
vanish at the second symmetry-plane intersection. No claim of family
continuation or global convergence.
"""
import argparse
import json
import math
from pathlib import Path
import cr3bp

ROWS = (1, 3, 5)
COLS = (0, 4)

def linear_solve(a, b):
    """Small scaled partial-pivot Gaussian elimination."""
    n = len(b)
    m = [list(row) + [v] for row, v in zip(a, b)]
    scale = [max(abs(v) for v in row[:n]) for row in m]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(m[i][k])/max(scale[i], 1e-300))
        if abs(m[p][k]) <= 1e-13 * max(scale[p], 1e-300):
            raise ValueError("Singular shooting Jacobian")
        m[k], m[p] = m[p], m[k]
        scale[k], scale[p] = scale[p], scale[k]
        for i in range(k+1, n):
            q = m[i][k]/m[k][k]
            for j in range(k, n+1):
                m[i][j] -= q*m[k][j]
    x = [0.]*n
    for i in reversed(range(n)):
        x[i] = (m[i][-1]-sum(m[i][j]*x[j] for j in range(i+1,n)))/m[i][i]
    if not all(map(math.isfinite,x)):
        raise ValueError("Nonfinite correction")
    return x

def correct(mu, state, period, *, rtol=1e-11, atol=1e-13,
            target=1e-9, iterations=12):
    mu = cr3bp.mass_ratio(mu)
    if len(state)!=6:
        raise ValueError("Six state components required")
    initial = [cr3bp.finite(v) for v in state]
    period = cr3bp.finite(period)
    if not 0.1 <= period <= 20 or abs(initial[2])<1e-5 or abs(initial[4])<1e-5:
        raise ValueError("Expected a nondegenerate spatial symmetry seed")
    if max(abs(initial[i]) for i in ROWS)>1e-8:
        raise ValueError("Seed must lie in y=vx=vz=0 symmetry section")
    if type(iterations) is not int or not 1<=iterations<=30 or not 1e-12<=target<=1e-5:
        raise ValueError("Invalid correction budget")
    z = initial[2]
    q = [initial[0], initial[4], period/2]
    log = []

    def evaluate(q, stm):
        x,vy,t = q
        if not 0.05<=t<=10 or abs(vy)<1e-6:
            raise ValueError("Degenerate trial")
        r = cr3bp.propagate(mu,[x,0,z,0,vy,0],t,rtol=rtol,atol=atol,
                            samples=1,variational=stm,attempt_limit=15000)
        return r, [r["final_state"][i] for i in ROWS]

    for k in range(iterations+1):
        r, residual = evaluate(q, True)
        norm = math.hypot(*residual)
        log.append({"iteration":k,"variables":q[:],"residual":residual,"norm":norm})
        if norm <= target:
            if abs(r["final_state"][4])<1e-6:
                raise ValueError("Degenerate symmetry crossing")
            return {"converged":True,"state":[q[0],0,z,0,q[1],0],
                    "period":2*q[2],"iterations":log,"target":target}
        if k == iterations:
            break
        phi = r["state_transition_matrix"]
        velocity = cr3bp.rhs(mu,r["final_state"])
        jac = [[phi[i][j] for j in COLS]+[velocity[i]] for i in ROWS]
        delta = linear_solve(jac,[-v for v in residual])
        for i in range(12):
            alpha=2.**(-i)
            candidate=[v+alpha*d for v,d in zip(q,delta)]
            try:
                _, trial = evaluate(candidate,False)
            except ValueError:
                continue
            if math.hypot(*trial)<norm:
                q=candidate
                log[-1]["accepted_scale"]=alpha
                break
        else:
            raise ValueError("No decreasing shooting step; initial guess may be unsuitable")
    raise ValueError("Correction did not converge within iteration budget")

def experiment(path, index=0, perturbation=1e-4):
    data=cr3bp.catalog(json.loads(Path(path).read_text(encoding="utf-8")))
    record=data["records"][index]
    reference=[record[k] for k in cr3bp.FIELDS[:6]]
    seed=[reference[0]+perturbation,0,reference[2],0,reference[4]-perturbation,0]
    period=record["period"]+perturbation
    corrected=correct(data["mu"],seed,period)
    before=cr3bp.propagate(data["mu"],seed,period,samples=128)
    after=cr3bp.propagate(data["mu"],corrected["state"],corrected["period"],
                          rtol=1e-12,atol=1e-14,samples=128)
    return {"schema":1,"system":data["system"],"mu":data["mu"],"reference_state":reference,
            "reference_period":record["period"],"perturbation":perturbation,"seed":seed,
            "seed_period":period,"correction":corrected,"before":before,"after":after}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalog",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=experiment(a.catalog)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
