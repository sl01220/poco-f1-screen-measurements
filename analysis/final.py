
import numpy as np, json
from scipy.optimize import least_squares
m=json.load(open('model2.json')); ys=np.array(m['y']); h=np.array(m['half']); D=86.6
# corrections from the +-1/+3 overlay check
h=h-0.8*np.exp(-((ys-69)/7.0)**2)
c=539.3
# fit: half(y) = Hs + shoulder fillet near top + bottom corner radius
def model(p,y):
    H,r1,r2=p
    out=np.full_like(y,H)
    # top shoulder: concave fillet radius r1 tangent to the side (x=H) and the top edge (y=0)
    t=y<r1; out[t]=H + r1 - np.sqrt(np.maximum(r1**2-(r1-y[t])**2,0))
    # bottom corner: convex radius r2, tangent to the side and the bottom y=D
    b=y>D-r2; out[b]=H - r2 + np.sqrt(np.maximum(r2**2-(y[b]-(D-r2))**2,0))
    return out
fit=least_squares(lambda p: model(p,ys)-h,[272,15,25],bounds=([250,1,2],[290,60,80]))
H,r1,r2=fit.x; res=model(fit.x,ys)-h
print('side half-width %.2f  shoulder radius %.2f  bottom radius %.2f  depth %.1f  centre %.1f'%(H,r1,r2,D,c))
print('fit residual rms %.2f max %.2f'%(res.std(),abs(res).max()))
print('notch width at the side %.1f px (x %.1f .. %.1f); at the top edge %.1f px'%(2*H,c-H,c+H,2*(H+r1)))
json.dump({'centre_x':round(c,2),'side_half_width':round(H,2),'shoulder_radius':round(r1,2),'bottom_corner_radius':round(r2,2),'depth':D,
           'measured_half_width_by_y':{'y':[round(v,1) for v in ys.tolist()],'half':[round(v,2) for v in h.tolist()]}},open('notch.json','w'),indent=1)
