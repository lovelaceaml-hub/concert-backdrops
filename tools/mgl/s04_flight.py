"""Carved nacre petals above the shallows and the light that passes from palm to palm."""
import math

import moderngl as gl
import numpy as np

import kit
from s04_shore import pose, point


def held_light(t):
    """Travel between the two moving hands, lifted over their wrists like a breath."""
    giver = point(pose(t,False)[5].T, [0.,.094,.018])
    listener = point(pose(t,True)[8].T, [0.,.086,.016])
    u = kit.smooth(46.55,50.60,t)
    middle = (1.-u)*giver + u*listener
    middle += [0., .095 + .142*math.sin(math.pi*u), .063]
    return middle


def pearl(t):
    return kit.smooth(44.3,46.48,t) * (1.-kit.smooth(53.35,56.9,t))


VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float mirror,t,pulse; uniform vec3 palm;
out vec3 w,n; out vec2 uv; flat out int kind;
void main(){
    kind=int(mat+.5); w=pos; n=nrm; uv=st;
    if(kind>=5) {
        float a=.14*sin(1.38*t);
        mat3 rotate=mat3(cos(a),0.,sin(a),0.,1.,0.,-sin(a),0.,cos(a));
        w=palm+rotate*pos*(.50+.50*pulse);
        n=rotate*nrm;
    }
    gl_Position=vp*vec4(w.x,w.y*mirror,w.z,1.);
}
"""
FRAG = """#version 330
in vec3 w,n; in vec2 uv; flat in int kind; out vec4 outLight;
uniform vec3 realEye,MOON,SUN; uniform float t,dawn,pulse;
float band(float x,float width){
   float aa=fwidth(x);
   return (1.-smoothstep(width,width+aa,abs(fract(x+.5)-.5)))*(1.-smoothstep(.18,.52,aa));
}
void main(){
    vec3 V=normalize(realEye-w),N=normalize(n);
    if(dot(N,V)<0.) N=-N;
    float rim=pow(1.-max(dot(V,N),0.),2.7);
    vec3 key=normalize(mix(MOON,SUN,dawn));
    float wrap=max(0.,(dot(N,key)+.38)/1.38);
    float gloss=pow(max(dot(N,normalize(key+V)),0.),36.);
    vec3 colour;
    if(kind>=5) {
        if(pulse<.004)discard;
        float ridge=band(uv.y*11.+.12*sin(uv.x*12.),.035);
        vec3 rose=mix(vec3(.60,.19,.39),vec3(.66,.40,.94),smoothstep(46.,50.35,t));
        colour=rose*(.62+1.05*wrap+1.27*rim)+vec3(1.20,.89,.54)*(.26*ridge+2.35*gloss);
        float plane=sin(18.*uv.y+6.*uv.x)*sin(10.*uv.x-4.*uv.y);
        colour*=.81+.19*plane;
        if(kind==6)colour=vec3(1.34,.95,.60);
        if(kind==7)colour=vec3(1.45,1.06,1.54);
        colour*=pulse;
    } else {
        // Accretion bands and nacre. Light enters the thin edge and pools in
        // pockets cut by the branching ribs of the carved petal.
        float centre=1.-abs(2.*uv.y-1.);
        float fork=sin(uv.x*12.+2.*sin(uv.y*4.));
        float rib=band(uv.y*9.+.82*sin(3.7*uv.x+uv.y*2.1)+.40*fork,.019);
        float lines=band(uv.x*39.+.69*sin(9.3*uv.y+uv.x*19.),.020);
        float waterline=.5+.5*sin(30.*w.y+1.7*cos(4.1*w.x)+t*.31);
        vec3 shell=mix(vec3(.039,.031,.060),vec3(.101,.127,.177),.5+.5*sin(uv.x*9.+2.*uv.y));
        colour=shell*(.66+1.42*wrap)+vec3(.067,.048,.075)*rib+.008*lines;
        colour+=vec3(.55,.38,.41)*rim+.65*vec3(1.,.83,.65)*gloss;
        colour+=vec3(.034,.057,.080)*waterline*(1.-smoothstep(.03,.43,w.y));
        if(kind==1)colour=vec3(.24,.145,.094)*(.27+1.35*wrap)+vec3(.95,.68,.49)*(.18*rim+.65*gloss);
    }
    outLight=vec4(colour,length(w-realEye));
}
"""


def petal_geometry():
    pieces=[]
    def petal(base, radius_x, radius_y, depth, yaw, cut, width):
        # A pair of fluted shell leaves grow from the rock and form an actual
        # aperture. Their curved lips and inner walls have their own normals.
        cs,sn=np.cos(yaw),np.sin(yaw)
        def world(x,y,z):
            return np.stack([base[0]+cs*x+sn*z,base[1]+y,base[2]-sn*x+cs*z],axis=-1)
        for sign in (-1.,1.):
            path=np.linspace(-np.pi*.50,np.pi*(.43 if sign<0 else cut),101)
            height=(np.sin(path)+1.)*.5
            cross=width*(.045+.955*(np.sin(np.pi*np.linspace(0,1,len(path)))**1.03))
            def surface(k,front):
                # The upper edge is scalloped like a carved petal. The lip
                # curls in three dimensions at the tip, away from the camera.
                lobes=(.045*np.cos(10.*path+sign)+.024*np.cos(18.*path+.6))*height
                rad=1.+k*cross+lobes*(.4+.6*k)
                x=sign*radius_x*np.cos(path)*rad+.14*height
                y=radius_y*(1.+np.sin(path)*rad)
                relief=.047*np.cos((k+.4)*9.+height*5.)+.038*np.sin(15.*path)
                z=depth*(.24*np.sin(path*2.6)+.40*k+front*.30*(1.-k*k)+relief+.32*height**3)
                return world(x,y,z)
            widths=np.linspace(-1.,1.,17)
            for front in (1.,-.68):
                verts=np.stack([surface(k,front) for k in widths],axis=1)
                pieces.append(kit.sheet(verts,mat=0))
            for k in (-1.,1.):
                pieces.append(kit.tube(surface(k,1.),.010*radius_y,7,mat=1))
            for k in (-.55,.22):
                pieces.append(kit.tube(surface(k,1.),.004*radius_y,6,mat=1))
    petal((-14.92,-.075,-54.88),1.01,1.00,.72,.20,.19,.25)
    # Lower weathered blades and a second strongly foreshortened near lip
    # provide parallax the moment the camera breaks away from the surface.
    petal((-12.35,-.12,-48.0),.48,.38,.51,-.80,.13,.32)
    petal((-17.05,-.14,-56.2),.42,.33,.36,-1.07,.05,.38)
    return join(pieces)


def join(pieces):
    vertices,indices=[],[]
    total=0
    for verts,faces in pieces:
        vertices.append(verts);indices.append(faces+total);total+=len(verts)
    return np.concatenate(vertices),np.concatenate(indices)


def heart_geometry():
    theta=np.linspace(0,2*np.pi,89)
    x=np.sin(theta)**3
    y=(13*np.cos(theta)-5*np.cos(2*theta)-2*np.cos(3*theta)-np.cos(4*theta))/17.
    P=[]
    for a in np.linspace(.018,np.pi-.018,27):
        r=np.sin(a)
        P.append(np.stack([.110*r*x,.113*r*y,.059*np.cos(a)*np.ones_like(x)],-1))
    rim=np.stack([.110*x,.113*y,np.full_like(x,.003)],-1)
    parts=[kit.sheet(np.array(P),mat=5),kit.tube(rim,.0017,6,mat=6)]
    # Two tiny diamond-set chains sweep around the gem. Gaps in the chain
    # make the moon catch a handful of points as the heart turns.
    for layer,phase in ((.68,.3),(.84,1.8)):
        for u in np.linspace(.06,6.0,8):
            a=np.linspace(u,u+.18,8)
            h=(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a))/17.
            z=.060*np.sqrt(1-layer*layer)+.005*np.sin(3*a+phase)
            trail=np.stack([.110*layer*np.sin(a)**3,.113*layer*h,z],axis=-1)
            parts.append(kit.tube(trail,.0018,6,mat=7))
    return join(parts)


class Flight:
    def __init__(self,stage):
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.petals=stage.mesh(self.program,petal_geometry())
        self.heart=stage.mesh(self.program,heart_geometry())

    def draw(self,t,values,lens_values):
        power=pearl(t)
        kit.put(self.program,**values,**lens_values,palm=tuple(held_light(t)),pulse=float(power))
        self.petals.render()
        if power>.004:self.heart.render()
