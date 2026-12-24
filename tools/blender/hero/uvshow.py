import numpy as np
from PIL import Image, ImageDraw
G="../../../hero/work/game/"; I=np.load(G+"unwrap_in.npz"); U=np.load(G+"unwrap.npz")
S=I["S"]; st=np.append(0,np.cumsum(S)); F=I["F"]; V=I["V"]; see=U["see0"]; UV=U["UV0"]; comp=I["comp"]; W=[]
cr=lambda a,b: abs(a[0]*b[1]-a[1]*b[0])
for c in np.unique(comp[see]):
    fs=np.nonzero(see&(comp==c))[0]; q=np.concatenate([UV[st[k]:st[k+1]] for k in fs]); lo,hi=q.min(0),q.max(0); R=900; s=R/(hi-lo).max(); im=Image.new("RGB",(R+20,R+20),(20,20,24)); d=ImageDraw.Draw(im); al=[]
    for k in fs:
        p=UV[st[k]:st[k+1]]; x=V[F[st[k]:st[k+1]]]; a2=cr(p[2]-p[0],p[-1]-p[1])/2; a3=np.linalg.norm(np.cross(x[2]-x[0],x[-1]-x[1]))/2; al.append(np.sqrt(a2/max(a3,1e-12)))
    al=np.array(al); m=np.median(al)
    for k,r in zip(fs,al):
        p=(UV[st[k]:st[k+1]]-lo)*s+10; p[:,1]=R+20-p[:,1]; t=np.clip(np.log2(max(r,1e-9)/m),-1,1); col=(int(150+100*max(t,0)),int(160-60*abs(t)),int(150+100*max(-t,0))); d.polygon([tuple(z) for z in p],fill=col,outline=(40,40,40))
    print(c,len(fs),"scale median",m,"spread p5 p95",np.quantile(al/m,[.05,.95]).round(2)); W.append(im)
o=Image.new("RGB",(sum(i.width for i in W),W[0].height)); x=0
for i in W: o.paste(i,(x,0)); x+=i.width
o.save("../../../hero/work/t/uvnew.png"); print(o.size)
