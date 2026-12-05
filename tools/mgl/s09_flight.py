"""A hand gives a heart, a puzzle-piece aperture opens, and the camera follows it into the river valley."""
import math

import moderngl as gl
import numpy as np

import kit
from s09_valley import Valley, channel, height


def blend(a,b,k):
    return np.asarray(a)*(1-k)+np.asarray(b)*k


def aperture(t):
    return np.array([.82+2.9*(1.-kit.smooth(191.8,194.6,t))-1.13*kit.smooth(193.1,196.20,t),1.34,-2.58])


def outline(angle):
    a=np.arctan2(np.sin(angle),np.cos(angle))
    return (.76/(abs(np.cos(a))**4+abs(np.sin(a))**4)**.25
            +.27*np.exp(-((a-1.57)/.24)**2)-.20*np.exp(-((a+.02)/.25)**2)
            +.16*np.exp(-((a+2.88)/.23)**2))


def casing():
    a=np.linspace(0,2*np.pi,160,endpoint=False)
    hole=outline(a)
    box=(1.42/(abs(np.cos(a))**6+abs(np.sin(a))**6)**(1/6)
         +.31*np.exp(-((a-1.54)/.19)**2)-.25*np.exp(-((a-3.12)/.23)**2))
    profile=[(box-.06,-.17),(box,-.13),(box,.06),(box-.04,.10),
             (box-.085,.11),(hole+.13,.11),(hole+.061,.13),
             (hole+.027,.12),(hole,.07),(hole,-.19),(hole+.035,-.22),(box-.06,-.17)]
    points=np.stack([np.column_stack((r*np.cos(a),r*np.sin(a)*.88,np.full(len(a),z))) for r,z in profile])
    points=np.concatenate((points,points[:,:1]),axis=1)
    uv=np.stack(np.meshgrid(np.linspace(0,1,len(a)+1),np.linspace(0,1,len(profile))),axis=-1)
    return kit._grid(points,uv,0,wrap=True)


def gem():
    a=np.linspace(0,2*np.pi,105)
    x=16*np.sin(a)**3/17
    y=(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a))/18
    rings=np.linspace(0,np.pi,32)
    points=np.stack([np.column_stack((x*max(.0005,np.sin(r)),y*max(.0005,np.sin(r)),
                       np.full(len(x),.43*np.cos(r)))) for r in rings])
    uv=np.stack(np.meshgrid(a/(2*np.pi),rings/np.pi),axis=-1)
    return kit._grid(points,uv,1,wrap=True)


OBJ_V="""#version 330
in vec3 pos,nrm;in vec2 st;in float mat;
uniform mat4 vp;uniform vec3 centre,right,above,front;
uniform float scale;
out vec3 W,N;out vec2 UV;out float kind;
void main(){mat3 basis=mat3(right,above,front);W=centre+basis*(scale*pos);N=basis*nrm;
UV=st;kind=mat;gl_Position=vp*vec4(W,1.);}
"""
OBJ_F="""#version 330
in vec3 W,N;in vec2 UV;in float kind;out vec4 o;uniform vec3 eye,fw;uniform float t,energy;
void main(){
vec3 v=normalize(eye-W),n=normalize(N); if(dot(n,v)<0.)n=-n;
float rim=pow(1.-abs(dot(n,v)),2.5);
vec3 l=normalize(vec3(-.64,.67,.40));float key=max(dot(n,l),0.);
float sheen=pow(max(dot(n,normalize(l+v)),0.),37.);
vec3 c;
if(kind<.5){
 float groove=smoothstep(.090,.094,abs(UV.y-.475))+.3*smoothstep(.42,.5,UV.y);
 float line=pow(.5+.5*cos(2.*3.14159*UV.x*128.+.2*cos(UV.y*15.)),24.);
 vec3 face=mix(vec3(.018,.032,.044),vec3(.24,.125,.041),clamp(groove,0.,1.));
 c=face*(.26+1.14*key)+vec3(.81,.41,.17)*(sheen*.55+rim*.12+line*.023);
 c+=vec3(.92,.36,.13)*exp(-pow((UV.y-.62)/.018,2.))*energy;
}else{
 float facet=.65+.35*abs(sin(UV.x*37.7+UV.y*6.28));
 float core=smoothstep(.02,.96,abs(dot(n,v)));
 c=(vec3(.118,.005,.026)*(.46+.54*key)+vec3(.67,.042,.084)*core*.39)*facet;
 float band=pow(.5+.5*cos(UV.x*62.83+UV.y*4.7),7.);
 c+=vec3(1.84,.68,.26)*(rim*.76+sheen*.72)+vec3(.21,.012,.037)*band;
 c*=energy;
}o=vec4(c,max(.04,dot(W-eye,fw)));}
"""
PORTAL="""#version 330
in vec2 uv;out vec4 o;uniform sampler2D oldView,valley;uniform vec3 fw,rt,up,cam,door;
uniform float tanfov,aspect,t,enter,exitMix;uniform vec3 disk;
float boundary(float a){
return .76/pow(pow(abs(cos(a)),4.)+pow(abs(sin(a)),4.),.25)
+.27*exp(-pow((a-1.57)/.24,2.))-.20*exp(-pow((a+.02)/.25,2.))+.16*exp(-pow((a+2.88)/.23,2.));}
void main(){
  vec3 d=normalize(fw+rt*(uv.x*2.-1.)*aspect*tanfov+up*(uv.y*2.-1.)*tanfov);
  float seen=1.;
  if(cam.z>door.z+.006 && t<196.66){
    float z=(door.z-cam.z)/min(-.0001,d.z);
    vec2 p=cam.xy+z*d.xy-door.xy;p.y/=.88;
    float a=atan(p.y,p.x),sd=length(p)-boundary(a);
    seen=(1.-smoothstep(-.018,.012,sd))*step(d.z,0.);
  }
  vec4 old=texture(oldView,uv),country=texture(valley,uv);
  float open=seen*enter;
  if(exitMix>0.){
    // The sky is revealed first. The valley stays on the round Earth until its last inlet closes.
    vec2 d=(uv-disk.xy)*vec2(aspect,1.);
    float edge=mix(2.4,disk.z,smoothstep(0.,.47,exitMix))*(1.-smoothstep(.45,1.,exitMix));
    float radius=length(d);
    float feather=.034+.038*(1.-exitMix);
    open*=1.-smoothstep(edge-feather,edge+feather,radius);
  }
  o=mix(old,country,open);
}
"""


TRAIL_V="""#version 330
in vec3 p;in float power;uniform mat4 vp;out float strength;
void main(){gl_Position=vp*vec4(p,1.);strength=power;}
"""
TRAIL_F="""#version 330
in float strength;out vec4 o;
void main(){o=vec4(vec3(.85,.20,.071)*strength,0.);}
"""
MOTES_V="""#version 330
in vec3 p;in vec3 item;uniform mat4 vp;uniform vec3 eye,fw;uniform float pixels;
out float power,kind;
void main(){float depth=max(.03,dot(p-eye,fw));
gl_Position=vp*vec4(p,1.);gl_PointSize=clamp(item.x*pixels/depth,1.,96.);power=item.y;kind=item.z;}
"""
MOTES_F="""#version 330
in float power,kind;out vec4 o;
void main(){vec2 p=gl_PointCoord*2.-1.;float r=length(p);if(r>=1.)discard;
float glint=exp(-dot((p-vec2(-.38,-.39)),(p-vec2(-.38,-.39)))*90.);
vec3 c;
if(kind<.5){
float rim=exp(-pow((r-.84)/.085,2.));
c=vec3(.23,.46,.59)*rim*.39+vec3(.98,.69,.44)*(glint+rim*max(.0,p.y-p.x)*.36);
}else{
float core=exp(-r*r*11.);float spikes=pow(max(0.,1.-abs(p.x)*abs(p.y)*69.),2.)*pow(1.-r,2.);
c=vec3(.96,.68,.38)*(core*.33+spikes*.85);}
o=vec4(c*power,0.);}
"""

class Flight:
    def __init__(self,stage,people):
        self.stage=stage;self.people=people
        origin,across,toward=people.transforms[3]
        self.o=origin;self.basis=np.column_stack((across,[0.,1.,0.],toward))
        c=stage.ctx;self.comp=stage.screen(PORTAL)
        self.solid=c.program(vertex_shader=OBJ_V,fragment_shader=OBJ_F)
        self.frame=stage.mesh(self.solid,casing());self.jewel=stage.mesh(self.solid,gem())
        self.valley=None
        self.thread=c.program(vertex_shader=TRAIL_V,fragment_shader=TRAIL_F)
        self.thread_buf=c.buffer(reserve=64*2*4*4,dynamic=True)
        self.thread_vao=c.vertex_array(self.thread,[(self.thread_buf,"3f f","p","power")])
        self.lights=c.program(vertex_shader=MOTES_V,fragment_shader=MOTES_F)
        self.light_buf=c.buffer(reserve=30*6*4,dynamic=True)
        self.light_vao=c.vertex_array(self.lights,[(self.light_buf,"3f 3f","p","item")])
        self.seed=np.random.default_rng(3945).uniform(size=(22,4))
        self.eye=kit.Track([dict(t=t,p=p) for t,p in [
            (191.6,[.45,1.60,3.50]),(193.0,[.25,1.44,2.08]),(194.35,[.21,1.40,1.63]),
            (195.25,[.02,1.35,-.04]),(196.1,[-.24,1.37,-1.75]),(196.60,[-.31,1.34,-2.61]),
            (198.3,[-.35,1.66,-6.50]),(200.0,[.37,2.06,-9.6]),(204.2,[.47,2.1,-10.8]),
            (208.2,[1.28,2.46,-17.]),(212.3,[3.8,3.98,-28.]),(217.6,[5.5,7.9,-39.]),
            (223.,[9.0,18.,-52.])]])
        self.look=kit.Track([dict(t=t,p=p) for t,p in [
            (191.6,[.0,1.08,-.02]),(193.05,[-.05,1.18,-.04]),(194.55,[-.14,1.26,-1.25]),
            (196.1,[-.38,1.27,-3.29]),(198.3,[.26,.7,-9.9]),(200.3,[1.1,.75,-16.3]),
            (205.2,[.98,.45,-19.1]),(211.5,[1.,.5,-39.8]),(216.2,[3.,.80,-55.]),
            (223.,[5.,1.0,-78.])]])
        self.route=kit.Track([dict(t=t,p=p) for t,p in [
            (194.3,[.0,1.20,-.36]),(195.0,[.04,1.48,-1.48]),(196.2,[-.34,1.43,-3.81]),
            (197.4,[.25,1.02,-6.60]),(198.5,[.63,1.21,-9.20]),(200.4,[.67,.62,-13.4]),
            (205.0,[1.08,.63,-17.0]),(209.,[.95,.63,-24.8]),(215.,[-.04,1.,-43.]),
            (223.,[-.23,1.2,-67.])]])

    def world(self,p):
        return self.o+self.basis@np.asarray(p)

    def local_view(self,world):
        l=(world.pos-self.o)@self.basis
        return kit.Lens(l,l+world.f@self.basis,world.fov,world.focus,world.blur,world.aspect)

    def view(self,t,aspect):
        eye=self.eye("p",t);look=self.look("p",t)
        return kit.Lens(eye,look,47.-3.*kit.smooth(198.,200.,t),
                        max(1.1,np.linalg.norm(look-eye)),.21,aspect)

    def lens(self,base,t):
        if not 190.95<t<202.0:return base
        k=kit.smooth(190.95,193.0,t)*(1.-kit.smooth(197.1,202.,t))
        loc=self.view(t,base.aspect);p=blend(base.pos,self.world(loc.pos),k)
        direction=kit.unit(blend(base.f,self.basis@loc.f,k))
        return kit.Lens(p,p+direction,base.fov*(1-k)+loc.fov*k,
                        base.focus*(1-k)+loc.focus*k,base.blur*(1-k)+loc.blur*k,base.aspect)

    def object(self,lens,mesh,centre,axes,size,t,energy):
        kit.put(self.solid,**kit.lens_values(lens),centre=centre,right=axes[:,0],above=axes[:,1],
                front=axes[:,2],scale=size,t=t,energy=energy)
        mesh.render()

    def heart(self,lens,p,size,t,energy=1.):
        # The jewel turns with the camera but its two distinct convex sides remain visible.
        a=.32*np.sin(t*1.5);z=-lens.f;right=lens.r*np.cos(a)+z*np.sin(a)
        axes=np.column_stack((right,lens.u,z*np.cos(a)-lens.r*np.sin(a)))
        self.object(lens,self.jewel,p,axes,size,t,energy)

    def palm(self,index,role,t,hand):
        frame=self.people.actors[index][role].where(t,"palm."+hand)
        o,x,z=self.people.transforms[index]
        return o+x*frame[0]+[0,frame[1]+.11-.25*(1.-self.people.focus(t)),0]+z*frame[2]

    def current(self,t):
        p=self.route("p",t)
        river=kit.smooth(198.,202.,t)
        p[0]=p[0]*(1.-river)+(channel(p[2])+.22)*river
        return p

    def orbit(self,t):
        u=kit.smooth(218.,248.8,t)
        lon=np.deg2rad(-48.+131.*u);lat=np.deg2rad(14.+17.*np.sin(np.pi*u))
        return 3.31*np.array((np.cos(lat)*np.sin(lon),np.sin(lat),-np.cos(lat)*np.cos(lon)))

    def echoes(self,stage,lens,t,head,trail,energy):
        if energy<.002:return
        c=stage.ctx;c.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE);c.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
        fb=c.fbo;fb.depth_mask=False
        tail=np.asarray(trail)
        valid=(tail-lens.pos)@lens.f>.72
        bad=np.flatnonzero(~valid)
        if len(bad):
            tail=tail[bad[-1]+1:]
        if len(tail)<3:
            fb.depth_mask=True;c.disable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
            return
        tangent=np.gradient(tail,axis=0);side=np.cross(tangent,lens.f)
        side/=np.maximum(np.linalg.norm(side,axis=1,keepdims=True),.001)
        u=np.linspace(0,1,len(tail));tw=.009*np.sin(np.pi*u)**.69
        pts=np.stack((tail+side*tw[:,None],tail-side*tw[:,None]),axis=1)
        ribbon=np.column_stack((pts.reshape(-1,3),np.repeat(energy*.18*np.sin(np.pi*u)*(.4+.6*u),2))).astype("f4")
        self.thread_buf.write(ribbon.tobytes());kit.put(self.thread,vp=lens.vp)
        self.thread_vao.render(gl.TRIANGLE_STRIP,vertices=len(ribbon))
        specks=[]
        for i,(a,b,k,d) in enumerate(self.seed):
            point=tail[min(len(tail)-1,int(a*(len(tail)-1)))]
            offset=lens.r*(b-.5)*.31+lens.u*(k-.28)*.31
            bubble=i%5==0
            size=.043+.030*d if bubble else .016+.035*d
            specks.append([*(point+offset),size,energy*(.42+.3*k)*np.sin(np.pi*a),0 if bubble else 1])
        self.light_buf.write(np.asarray(specks,"f4").tobytes())
        kit.put(self.lights,**kit.lens_values(lens),pixels=stage.H/(2.*lens.tan))
        self.light_vao.render(gl.POINTS,vertices=len(specks))
        fb.depth_mask=True;c.disable(gl.BLEND|gl.PROGRAM_POINT_SIZE)

    def landscape(self,stage,lens,t):
        if not 194.65<t<223.15:return
        if self.valley is None:
            c=stage.ctx;self.valley=Valley(stage)
            self.under,self.under_fb=stage._target(stage.W,stage.H)
            self.film=c.texture((stage.W,stage.H),4,dtype="f2")
            self.film.repeat_x=self.film.repeat_y=False
            self.fbo=c.framebuffer([self.film],c.depth_renderbuffer((stage.W,stage.H)))
        c=stage.ctx;c.copy_framebuffer(self.under_fb,stage.ms)
        outside=self.local_view(lens);view=outside if t<196.65 else self.view(t,lens.aspect)
        hero=self.current(t)
        self.valley.draw(stage,view,self.fbo,t,hero[2])
        if t>196.20:
            trail=[self.current(s) for s in np.linspace(max(194.3,t-1.3),t,32)]
            self.echoes(stage,view,t,hero,trail,1.)
            self.heart(view,hero,.15+.04*kit.smooth(199.,203.,t),t,1.)
        self.film.use(1);self.under.use(0)
        c.disable(gl.DEPTH_TEST|gl.BLEND|gl.CULL_FACE)
        # Only rays through the physical jigsaw opening get the second landscape.
        centre=-lens.pos
        z=max(.1,centre@lens.f)
        disk=(.5+.5*(centre@lens.r)/(z*lens.tan*lens.aspect),
              .5+.5*(centre@lens.u)/(z*lens.tan),3.16/(2.*z*lens.tan))
        stage.run(self.comp,stage.ms,disk=disk,oldView=0,valley=1,cam=outside.pos,door=aperture(t),t=t,
                  **kit.lens_values(outside),enter=kit.smooth(194.65,195.40,t),
                  exitMix=kit.smooth(216.0,223.15,t))
        c.enable(gl.DEPTH_TEST)

    def props(self,stage,lens,t):
        if 192.0<t<196.75:
            strength=.86+.14*kit.smooth(192.,193.2,t)
            # A complete bevel and back face pass the lens as the ring opens.
            self.object(lens,self.frame,self.world(aperture(t)),self.basis,strength,t,.54)
        if 192.22<t<=196.6:
            a=self.palm(3,0,min(t,193.94),"L");b=self.palm(3,1,min(t,194.35),"R")
            p=blend(a,b,kit.smooth(193.0,194.25,t))
            p=blend(p,self.world(self.route("p",t)),kit.smooth(194.22,195.,t))
            self.heart(lens,p,.131*kit.smooth(192.22,193.05,t),t,1.)
        if 218.<t<248.8:
            # The same emissive heart follows the restored globe's surface, visibly
            # rotating across its meridians before the twin campaign outlines form.
            p=self.orbit(t)
            e=kit.smooth(218.,222.,t)*(1.-kit.smooth(246.,248.8,t))
            trail=[self.orbit(s) for s in np.linspace(max(218.,t-3.4),t,32)]
            self.echoes(stage,lens,t,p,trail,e)
            self.heart(lens,p,.12*e,t,1.)
