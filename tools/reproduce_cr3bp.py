"""Regenerate the documented catalog experiments and orthographic projections."""
import json
from pathlib import Path
import sys
from html import escape
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import cr3bp

def main():
    reports=[]
    for name in ("earth-moon","saturn-titan"):
        src=ROOT/"examples"/("jpl-"+name+".json")
        dest=ROOT/"benchmarks"/("cr3bp-"+name+".json")
        # Generate to a new sibling first, then replace the derived benchmark.
        temp=dest.with_suffix(".tmp")
        if temp.exists():raise FileExistsError(temp)
        if cr3bp.main([str(src),"--output",str(temp)]):raise RuntimeError("Catalog reproduction failed")
        temp.replace(dest)
        r=json.loads(dest.read_text())["result"];reports.append(r)
        print(r["system"],"closure",r["position_return_error"],"Jacobi drift",r["max_jacobi_drift"])
    # Equal axis scale in each orthographic plot; distinct scales across systems.
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="780" viewBox="0 0 1000 780" role="img" aria-labelledby="title"><title id="title">Periodic orbit catalog verification, two systems</title><rect width="1000" height="780" fill="#101820"/><g font-family="Arial,sans-serif" fill="#e6edf3">','<text x="28" y="34" font-size="22" font-weight="bold">Restricted three-body dynamics</text><text x="28" y="55" fill="#a6b9c7" font-size="13">Independent propagation of two documented JPL catalog initial states · rotating normalized frame</text>']
    for row,r in enumerate(reports):
        yy=82+row*335
        out.append(f'<text x="28" y="{yy+15}" font-size="17" font-weight="bold">{escape(r["system"])} / {escape(r["family"])}</text>')
        out.append(f'<text x="970" y="{yy+15}" font-size="12" fill="#a6b9c7" text-anchor="end">Closure {r["position_return_error"]:.2e} LU  |  Jacobi drift {r["max_jacobi_drift"]:.2e}</text>')
        states=[v["state"] for v in r["trajectory"]]
        for col,(j,k,axis) in enumerate(((0,1,"x / y"),(0,2,"x / z"))):
            x0=28+col*480;y0=yy+32;w=464;h=278
            # Include only primaries inside view; limits determined by trajectory.
            lo1,hi1=min(s[j] for s in states),max(s[j] for s in states)
            lo2,hi2=min(s[k] for s in states),max(s[k] for s in states)
            scale=min((w-75)/max(1e-9,hi1-lo1),(h-65)/max(1e-9,hi2-lo2))
            cx=(lo1+hi1)/2;cy=(lo2+hi2)/2
            def xy(a,b):return (x0+w/2+(a-cx)*scale,y0+h/2-(b-cy)*scale)
            out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="7" fill="#16232d" stroke="#3b4c58"/>')
            for i in range(1,5):
                xx=x0+w*i/5;zz=y0+h*i/5
                out.append(f'<path d="M{xx} {y0}V{y0+h}M{x0} {zz}H{x0+w}" stroke="#263744"/>')
            out.append(f'<text x="{x0+12}" y="{y0+21}" font-size="12" fill="#b3c5d0">{axis} projection · {100/scale:.3g} LU per 100 px</text>')
            pts=[xy(s[j],s[k]) for s in states]
            out.append('<polyline fill="none" stroke="#84d5c6" stroke-width="2" points="'+' '.join(f"{x:.3f},{y:.3f}" for x,y in pts)+'"/>')
            for label,px in (("Primary",-r["mass_ratio"]),("Secondary",1-r["mass_ratio"])):
                x,y=xy(px,0)
                if x0+18<x<x0+w-18 and y0+28<y<y0+h-18:
                    out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#e6b775"/><text x="{x+9}" y="{y-8}" font-size="11" fill="#e6b775">{label}</text>')
            x,y=pts[0];out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#f5f7fa" stroke="#16232d"/>')
    out.append('<text x="28" y="766" font-size="12" fill="#a6b9c7">White marker: initial state. Ideal point-mass model; no spacecraft measurements or operational validation.</text></g></svg>')
    (ROOT/"docs"/"cr3bp-catalog.svg").write_text("\n".join(out),encoding="utf-8")
if __name__=="__main__":main()
