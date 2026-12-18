
import numpy as np, json
from PIL import Image
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.optimize import least_squares
f=json.load(open('fit.json')); cx=np.array(f['cx']); cy=np.array(f['cy'])
def feats(u,v):
    u=(u-1250)/300; v=(v-1100)/300
    return np.stack([np.ones_like(u),u,v,u*u,u*v,v*v,u**3,u*u*v,u*v*v,v**3],1)
W=np.asarray(Image.open('white2.jpg').convert('L'),float)
res={}
for name,vr in [('top_right',(560,820)),('top_left',(1420,1660))]:
    sub=W[vr[0]:vr[1],1150:1420]
    wl=np.percentile(W[900:1300,1150:1230],80); bl=np.percentile(sub,3)
    cs=plt.contour(np.arange(1150,1420),np.arange(*vr),sub,levels=[(wl+bl)/2]); plt.clf()
    seg=max(cs.allsegs[0],key=len)
    P=np.stack([feats(seg[:,0],seg[:,1])@cx, feats(seg[:,0],seg[:,1])@cy],1)
    # keep the arc part: y between 3 and 100
    P=P[(P[:,1]>2)&(P[:,1]<100)]
    sgn=1 if name=='top_left' else -1
    x0=0 if name=='top_left' else 1080
    # fit circle tangent-free: centre (x0+sgn*r+a, r+b)
    def r_(p): xc,yc,r=p; return np.hypot(P[:,0]-xc,P[:,1]-yc)-r
    p0=[x0+sgn*100,100,100]
    fit=least_squares(r_,p0); xc,yc,r=fit.x
    res[name]=dict(xc=round(xc,2),yc=round(yc,2),r=round(r,2),rms=round(float(np.std(r_(fit.x))),2),n=int(len(P)),xrange=[round(P[:,0].min(),1),round(P[:,0].max(),1)])
    np.save(f'corner_{name}.npy',P)
print(json.dumps(res,indent=1))
