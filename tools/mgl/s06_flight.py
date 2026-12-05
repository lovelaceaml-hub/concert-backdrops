"""An awned kernel carries the warmth from the receiving hand up the valley."""
import math

import numpy as np

import kit


# Metres in the field's reference system. The first point is under the tied sheaf.
COURSE = (
    (50.6, (.22, .95, -2.39)), (51.8, (.36, 1.14, -2.44)),
    (52.8, (.57, 1.27, -2.70)), (54.3, (.91, 1.40, -4.02)),
    (55.9, (1.35, 1.24, -7.5)), (57.7, (.87, 1.29, -13.9)),
    (59.45, (-.82, 2.12, -19.8)), (61.35, (-3.00, 2.31, -25.5)),
    (63.2, (-3.78, 3.15, -31.9)), (65.1, (-2.75, 3.68, -37.5)),
    (66.7, (-.58, 4.42, -44.4)), (68.9, (3.7, 7.62, -52.3)),
    (71.2, (8.5, 11.3, -60.1)), (74.0, (11.9, 13.9, -67.1)),
)
TIMES, POINTS = zip(*COURSE)


def kernel_position(t):
    return kit._pchip(TIMES, POINTS, t)


def presence(t):
    return kit.smooth(50.6, 51.6, t) * (1. - kit.smooth(69.0, 74., t))


VERT = """#version 330
in vec3 pos, nrm; in vec2 uv; in float material;
uniform mat4 vp, pose; uniform float openHusk; uniform vec3 eye;
out vec3 normal, sight, local; out vec2 st; flat out int kind;
void main(){
 vec3 p=pos;
 if(material>1.5) p.x+=sign(p.x)*openHusk*.012*pow(clamp(p.y/.115,0.,1.),1.5);
 vec3 world=(pose*vec4(p,1.)).xyz;
 gl_Position=vp*vec4(world,1.); normal=mat3(pose)*nrm; sight=eye-world;
 local=p; st=uv; kind=int(material+.5);
}
"""
FRAG = """#version 330
in vec3 normal,sight,local; in vec2 st; flat in int kind;
uniform vec3 SUN, skyLow; uniform float openHusk, alpha; out vec4 color;
void main(){
 vec3 n=normalize(normal),v=normalize(sight);
 if(dot(n,v)<0.) n=-n;
 vec3 key=normalize(SUN+vec3(-.46,.73,.23)), h=normalize(key+v);
 float diffuse=max(0.,dot(n,key)), rim=pow(1.-abs(dot(n,v)),2.7);
 float grain=.5+.5*cos(st.y*87.96+.50*sin(st.x*9.)+.19*sin(st.x*23.));
 float crease=kind==0?exp(-pow((st.y-.50)/.068,2.))*sin(3.14159*st.x):0.;
 vec3 base=kind==0?vec3(.62,.27,.060):kind==1?vec3(.95,.62,.24):vec3(.94,.52,.23);
 if(kind==3) base=mix(vec3(.52,.16,.105),base,.41);
 float vein=kind>=2?pow(grain,5.)*smoothstep(.1,.42,st.y):grain*.12;
 float spec=pow(max(dot(n,h),0.),54.);
 vec3 c=base*(.19+.78*diffuse+vein*.19)*(1.-.56*crease)+vec3(1.,.85,.55)*(.56*rim+.46*spec);
 c+=vec3(.78,.50,.21)*(.07+.15*openHusk)+skyLow*.08;
 color=vec4(c*alpha,length(sight));
}
"""


class FlyingKernel:
    def __init__(self, stage):
        # An asymmetrical grain, a sharp crease, two papery glumes and projecting awns.
        a=np.linspace(0,math.tau,55)
        y=np.linspace(0,1,26)
        w=np.sin(np.pi*(.025+.94*y))**.76*(1.-.28*y)
        crease=1.-.37*np.exp(-(np.angle(np.exp(1j*(a-math.pi)))/.28)**2)
        x=.0205*w[:,None]*np.cos(a)*crease
        z=.015*w[:,None]*np.sin(a)*crease
        core=np.stack([x,np.broadcast_to(.074*y[:,None],x.shape),z+.003*np.sin(y[:,None]*np.pi)],-1)
        meshes=[kit.sheet(core,0)]
        for side,kind in ((-1,3),(1,2)):
            length=.107 if side<0 else .120
            h=np.linspace(0.,1.,32)[:,None]
            fan=np.linspace(-1.,1.,15)[None,:]
            half_width=.0225*np.sin(np.pi*(.025+.975*h))**.64
            sweep=.023*np.sin(np.pi*h)+.011*h**2
            xx=side*(sweep+.0095*(1.-fan**2)*np.sin(np.pi*h))
            yy=np.broadcast_to(h*length,xx.shape)
            zz=np.broadcast_to(.0035*np.sin(5.2*h)+half_width*fan,xx.shape)
            meshes.append(kit.sheet(np.stack([xx,yy,zz],-1),kind))
            awn=np.array([[side*.011,length,0.],[side*.018,length+.016,.003],
                          [side*.035,length+.053,.010],[side*.056,length+.090,.022]])
            meshes.append(kit.tube(awn,[.0018,.0012,.0006,.00011],7,1))
        V,T=kit.join(meshes)
        self.prog=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.vao=stage.ctx.vertex_array(self.prog,[(stage.ctx.buffer(V.tobytes()),'3f 3f 2f 1f','pos','nrm','uv','material')],
                                       index_buffer=stage.ctx.buffer(T.astype('i4').tobytes()))

    def draw(self,lens,t,sky):
        strength=presence(t)
        if strength<.006:
            return
        at=kernel_position(t)
        forward=kit.unit(kernel_position(t+.03)-kernel_position(t-.03))
        right=kit.unit(np.cross(forward,[0.,1.,0.]))
        up=kit.unit(np.cross(right,forward))
        phase=(t-50.6)*.77+.24*math.sin(t*.78)
        across=right*math.cos(phase)+up*math.sin(phase)
        turn=np.eye(4)
        # Present the seed in three-quarter profile, as a real awn tumbles in air.
        # Following its long axis head-on would conceal its groove and both tapered tips.
        shaft=kit.unit(.51*forward+.86*across)
        side=kit.unit(.86*forward-.51*across)
        turn[:3,:3]=np.stack([side,shaft,np.cross(side,shaft)],1)
        turn[:3,3]=at
        kit.put(self.prog,vp=lens.vp,pose=turn.T.astype('f4').tobytes(),eye=tuple(lens.pos),
                openHusk=kit.smooth(53.,59.,t),alpha=strength,SUN=sky["SUN"],skyLow=sky["skyLow"])
        self.vao.render()
