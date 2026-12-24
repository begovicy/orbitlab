"""Reproduce scientific demonstration media from bundled synthetic model inputs."""
from pathlib import Path
import sys, tempfile, subprocess, math
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/"docs"
def font(n,bold=False):
    for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if bold else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))):
        if p.exists():return ImageFont.truetype(str(p),n)
    return ImageFont.load_default()
def canvas(title,subtitle,footer):
    im=Image.new("RGB",(1440,900),"#101c25");d=ImageDraw.Draw(im)
    def text(x,y,s,n=23,c="#dce9ed",bold=False):
        d.text((x,y),str(s),font=font(n,bold),fill=c)
    d.rectangle((0,0,1440,8),fill="#60d1b6")
    text(40,30,"BEGOVIC / NUMERICAL EXPERIMENT",19,"#80a9b2",True)
    text(40,70,title,43,bold=True)
    text(42,135,subtitle,22,"#a7bcc6")
    text(42,852,footer,18,"#a7bcc6")
    return im,d,text
def axes(d,text,rect,xlim,ylim,xlabel,ylabel):
    l,t,r,b=rect
    d.rounded_rectangle((l-72,t-56,r+25,b+66),12,fill="#192d38",outline="#3c5662")
    text(l-56,t-42,ylabel,20,"#aac5cb",True)
    def xy(x,y):
        return (l+(r-l)*(x-xlim[0])/(xlim[1]-xlim[0]), b-(b-t)*(y-ylim[0])/(ylim[1]-ylim[0]))
    for i in range(5):
        v=ylim[0]+(ylim[1]-ylim[0])*i/4
        _,y=xy(xlim[0],v);d.line((l,y,r,y),fill="#304854",width=1)
        text(l-65,y-11,f"{v:.3g}",17,"#aac5cb")
        v=xlim[0]+(xlim[1]-xlim[0])*i/4
        x,_=xy(v,ylim[0]);text(x-12,b+8,f"{v:.3g}",17,"#aac5cb")
    text((l+r)//2-65,b+36,xlabel,17,"#aac5cb")
    return xy
def line(d,xy,points,color,width=4):
    points=[xy(x,y) for x,y in points]
    if len(points)>1:d.line(points,fill=color,width=width)
def card(d,text,x,y,label,value,width=306):
    d.rounded_rectangle((x,y,x+width,y+92),10,fill="#1a303b",outline="#3c5662")
    text(x+16,y+12,label,18,"#aac5cb")
    text(x+16,y+43,value,27,"#eaf5f4",True)
def media(images,stem):
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);count=0
        for im in images:
            for _ in range(12):
                im.save(td/f"{count:04d}.png");count+=1
        images[-1].save(OUT/(stem+".png"))
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(td/"%04d.png")]
        subprocess.run(cmd+["-vf","scale=1200:-2","-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT/(stem+".mp4"))],check=True)
        subprocess.run(cmd+["-filter_complex","scale=1000:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer","-loop","0",str(OUT/(stem+".gif"))],check=True)
        print("Generated",count,"frames from computed model results.")


def main():
    import json
    import cr3bp
    from experiment import compare_tolerances
    cat=cr3bp.catalog(json.loads((ROOT/"examples/jpl-earth-moon.json").read_text()))
    row=cat["records"][0]
    payload={"system":"earth-moon","state":[row[k] for k in cr3bp.FIELDS[:6]],"duration":min(10,row["period"]),"rtol":1e-7,"samples":128}
    r=compare_tolerances(payload);fine=r["fine"]["result"]
    states=[s["state"] for s in fine["trajectory"]]
    values=[s["position_difference_lu"] for s in r["samples"]]
    hi=max(1e-15,max(values));images=[]
    x0,x1=min(s[0] for s in states),max(s[0] for s in states)
    y0,y1=min(s[1] for s in states),max(s[1] for s in states)
    cx,cy=(x0+x1)/2,(y0+y1)/2;span=max(x1-x0,y1-y0,1e-6)*.6
    for i in range(0,129,8):
        im,d,tx=canvas("Orbital tolerance comparison","Earth-Moon CR3BP / identical sampled times","Ideal normalized dynamics; numerical self-agreement, not a spacecraft trajectory accuracy guarantee.")
        xy=axes(d,tx,(115,270,545,700),(cx-span,cx+span),(cy-span,cy+span),"x (LU)","y (LU)")
        # Equal scale: use square plot area for geometric comparison.
        line(d,xy,[(s[0],s[1]) for s in states],"#37525e",2)
        line(d,xy,[(s[0],s[1]) for s in states[:i+1]],"#62d3b7")
        x,y=xy(states[i][0],states[i][1]);d.ellipse((x-6,y-6,x+6,y+6),fill="#f4b876")
        xy2=axes(d,tx,(790,270,1380,570),(0,payload["duration"]),(0,hi),"Time (TU)","Position difference (LU)")
        line(d,xy2,[(s["t"],s["position_difference_lu"]) for s in r["samples"][:i+1]],"#f4b876")
        card(d,tx,775,670,"Current position difference",f"{values[i]:.3e} LU",305)
        card(d,tx,1090,670,"Fine Jacobi drift",f"{fine['max_jacobi_drift']:.3e}",310)
        images.append(im)
    media(images,"diagnostics")
if __name__=="__main__":main()
