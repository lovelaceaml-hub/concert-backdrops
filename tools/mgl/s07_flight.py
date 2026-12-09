"""The low rail pass, lantern fairway, and two rising threads of the last crescendo."""
import moderngl as gl
import numpy as np

import kit


def camera_path(rows):
    return kit.Track([dict(t=t, eye=p, target=q, angle=fov, bank=roll)
                      for t,p,q,fov,roll in rows])


# Coordinates on the first cedar boat. Its left gunwale is 0.5–0.69 m from its centre.
RAIL = camera_path([
    (13.5, [-2.7,1.04,2.5], [0,1.0,-.65], 49, 0),
    (15.3, [-1.27,.62,.97], [-.38,.62,-.75], 55, -2),
    (16.75,[-.92,.42,-.14], [-.22,1.13,-1.02], 63, -3),
    (18.15,[-.91,.48,-1.31], [.03,1.60,-.96], 59, -1),
    (19.9, [-1.79,1.18,-2.05], [0,1.24,-.89], 48, 1),
    (22.4, [-2.95,1.62,-1.78], [0,1.22,-.90], 42, 0),
])

CRESCENDO = camera_path([
    (175.4, [-4,12,-213], [0,.7,-261], 49,-.5),
    (182.94,[-4.4,2.4,-220], [-7,1.12,-236], 53,-2),
    (189.06,[-8.8,1.35,-231], [-4,1.0,-248], 56,2.3),
    (195.92,[-2.8,1.80,-238.7], [3.4,1.70,-256], 57,1.3),
    (202.0, [3.5,2.15,-242.9], [.2,5.38,-258.4], 60,-2.1),
    (208.14,[1.65,2.60,-244.1], [0,5.9,-259.5], 64,-1.2),
    (210.05,[.72,2.85,-246.5], [0,5.6,-259.5], 65,-.7),
    (212.80,[-.26,5.40,-257.9], [.35,3.5,-277], 67,.3),
    (214.65,[-2.9,15.3,-264.5], [.3,.5,-289.8], 66,2.2),
    (217.36,[-4.3,52.8,-252.6], [0,.1,-291.0], 59,1.2),
    (219.85,[1.2,57.6,-249.7], [0,.1,-292], 54,-1.1),
    (224.8, [-7.1,51.2,-231.1], [0,.15,-290.7], 46,0),
])


def flight(lake,t,eye,target,fov,focus,blur,roll):
    if 13.5<t<22.4:
        weight=kit.smooth(13.5,15.25,t)*(1.-kit.smooth(19.8,22.4,t))
        boat=lake.hero_at(lake.names["first"],t)
        c,s=np.cos(boat[2]),np.sin(boat[2])
        basis=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        at=np.array([boat[0],.019*np.sin(t*1.1),boat[1]])
        pos=at+basis@RAIL("eye",t)
        look=at+basis@RAIL("target",t)
        angle,bank=RAIL("angle",t),RAIL("bank",t)
    elif 175.4<t<224.8:
        weight=kit.smooth(175.4,181.0,t)*(1.-kit.smooth(220.4,224.8,t))
        pos,look=CRESCENDO("eye",t),CRESCENDO("target",t)
        angle,bank=CRESCENDO("angle",t),CRESCENDO("bank",t)
        # Arc over the foreground lantern's brass rail as the lake avenue narrows.
        # The lift is complete before the lamp passes under the lens.
        clearance=kit.smooth(188.1,190.2,t)*(1.-kit.smooth(191.25,192.05,t))
        pos=pos+np.array([0.,1.65*clearance,0.])
        look=look+np.array([0.,.32*clearance,0.])
    else:
        return eye,target,fov,focus,blur,roll
    distance=np.linalg.norm(look-pos)
    return (eye+(pos-eye)*weight,target+(look-target)*weight,
            fov+(angle-fov)*weight,focus+(distance-focus)*weight,
            blur+(.48-blur)*weight,roll+(bank-roll)*weight)


def near_lanterns():
    # Float a staggered avenue around the actual flight path. Every lamp is drawn
    # in the reflection and light map, using the same paper, cedar and flame as the field.
    at=[(-6.3,-219.8),(-1.7,-222.6),(-8.3,-224.1),(-4.6,-225.5),(-10.1,-229.6),
        (-6.3,-232.3),(-9.,-235.8),(-3.9,-236.2),(-6.8,-239.2),(0.,-241.2),
        (-3.7,-244.1),(3.3,-245.2),(7.2,-247.7),(1.6,-248.1),
        (3.9,-251.6),(-1.6,-253.4),(3.,-256.3),(-2.9,-257.2)]
    rng=np.random.default_rng(907)
    rows=np.zeros((len(at),28))
    rows[:,:2]=at
    rows[:,2]=rng.uniform(.72,1.10,len(at))
    rows[:,3:7]=rng.random((len(at),4))*[1,6.28,.020,6.28]
    rows[:,7]=[0,1,0,2,0,2,3,0,1,0,2,0,1,0,0,2,0,1]
    rows[:,8]=rng.uniform(141,165,len(at)); rows[:,9]=22
    rows[:,10:12]=rng.uniform(-15,15,(len(at),2))
    rows[:,19]=rows[:,8]-5; rows[:,20:23]=1.; rows[:,23]=-1; rows[:,24:27]=1.
    return rows


def heart_point(u,side):
    a=np.pi*(1.-u)
    y=13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a)
    return np.array([side*8.65*np.sin(a)**3,.50+(17+y)*.365,
                     -258.5+1.25*np.sin(a)+side*.55*np.sin(2*a)])


def leaf(start,tangent,side,j):
    # A translucent blade tapers around a raised midrib. Each has its own cant.
    direction=kit.unit([side*(.69+.16*np.cos(j)),.58+.26*np.sin(j*.85),.17*np.cos(j*.9)])
    across=kit.unit(np.cross(direction,tangent))
    u=np.linspace(0,1,12)
    blade=[]
    for w in np.linspace(-1,1,7):
        curve=(u[:,None]*direction*(.54+.16*np.cos(j*.7))
               +np.sin(np.pi*u)[:,None]*across*w*.155)
        curve[:,1]+=(1.-np.abs(w))*.065*np.sin(np.pi*u)-.08*u*u
        blade.append(start+curve)
    return kit.sheet(blade,2 if side<0 else 3)


def arch():
    pieces=[]
    u=np.linspace(.004,.996,148)
    for side in (-1,1):
        path=np.array([heart_point(x,side) for x in u])
        for strand in range(3):
            phase=u*9.8+strand*2.094
            cord=path+np.column_stack((.075*np.cos(phase),.073*np.sin(phase),
                                       .05*np.sin(phase*1.5)))
            radius=(.012+.024*np.sin(np.pi*u)**.64)*(1. if strand==0 else .52)
            mesh=kit.tube(cord,radius,7,0 if side<0 else 1)
            mesh[0][:,6]=np.repeat(u,mesh[0].shape[0]//len(u))
            pieces.append(mesh)
        for j,x in enumerate(np.linspace(.27,.82,9)):
            pt=heart_point(x,side)
            tangent=kit.unit(heart_point(x+.002,side)-pt)
            pieces.append(leaf(pt,tangent,side if j%3 else -side,j))
    return kit.join(pieces)


ARCH_VERT="""#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float t,mirror;
out vec3 wp,normal; out vec2 uv; flat out int material;
void main(){
 wp=pos; wp.z+=.072*sin(wp.y*.9+t*.46); wp.x+=.049*sin(wp.y*1.5-t*.39);
 normal=nrm; uv=st; material=int(mat+.5);
 gl_Position=vp*vec4(wp.x,mirror*wp.y,wp.z,1.);
}
"""
ARCH_FRAG="""#version 330
in vec3 wp,normal; in vec2 uv; flat in int material;
uniform float t,mirror; uniform vec3 eye;
out vec4 colour;
void main(){
 vec3 n=normalize(normal),v=normalize(eye-wp);
 float show=smoothstep(196.,201.,t)*(1.-smoothstep(215.,219.,t));
 if(show<=.001) discard;
 vec3 c;
 if(material<2){
  float front=smoothstep(-.02,.10,(t-197.)*.14-uv.x);
  if(front<.01) discard;
  float wave=fract(uv.x*1.5-(t-202.)*.23+.22*float(material));
  float bead=exp(-pow((wave-.78)*12.,2.));
  float tail=smoothstep(.36,.77,wave)*(1.-smoothstep(.76,.83,wave));
  vec3 dye=material==0?vec3(1.,.52,.14):vec3(1.,.22,.34);
  c=dye*(.59+tail*1.4)+mix(dye,vec3(1.3,1.12,.80),.69)*bead*3.0;
  c*=front;
 }else{
  float rim=pow(1.-abs(dot(n,v)),2.);
  float rib=exp(-pow((uv.x-.5)*20.,2.));
  vec3 satin=mix(vec3(.14,.24,.105),vec3(.79,.65,.28),rim+.13*rib);
  c=satin*(.65+.33*abs(n.y))+.20*vec3(1.0,.47,.17)*rib;
 }
 colour=vec4(c*show,length(eye-wp));
}
"""


EMBER_VERT="""#version 330
in vec3 pos; in float phase,side;
uniform mat4 vp; uniform float t,mirror,height;
out float light,tone;
void main(){
 vec3 p=pos+vec3(.07*sin(t*.47+phase*57.),.035*sin(t*.31+phase*21.),.04*cos(t*.39+phase*43.));
 gl_Position=vp*vec4(p.x,mirror*p.y,p.z,1.);
 float reveal=smoothstep(197.+phase*7.3,199.+phase*7.3,t);
 float pulse=.5+.5*cos(phase*13.1-t*1.55+.58*side);
 light=reveal*(1.-smoothstep(214.,217.5,t))*(.19+.83*pow(pulse,6.));
 tone=side;
 gl_PointSize=clamp(height*(.009+.011*phase)/max(.01,gl_Position.w),1.,height*.012);
}
"""
EMBER_FRAG="""#version 330
in float light,tone; out vec4 colour;
void main(){
 vec2 p=gl_PointCoord-.5; float d=dot(p,p);
 float core=exp(-32.*d)+.15*exp(-8.*d);
 colour=vec4(mix(vec3(1.35,.70,.27),vec3(1.20,.48,.58),tone)*light*core,0.);
}
"""


class Trails:
    def __init__(self,stage):
        self.program=stage.ctx.program(vertex_shader=ARCH_VERT,fragment_shader=ARCH_FRAG)
        self.geometry=stage.mesh(self.program,arch())
        self.motes=stage.ctx.program(vertex_shader=EMBER_VERT,fragment_shader=EMBER_FRAG)
        rng=np.random.default_rng(1207)
        seeds=[]
        for side in (-1,1):
            for u in np.linspace(.04,.96,420):
                radius=.10+.24*rng.random()
                pt=heart_point(u,side)+rng.normal(0,radius,3)
                seeds.append([*pt,u,(side+1)/2])
        self.points=stage.ctx.vertex_array(self.motes,[(stage.ctx.buffer(np.asarray(seeds,"f4").tobytes()),
                                                       "3f f f","pos","phase","side")])
        self.height=stage.H

    def draw(self,lens,t,mirror):
        if 196.<t<219.:
            kit.put(self.program,vp=lens.vp,t=t,mirror=mirror,eye=tuple(lens.pos*[1,mirror,1]))
            self.geometry.render()

    def glow(self,lens,t,mirror):
        if 197.<t<217.5:
            kit.put(self.motes,vp=lens.vp,t=t,mirror=mirror,height=float(self.height))
            self.points.render(gl.POINTS)
