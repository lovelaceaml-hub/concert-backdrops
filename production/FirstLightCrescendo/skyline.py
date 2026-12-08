import numpy as np
from city_of_stars import make_city
def metropolis():
    base=make_city();rng=np.random.default_rng(2112);extra=[]
    # Three ranks of illuminated galleries lift the far skyline over the pearl gates.
    for side in (-1,1):
        for j in range(8):
            x=side*(5.+j*4.6);z=-27.+3.*np.sin(j*.91)
            h=8.+13.*np.exp(-((j-2.)/3.7)**2)
            for tier in range(4):
                rx=2.8-tier*.44;rz=2.7-tier*.43;y=(h*.49)+tier*h*.145
                for k in range(3):
                    a=rng.uniform(0,2*np.pi,400)
                    extra.append(np.c_[x+rx*np.cos(a),np.full(len(a),y+.17*k),z+rz*np.sin(a),np.full(len(a),k%2),rng.random((len(a),3))])
                for col in range(15):
                    a=2*np.pi*col/15;t=rng.random(63)
                    phi=a+2*np.pi*t/15
                    extra.append(np.c_[x+rx*np.cos(phi),y+.22+h*.138*np.sin(t*np.pi),z+rz*np.sin(phi),np.ones(len(t)),rng.random((len(t),3))])
    out=np.concatenate([base,*extra]).astype('f4');out[:,:3]*=[1.9,2.0,1.63]
    return out
