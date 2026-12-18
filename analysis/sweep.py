
import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter, gaussian_filter
L=lambda n: gaussian_filter(np.asarray(Image.open(n+'.jpg').convert('L'),float),0.8)
names=['km1','k0','k0_5','k1','k1_5','k2','k3']; ks=[-1,0,0.5,1,1.5,2,3]
I={n:L(n) for n in names}
ref=I['km1']; roi=(slice(820,1420),slice(1080,1300))
R=ref[roi]; bg=np.percentile(R,50)
mask=R>bg+0.5*(np.percentile(R,99.7)-bg)
vv,uu=np.where(mask); vv=vv+820; uu=uu+1080
# drop the camera-glare blob: keep pixels that are thin structures (few neighbours)
vc=np.median(vv); uc=np.median(uu)
utop=np.percentile(uu,99.5)
sx=540+(vc-vv)/0.84; sy=(utop-uu)/0.84
# classify by screen position
def part(x,y):
    s='L' if x<540 else 'R'
    if y>80: return 'bottom-flat' if abs(x-540)<200 else s+' bottom-corner'
    if y>30: return s+' corner'
    if y>12: return s+' side'
    return s+' shoulder'
parts={}
for i in range(len(vv)): parts.setdefault(part(sx[i],sy[i]),[]).append(i)
M={n:maximum_filter(I[n],size=7) for n in names}
print('part              n   ' + '  '.join('k=%-4s'%k for k in ks))
order=['L shoulder','L side','L corner','L bottom-corner','bottom-flat','R bottom-corner','R corner','R side','R shoulder']
for p in order:
    if p not in parts: continue
    idx=np.array(parts[p])
    vals=[np.median(M[n][vv[idx],uu[idx]])-bg for n in names]
    base=vals[0]
    print('%-16s %4d  '%(p,len(idx)) + '  '.join('%5.2f '%(v/base) for v in vals))
