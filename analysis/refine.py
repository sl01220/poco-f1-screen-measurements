
import numpy as np, json
exec(open('cmp.py').read().split('res={n')[0])
base=outline('white2'); A=outline('vp10'); B=outline('vp5')
m=json.load(open('model.json')); c=m['c']; ys=np.array(m['y']); h=np.array(m['half'])
def lr(P,y):
    L=[];R=[]
    for i in range(len(P)-1):
        (x0,y0),(x1,y1)=P[i],P[i+1]
        if (y0-y)*(y1-y)<0:
            x=x0+(y-y0)*(x1-x0)/(y1-y0); (L if x<539 else R).append(x)
    return (max(L) if L else np.nan, min(R) if R else np.nan)
eL=[];eR=[]
for y in ys:
    b=lr(base,y); a=lr(A,y); bb=lr(B,y)
    sl=b[0]-a[0]; sr=a[1]-b[1]; sl5=b[0]-bb[0]; sr5=bb[1]-b[1]
    el=[10-sl] + ([5-sl5] if sl5>0.8 else []); er=[10-sr] + ([5-sr5] if sr5>0.8 else [])
    eL.append(np.nanmean(el)); eR.append(np.nanmean(er))
eL=np.array(eL); eR=np.array(eR)
from scipy.ndimage import median_filter, uniform_filter1d
eL=uniform_filter1d(median_filter(np.nan_to_num(eL,nan=np.nanmedian(eL)),9),7); eR=uniform_filter1d(median_filter(np.nan_to_num(eR,nan=np.nanmedian(eR)),9),7)
dc=np.median((eR-eL)/2); hn=h+(eL+eR)/2
dsel=abs(A[:,0]-539)<150; dA=np.median(A[dsel,1][A[dsel,1]>40]); dsel=abs(base[:,0]-539)<150; db=np.median(base[dsel,1][base[dsel,1]>40])
depth=m['depth']+(10-(dA-db))
print('centre shift %+.2f  new centre %.2f  depth %.2f'%(dc,c+dc,depth))
for y,a,b,hh in list(zip(ys,eL,eR,hn))[::10]: print('y %5.1f eL %.2f eR %.2f half %.2f'%(y,a,b,hh))
json.dump({'c':c+dc,'y':ys.tolist(),'half':hn.tolist(),'depth':depth},open('model2.json','w'))
