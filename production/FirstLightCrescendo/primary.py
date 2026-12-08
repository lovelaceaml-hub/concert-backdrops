"""Use the same First Light particle coordinates and selected spiral arm as the award flight."""
import json
from pathlib import Path
import numpy as np
from architecture import yaw

def primary(entrance=None):
    if entrance is None:entrance=json.loads(Path('/private/tmp/s10-inside/entrance.json').read_text())
    rng=np.random.default_rng(15073)
    for count in (77000,9000,51000,7700,1750,57000,34000):rng.random((count,8),dtype='f4')
    seeds=rng.random((135000,8),dtype='f4');a,b=seeds[:,:4],seeds[:,4:]
    r=.28+19*a[:,0]**.72
    phi=np.floor(a[:,1]*4)*np.pi*.5+2.05*np.log(r+.45)+entrance['time']*.031+(a[:,2]-.5)*(.28+.62*a[:,0])
    y=(b[:,2]-.5)*(.45+.058*r)
    core=b[:,3]>.87;r[core]=a[core,0]**1.7*4;phi[core]=a[core,1]*2*np.pi;y[core]=(b[core,1]-.5)*(2.5-.4*r[core])
    data=np.c_[r*np.cos(phi),y,r*np.sin(phi),a[:,2],a[:,3],b[:,2],a[:,3]].astype('f4')
    # Origin is on the previously chosen arm. Tilt that disk across one horizon in local stage coordinates.
    tilt=.16;incline=np.array([[1.,0.,0.],[0.,np.cos(tilt),-np.sin(tilt)],[0.,np.sin(tilt),np.cos(tilt)]])
    roll=.22;bank=np.array([[np.cos(roll),-np.sin(roll),0],[np.sin(roll),np.cos(roll),0],[0,0,1.]])
    view=bank@incline
    m=np.eye(4);m[:3,:3]=view@yaw(entrance['angle']-np.pi/2)*29.
    m[:3,3]=view@np.array([0.,4.,-29.*entrance['radius']])
    return data,m
