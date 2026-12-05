"""A chased drop, its ripples and the cordate leaves that answer across the garden."""
import math

import moderngl as gl
import numpy as np

import kit


VERT = """#version 330
in vec3 pos,nrm;
in vec2 st;
uniform mat4 vp;
uniform vec3 centre;
uniform float yaw,roll,size,reflecting,plane;
out vec3 normal,world;
out vec2 uv;
void main(){
    mat2 turn=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw));
    mat2 bank=mat2(cos(roll),sin(roll),-sin(roll),cos(roll));
    vec3 q=pos, n=nrm;
    q.xy=bank*q.xy; n.xy=bank*n.xy;
    q.xz=turn*q.xz; n.xz=turn*n.xz;
    world=centre+size*q; normal=n; uv=st;
    q=world;
    if(reflecting>.5)q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
}
"""

FRAG = """#version 330
in vec3 normal,world; in vec2 uv;
uniform vec3 eye,tint;
uniform float opacity,seed,reflecting,plane;
out vec4 outColour;
void main(){
    if(reflecting>.5 && world.y<plane+.005)discard;
    vec3 n=normalize(normal),v=normalize(eye-world);
    float rim=pow(1.-abs(dot(n,v)),2.);
    float s=uv.x, a=abs(2.*uv.y-1.);
    float edge=smoothstep(.82,.995,a), spine=exp(-30.*a);
    float v0=fract(4.5*s-.72*a);
    float branches=(1.-smoothstep(0.,max(.034,fwidth(v0)),min(v0,1.-v0)))*(1.-a);
    float shine=pow(abs(dot(n,normalize(v+vec3(-.31,.71,.49)))),22.);
    vec3 colour=mix(vec3(.038,.025,.086),tint,.13+.21*s+.11*rim);
    colour+=vec3(1.17,.64,.24)*(edge*.63+spine*.64+branches*.32+rim*.22+.62*shine);
    colour=mix(colour,vec3(2.7,1.48,.46)+.65*shine,seed);
    float alpha=opacity*(.88+.12*rim)*(reflecting>.5?.72:1.);
    outColour=vec4(colour*alpha,alpha);
}
"""

def leaf_shell():
    s, across = np.meshgrid(np.linspace(0,1,34), np.linspace(-1,1,19), indexing="ij")
    width = np.sin(np.pi*s)**.68 * (.59+.38*s)
    # The two crests bend away from a dipped central vein like the campaign sprig.
    lobes = .54*np.exp(-((s-.79)/.26)**2)*np.sin(np.pi*abs(across))
    x = across*width
    y = 1.56*s-.73+lobes-.45*s**3*(1.-abs(across))
    z = .23*(1.-across**2)*np.sin(np.pi*s)+.19*s**2+.04*x*s
    return kit.sheet(np.stack([x,y,z],axis=-1), uv=np.stack([s,.5+.5*across],axis=-1))


def offering_path():
    keys = [(47.48,(-3.13,-1.55,.71)),(47.94,(-3.11,-1.48,.56)),(48.75,(-3.35,-1.55,-.32)),
            (49.74,(-3.43,-1.98,-1.56)),(50.46,(-3.23,-2.40,-2.40)),
            (51.18,(-2.24,-2.88,-3.52)),(51.80,(-1.12,-3.05,-4.05)),
            (52.60,(-.45,-3.425,-4.25))]
    return kit.Track([dict(t=t,point=p) for t,p in keys])


class Flight:
    def __init__(self,stage,pools):
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.leaf=stage.mesh(self.program,leaf_shell())
        self.droplet=stage.mesh(self.program,kit.lathe([[(.005,-.54),(.22,-.27),(.27,-.04),(.21,.18),(.02,.52)]],around=18))
        self.path=offering_path()
        initial=np.column_stack([np.zeros(20),np.zeros(20),np.arange(20)])
        verts,faces=kit.tube(initial,np.linspace(.001,.014,20),7)
        self.wire_buffer=stage.ctx.buffer(reserve=verts.nbytes,dynamic=True)
        self.wire=stage.ctx.vertex_array(self.program,[(self.wire_buffer,"3f 3f 2f 4x","pos","nrm","st")],
                                         index_buffer=stage.ctx.buffer(faces.tobytes()))
        self.responses=[]
        for cue,basins,step in [(52.75,[3,4,5,9,11],1.05),(86.98,[4,5,9,12,19,23],1.44),
                                (174.40,[3,4,5,6,8,10,12,14,17,21,24,26,30,33],1.17)]:
            for i,idx in enumerate(basins):
                origin=pools[idx,:3].astype(float)
                self.responses.append((cue+step*i,origin,(-1)**i,i))

    def figures(self,t):
        figures=[]
        if 47.43<t<52.65:
            light=float(kit.smooth(47.43,47.85,t)*(1.-kit.smooth(52.47,52.65,t)))
            tip=self.path('point',t)
            figures.append((self.droplet,tip,.070,.14,.21,(1.,.72,.35),light,1.))
            if 47.58<t<52.60:
                # One genuine tapered filament, curved along the past trajectory.
                phase=np.linspace(0.,1.,20)
                trail=np.array([self.path('point',u) for u in np.linspace(max(47.48,t-.43),t,20)])
                trail[:,1]+=.024*np.sin(phase*math.pi)*np.sin(2.7*t+phase*3.)
                verts,_=kit.tube(trail,.001+.008*phase**.84,7)
                self.wire_buffer.write(verts.tobytes())
                figures.append((self.wire,(0.,0.,0.),1.,0.,0.,(1.,.64,.30),light*.72,1.))
        for cue,origin,side,index in self.responses:
            age=t-cue
            if not 0<age<5.20:continue
            u=float(kit.smooth(0.,5.20,age))
            root=origin+np.array([side*(.17+.44*u),.08+1.53*u,.07-.50*u])
            for j in (0,1):
                tip=root+np.array([side*j*(.10+.23*u),-.25*j*u,.09*j])
                size=(.13+.15*kit.smooth(0.,1.2,age))*(1.-.33*j)
                op=kit.smooth(0.,1.28,age)*(1.-kit.smooth(3.30,5.2,age))
                tint=(1.25,.55,.20) if index%2==0 else (1.09,.36,.54)
                figures.append((self.leaf,tip,size,-.39+.62*math.sin(age*.61+index),side*(.31+.49*j+.25*u),tint,op,0.))
        return figures

    def draw(self,ctx,fbo,view,figures,reflection=0.,plane=0.):
        if not figures:return
        ctx.enable(gl.BLEND)
        ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        fbo.depth_mask=False
        for mesh,pos,size,yaw,roll,tint,op,seed in figures:
            kit.put(self.program,**view,centre=tuple(pos),size=size,yaw=yaw,roll=roll,
                    tint=tint,opacity=op,seed=seed,reflecting=reflection,plane=plane)
            mesh.render()
        fbo.depth_mask=True
        ctx.disable(gl.BLEND)
