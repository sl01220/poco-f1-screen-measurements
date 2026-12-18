
import numpy as np, json
from PIL import Image
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
f=json.load(open('fit.json')); cx=np.array(f['cx']); cy=np.array(f['cy'])
def feats(u,v):
    u=(u-1250)/300; v=(v-1100)/300
    return np.stack([np.ones_like(u),u,v,u*u,u*v,v*v,u**3,u*u*v,u*v*v,v**3],1)
def outline(n):
    W=np.asarray(Image.open(n+'.jpg').convert('L'),float)
    wl=np.percentile(W[900:1300,1150:1230],80); bl=np.percentile(W[1000:1250,1300:1330],20)
    cs=plt.contour(np.arange(1150,1420),np.arange(820,1420),W[820:1420,1150:1420],levels=[(wl+bl)/2]); plt.clf()
    seg=max(cs.allsegs[0],key=len)
    return np.stack([feats(seg[:,0],seg[:,1])@cx, feats(seg[:,0],seg[:,1])@cy],1)
def prof(P):
    out={}
    for y in [2,6,10,20,30,40,50,60,66,70,74,78,80]:
        L=[];R=[]
        for i in range(len(P)-1):
            (x0,y0),(x1,y1)=P[i],P[i+1]
            if (y0-y)*(y1-y)<0:
                x=x0+(y-y0)*(x1-x0)/(y1-y0); (L if x<539 else R).append(x)
        out[y]=(max(L) if L else np.nan, min(R) if R else np.nan)
    # depth at centre columns
    sel=abs(P[:,0]-539)<150; out['depth']=np.median(P[sel,1][P[sel,1]>40]) if sel.any() else np.nan
    return out
res={n:prof(outline(n)) for n in ['white2','vm2','v0','vp2','vp5','vp10']}
print('y    | white L/R        | -2 shift L/R  | 0 shift L/R   | +2 shift L/R')
for y in [2,6,10,20,30,40,50,60,66,70,74,78,80]:
    wl,wr=res['white2'][y]
    s=lambda n: '%+5.2f %+5.2f'%(wl-res[n][y][0], res[n][y][1]-wr)
    print('%3d  | %7.2f %7.2f  | %s | %s | %s | %s | %s'%(y,wl,wr,s('vm2'),s('v0'),s('vp2'),s('vp5'),s('vp10')))
print('depth white %.2f  -2 %+.2f  0 %+.2f  +2 %+.2f'%(res['white2']['depth'],*[res[n]['depth']-res['white2']['depth'] for n in ['vm2','v0','vp2']]), [res[n]['depth']-res['white2']['depth'] for n in ['vp5','vp10']])
