
import numpy as np, json, sys
from PIL import Image
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=sys.argv[1]
g=lambda n: np.asarray(Image.open(f'{D}/{n}.jpg').convert('L'),dtype=np.float64)
W=g('white'); C=g('cols20'); R=g('rows10'); M=g('mark')
eps=1e-3
def crossings(p, lvl=0.5):
    s=p-lvl; out=[]
    for i in range(len(s)-1):
        if s[i]==0: continue
        if s[i]*s[i+1]<0: out.append(i + s[i]/(s[i]-s[i+1]))
    return out
# --- anchor: marker square x 200..260, y 100..160 ; find its bbox in mark/white ratio
rm=M/(W+eps)
sub=rm[400:1800, 900:1450]
ys,xs=np.where(sub<0.5)
# biggest blob approx: take points far from notch (the marker is near v~1300-1400)
print('dark pts', len(ys))
vv=ys+400; uu=xs+900
# restrict to region where white is bright (screen) to drop the bezel
keep=W[vv,uu]>0.6*np.percentile(W[700:1600,1000:1250],90)
vv,uu=vv[keep],uu[keep]
print('marker v range', vv.min(), vv.max(), 'u range', uu.min(), uu.max())
mk={'v0':int(vv.min()),'v1':int(vv.max()),'u0':int(uu.min()),'u1':int(uu.max())}
# --- cols: extrema of the stripe profile; black centres x=10+40k (min), white centres x=30+40k (max)
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
def extrema(p,prom=0.5):
    p=gaussian_filter1d(p,1.2); out=[]
    for sign in (1,-1):
        pk,_=find_peaks(sign*p,prominence=prom)
        for i in pk:
            if 0<i<len(p)-1:
                a,b,c=p[i-1],p[i],p[i+1]; d=(a-c)/(2*(a-2*b+c)) if (a-2*b+c)!=0 else 0
                out.append((i+d, sign))
    return sorted(out)
rc=C/(W+eps)
vmc=(mk['v0']+mk['v1'])/2
X=[]
spac=[]
for u in range(int(mk['u0'])-30, int(mk['u1'])+6, 2):
    ex=extrema(rc[500:1750,u]); ex=[(e+500,s) for e,s in ex]
    if len(ex)<40: continue
    vs=np.array([e for e,s in ex]); sg=np.array([s for e,s in ex])
    if np.any(sg[1:]==sg[:-1]): continue  # must alternate
    dd=np.diff(vs)
    if dd.max()>1.35*np.median(dd) or dd.min()<0.65*np.median(dd): continue
    spac.append(np.median(np.diff(vs)))
    maxima=[i for i in range(len(vs)) if sg[i]==1]
    i0=min(maxima,key=lambda i:abs(vs[i]-vmc))  # x=230 white centre
    for j in range(len(vs)): X.append((u,vs[j],230+20*(i0-j)))
X=np.array(X); print('col samples', len(X), 'img px per 20 screen px %.2f'%np.median(spac))
# --- top edge (y=0) per image row, outside the notch: 50% crossing of W going outward (increasing u)
def edge_u(v):
    p=gaussian_filter1d(W[v,1150:1420],1.0); hi=np.percentile(p[:80],70); lo=p.min()
    lv=(hi+lo)/2
    for i in range(80,len(p)-1):
        if p[i]>=lv>p[i+1]: return 1150+i+(p[i]-lv)/(p[i]-p[i+1])
    return None
EDGE=[(edge_u(v),v) for v in list(range(720,880,4))+list(range(1340,1480,4))]
EDGE=[(u,v) for u,v in EDGE if u is not None]
print('edge pts',len(EDGE))
# --- rows: black centres y=5+20k (min), white centres y=15+20k (max); innermost minimum is y=185
rr=R/(W+eps)
Y=[]
for ue,v in EDGE:
    for e,s in extrema(rr[v,1100:1352],0.25):
        u=e+1100; yp=(ue-u)/0.835
        base=5 if s==-1 else 15; yr=base+20*round((yp-base)/20)
        if abs(yp-yr)<4 and 5<=yr<=185: Y.append((u,v,yr))
    Y.append((ue,v,0.0))
Y=np.array(Y); print('row samples', len(Y))
def feats(u,v):
    u=(u-1250)/300; v=(v-1100)/300
    return np.stack([np.ones_like(u),u,v,u*u,u*v,v*v,u**3,u*u*v,u*v*v,v**3],1)
def rfit(P):
    keep=np.ones(len(P),bool)
    for it in range(6):
        c,_,_,_=np.linalg.lstsq(feats(P[keep,0],P[keep,1]),P[keep,2],rcond=None)
        r=feats(P[:,0],P[:,1])@c-P[:,2]
        keep=abs(r)<max(1.0,3*np.median(abs(r[keep]))*1.48)
    print('kept %d/%d'%(keep.sum(),len(P)))
    return c,keep
cx,kx=rfit(X); cy,ky=rfit(Y)
X=X[kx]; Y=Y[ky]
# pass 2..3: label every extremum in the stripe area with the current model, round to the valid value, refit
for it in range(2):
    XX=[]; YY=[]
    for u in range(1150,1352,2):
        for e,s in extrema(rc[650:1620,u],0.3):
            v=e+650; xp=(feats(np.array([u]),np.array([v]))@cx)[0]
            base=10 if s==-1 else 30; xr=base+40*round((xp-base)/40)
            if abs(xp-xr)<8 and 0<=xr<=1080: XX.append((u,v,xr))
    for v in range(560,1600,3):
        for e,s in extrema(rr[v,1100:1352],0.25):
            u=e+1100; yp=(feats(np.array([u]),np.array([v]))@cy)[0]
            base=5 if s==-1 else 15; yr=base+20*round((yp-base)/20)
            if abs(yp-yr)<4 and 0<=yr<=190: YY.append((u,v,yr))
    if it==0: YY+= [(ue,v,0.0) for ue,v in EDGE]
    X=np.array(XX); Y=np.array(YY); print('pass',it,len(X),len(Y))
    cx,kx=rfit(X); cy,ky=rfit(Y); X=X[kx]; Y=Y[ky]
rx=feats(X[:,0],X[:,1])@cx-X[:,2]; ry=feats(Y[:,0],Y[:,1])@cy-Y[:,2]
ye=feats(np.array([e[0] for e in EDGE]),np.array([e[1] for e in EDGE]))@cy
print('visible top edge maps to y = %.2f +- %.2f'%(ye.mean(),ye.std()))
print('fit resid x rms %.3f max %.3f | y rms %.3f max %.3f'%(rx.std(),abs(rx).max(),ry.std(),abs(ry).max()))
# --- notch contour in the white image
roi=(slice(820,1420),slice(1150,1420))
Wr=W[roi]
wl=np.percentile(W[900:1300,1150:1230],80); bl=np.percentile(W[1000:1250,1300:1330],20)
lvl=(wl+bl)/2; print('white %.1f black %.1f level %.1f'%(wl,bl,lvl))
cs=plt.contour(np.arange(1150,1420),np.arange(820,1420),Wr,levels=[lvl])
paths=[p for p in cs.allsegs[0]]
paths.sort(key=len,reverse=True)
seg=paths[0]
xs_=feats(seg[:,0],seg[:,1])@cx; ys_=feats(seg[:,0],seg[:,1])@cy
pts=np.stack([xs_,ys_],1)
np.save(f'{D}/outline.npy',pts)
json.dump({'cx':cx.tolist(),'cy':cy.tolist(),'mk':mk},open(f'{D}/fit.json','w'))
print('outline pts',len(pts),'x %.1f..%.1f y %.1f..%.1f'%(pts[:,0].min(),pts[:,0].max(),pts[:,1].min(),pts[:,1].max()))
# summary: notch depth by x
for x in range(200,900,20):
    sel=abs(pts[:,0]-x)<1.0
    if sel.any(): print(x, ' y=%.2f'%pts[sel,1].max())
plt.figure(figsize=(12,4)); plt.plot(pts[:,0],-pts[:,1],'.',ms=1); plt.gca().set_aspect('equal'); plt.grid(True)
plt.xticks(range(200,900,20),rotation=90); plt.savefig(f'{D}/outline.png',dpi=110,bbox_inches='tight')
