"""A city drawn in light. Every course, arch, terrace and leaf is a collection of stars."""
import numpy as np
from math import pi
R=np.random.default_rng(42122)
def river(z):return 1.65*np.sin(np.asarray(z)*.094)+.00094*(np.asarray(z)+6.)**2-.36

def make_city():
    cloud=[]
    def put(x,y,z,kind,spread=.035):
        x,y,z=np.broadcast_arrays(x,y,z)
        p=np.stack((x,y,z),-1).reshape(-1,3);n=len(p)
        p+=R.normal(0.,spread,(n,3))
        seeds=R.random((n,3));cloud.append(np.c_[p,np.full(n,kind),seeds])
    def line(a,b,density=8,kind=0,w=.036):
        a,b=np.array(a),np.array(b);t=R.random(max(3,int(np.linalg.norm(a-b)*density)))
        p=a+(b-a)*t[:,None];put(*p.T,kind,w)
    def ring(x,y,z,rx,rz,kind,density=14):
        t=R.random(int(pi*(rx+rz)*density))*2*pi;put(x+rx*np.cos(t),y+R.normal(0,.026,len(t)),z+rz*np.sin(t),kind)
    # Twelve gateways. Each polished opening is a single nacreous pearl, described by curved rows of stars.
    for wall in range(4):
        angle=wall*pi/2;c,s=np.cos(angle),np.sin(angle)
        def gatepts(x,y,z,k,w=.025):put(x*c+z*s,y,-x*s+z*c,k,w)
        for x0 in [-27,0,27]:
            rad=5.05 if x0==0 else 3.75
            for j in range(12):
                a=R.random(240)*pi;v=j/11;rr=rad+.80*v
                gatepts(x0+rr*np.cos(a),.35+(rad+.8*v)*.93*np.sin(a)+3.4,43.+.69*np.sin(pi*v),2,.024)
                for side in (-1,1):
                    t=R.random(88);gatepts(x0+side*(rr+.15*(1-t)**2),.35+3.4*t,43.+.69*np.sin(pi*v),2)
            for side in (-1,1):
                t=R.random(1800);a=R.uniform(0,2*pi,len(t))
                gatepts(x0+side*(rad+.38)+.44*np.cos(a),.36+3.42*t,43.+.4*np.sin(a),2,.035)
        # Open tracery between gates, twelve subdued gemstone threads through the jasper footings.
        for j in range(12):
            x=R.uniform(-44,44,880);gatepts(x,-1.62+j*.133,43.-j*.031,4+j/18,.052)
        for x1,x2 in [(-43,-32),(-22,-6),(6,22),(32,43)]:
            for y in (.42,1.05,2.25,3.48):
                x=R.uniform(x1,x2,int((x2-x1)*23));gatepts(x,y,43.,1,.055)
            for xx in np.arange(x1+.45,x2,.96):
                tt=R.random(20);gatepts(xx+.16*np.sin(tt*pi),.65+2.66*tt,43.,1,.04)
    # Open terraced neighbourhoods with arcades, shallow domes and clerestory windows.
    # Their lights cluster along the river in the same four spiral bands as the award scene.
    for side in (-1,1):
        for row in range(3):
            for step,z in enumerate(np.linspace(-38,34,10)):
                x=side*(9.2+row*10.25+1.6*np.sin(step*.86+row))+river(z)*.48
                z=z+1.8*np.sin(row+step*1.78)
                crest=np.exp(-((z+24)/21)**2)
                h=(1.7+row*1.12+crest*(5.+3.3*row))*R.uniform(.82,1.22)
                rx=R.uniform(2.2,3.6);rz=R.uniform(2.3,3.6);num=10 if row==0 else 14
                terrace=.23+row*.66
                for yy,k in [(terrace,1),(terrace+.34,0),(terrace+h*.58,0),(terrace+h,2),(terrace+h+.28,0)]:
                    ring(x,yy,z,rx,rz,k)
                for j in range(num):
                    a=j*2*pi/num;w=2*pi/num
                    xx=x+rx*np.cos(a);zz=z+rz*np.sin(a)
                    line((xx,terrace,zz),(xx,terrace+h,zz),9,0)
                    t=R.random(66);aa=a+w*t
                    put(x+rx*np.cos(aa),terrace+h*(.59+.37*np.sin(t*pi)),z+rz*np.sin(aa),0)
                rise=rx*(.46+.28*crest)
                for j in range(10):
                    aa=j*pi/5.;u=np.linspace(0,pi/2,64)
                    put(x+rx*np.cos(u)*np.cos(aa),terrace+h+.32+rise*np.sin(u),z+rz*np.cos(u)*np.sin(aa),1)
                if (step+row)%3==1:
                    ring(x,terrace+h+rise*.60,z,rx*.83,rz*.83,1)
                    line((x,terrace+h+rise,z),(x,terrace+h+rise+1.25,z),17,2)
    # Recessed crown of light rising in a broad amphitheatre behind the water's source.
    for tier in range(13):
        t=R.uniform(-1.42,1.42,1300);radius=27.-tier*1.62
        put(radius*np.sin(t),2.1+tier*.87+1.4*np.cos(t),-28.-7.4*np.cos(t)+tier*.12,0)
        t=R.uniform(-1.42,1.42,680)
        put(radius*np.sin(t),1.74+tier*.87+1.4*np.cos(t),-28.-7.4*np.cos(t)+tier*.12,2)
    for side in (-1,1):
        for j in range(15):
            x=side*(1.25+j*1.48);z=-30.0-4.3*np.cos(j*.23)
            h=3.3+16.7*np.exp(-(j/8.)**2)
            u=np.linspace(0,1,110)
            for n in (-1,1):
                put(x+n*.57*np.sin(u*pi)**.8,2.+h*u,z+.73*np.sin(u*pi),0)
    # The river flows from the central light, under open arches. Bands move through its particles in the shader.
    z=R.uniform(-36,54,36000);x=R.normal(0,1,len(z))
    width=1.35+.9*(z+36)/90.
    put(river(z)+width*np.tanh(x)*1.38,.18+R.normal(0,.071,len(z)),z,3,.014)
    for side in (-1,1):
        for j in (0,1,2,3):
            z=R.uniform(-34,45,1500);put(river(z)+side*((1.35+.9*(z+36)/90)*1.40+j*.29),.23+j*.043,z,0)
        for j,z in enumerate(np.linspace(-23.,36.,9)):
            x=river(z)+side*(4.08+.7*np.cos(j));h=2.5+.42*(j%3)
            line((x,.22,z),(x+.13,h,z),32,0,.047)
            for k in range(21):
                a=(k+j)*2.4;t=(k+.35)/21;rad=1.55*(1.-.52*t);yt=h*(.44+.61*t)
                length=np.array([rad*np.cos(a),.64+.4*(1-t),rad*np.sin(a)])
                u=R.random(67);branch=np.array([x,yt,z])+u[:,None]*length+[0,0,0]
                put(*branch.T,0)
                tip=np.array([x,yt,z])+length;leaves=R.normal(0,1,(42,3))*[.22,.12,.23]+tip
                put(*leaves.T,1,.021)
    for z in (-14.,8.,29.):
        x=river(z)
        for k in (-1,1):
            u=np.linspace(-1,1,280)
            put(x+3.75*u,1.0+.83*(1-u*u),z+k*.40,2)
            put(x+3.75*u,.37+.69*(1-u*u),z+k*.44,0)
    # Wisps detach from the awards and follow the current through the centre gate.
    z=R.uniform(-34,77,9000);u=R.random(len(z))
    put(river(z)+2.8*np.sin(.15*z+3.*u)+R.normal(0,.41,len(z)),.55+1.25*u+1.15*(1+np.sin(.105*z+.5*u)),z,6,.12)
    return np.concatenate(cloud).astype('f4')
