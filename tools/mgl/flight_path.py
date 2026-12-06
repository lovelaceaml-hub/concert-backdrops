"""A procession of paired stems. The carriage and the luminous leading tip travel
through the same fixed, metre-scale volume, with room for near-lens parallax.
Units in the score are metres at the midpoint of each excursion.
"""
import math

import moderngl as gl
import numpy as np

import kit


VERT = """#version 330
in vec3 position, normal; in vec2 pattern; in float finish;
uniform mat4 vp; uniform vec3 origin, tangent, vertical, heading;
uniform float metre, mirror;
out vec3 N, world; out vec2 uv; flat out int kind;
void main(){
    vec3 p=origin+metre*(position.x*tangent+position.y*vertical+position.z*heading);
    world=p; p.y*=mirror;
    N=normalize(tangent*normal.x+vertical*normal.y+heading*normal.z);
    uv=pattern; kind=int(finish+.1); gl_Position=vp*vec4(p,1);
}"""
FRAG = """#version 330
in vec3 N,world; in vec2 uv; flat in int kind;
uniform vec3 eye,gold,rose; uniform float age,veil,mirror;
out vec4 col;
void main(){
    vec3 V=normalize(eye-world), n=normalize(N);
    float rim=pow(1.-abs(dot(n,V)),2.4);
    float glint=pow(abs(dot(n,normalize(V+normalize(vec3(-.42,.74,.51))))),27.);
    float shock=exp(-abs(age-uv.x)*17.);
    vec3 light=mix(gold,rose,smoothstep(.28,.82,uv.x));
    float a=veil; vec3 c;
    if(kind==0){
        float selvedge=smoothstep(.36,.5,abs(uv.y-.5));
        c=light*(.24+.75*selvedge+1.9*shock)+vec3(1,.82,.51)*glint;
        a*=.62+.32*shock;
    }else if(kind==1){
        float rib=exp(-abs(uv.y-.5)*43.);
        float veins=pow(max(0.,cos(uv.x*143.-abs(uv.y-.5)*21.)),12.);
        c=mix(vec3(.055,.13,.067),gold*.38, .14+.48*rim+.2*rib)+gold*(.07*veins+.42*glint+shock*.22);
        a*=.92;
    }else if(kind==2){
        c=mix(rose,gold, .5+.48*sin(6.*rim+uv.x*5.))*(.45+1.2*rim)+vec3(1.,.96,.8)*glint;
        a*=.07+.66*rim+.16*glint;
    }else if(kind==4){
        c=gold*(.19+.42*abs(dot(n,V))+.83*glint+shock*.62);a*=.94;
    }else if(kind==5){
        c=mix(rose*.24,rose*.65+vec3(.19,.035,.012),uv.x)+gold*(.12*rim+.37*glint);a*=.96;
    }else{
        c=light*(.54+1.85*shock+1.15*glint);a*=.82;
    }
    if(a<.009)discard;
    col=vec4(c*a,a);
}"""
GLINT_V = """#version 330
in vec3 position;in vec2 detail;
uniform mat4 vp;uniform vec3 origin,tangent,vertical,heading;
uniform float metre,mirror,pixel,time,age;
out float strength,phase;
void main(){
    float tip=exp(-abs(age-detail.x)*24.);
    vec3 p=origin+metre*(tangent*position.x+vertical*position.y+heading*position.z);
    p.y*=mirror;gl_Position=vp*vec4(p,1.);
    phase=detail.y;strength=(.22+.78*pow(.5+.5*cos(time*2.+phase),5.))*(.34+tip*1.8);
    gl_PointSize=clamp(pixel*metre*(.004+.012*strength)/max(.01,gl_Position.w),1.65,42.);
}"""
GLINT_F = """#version 330
in float strength,phase;uniform float veil;uniform vec3 gold,rose;out vec4 col;
void main(){
    vec2 p=2.*gl_PointCoord-1.;float r=length(p);
    float core=exp(-r*r*14.);
    float rays=exp(-min(abs(p.x),abs(p.y))*29.)*pow(max(0.,1.-r),1.6);
    float energy=(core+.56*rays)*strength*veil;
    col=vec4((mix(gold,rose,.5+.45*sin(phase))+vec3(.55))*energy,0.);
}"""


def stem(q, branch):
    """Twisting stems flank a clear opening in the direction of travel."""
    theta=1.26*np.pi*q + branch*.38
    return np.array([branch*(.61+.30*np.sin(theta*2.1))+.40*np.sin(2*np.pi*q),
                     .54*np.sin(theta*2.4+branch*.7)-.24, 6.2*(q-.5)])


def scenery(stage, seed, crown, material):
    rng=np.random.default_rng(seed)
    surfaces=[]; sparks=[]
    def patch(p, a, b, material):
        uv=np.stack(np.broadcast_arrays(a,b),-1)
        surfaces.append(kit._grid(p,uv,material))
    for side in (-1,1):
        q,v=np.meshgrid(np.linspace(0,1,129),np.linspace(0,1,5),indexing="ij")
        points=stem(q,side).transpose(1,2,0)
        twist=10*q+1.2*side
        width=(.012+.019*np.sin(np.pi*q))*(2*v-1)
        p=points+np.stack([width*np.cos(twist),width*np.sin(twist),width*.13],-1)
        patch(p,q,v,0)
        for index in range(13 if seed==2 else 5):
            age=(index+.75)/13
            root=stem(age,side); size=rng.uniform(.08,.23)
            u,v=np.meshgrid(np.linspace(0,1,16),np.linspace(0,1,9),indexing="ij")
            vane=np.sin(np.pi*u)**.82*(v-.5)*size*.97
            curl=size*(u**2*.30+np.sin(np.pi*u)*.23)
            p=root+np.stack([side*size*u*1.38, size*u*.78+vane, curl+side*vane*.63],-1)
            patch(p,u,v,1)
        for age in rng.uniform(.005,.996,350):
            radius=rng.uniform(.008,.065)
            sparks.append([*(stem(age,side)+rng.normal(0,radius,3)),age,rng.uniform(0,8)])
    # Fine tubes support a twin-heart opening. Their sections turn through the
    # key light as the camera rounds the shoulders and passes the two stems.
    for side,scale in ([(-1,.055),(1,.049)] if crown else []):
        a,b=np.meshgrid(np.linspace(0,2*np.pi,151),np.linspace(0,2*np.pi,9),indexing="ij")
        x=16*np.sin(a)**3
        y=13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a)
        x0=scale*x+side*.28; y0=scale*y+.17
        dx=np.gradient(x0,axis=0);dy=np.gradient(y0,axis=0)
        length=np.maximum(.0001,np.hypot(dx,dy))
        p=np.stack([x0+.013*dy/length*np.cos(b),y0-.013*dx/length*np.cos(b),
                    1.0+side*.30+side*x0*.32+.013*np.sin(b)],-1)
        patch(p,a/(2*np.pi),b/(2*np.pi),3)
        for k in range(0,151,2):
            sparks.append([*p[k,0],k/150,rng.uniform(0,8)])
    # Hollow bubble skins have real curvature, so the reflected colour moves
    # around the edge independently of the nearby leaves.
    for age in ((.17,.29,.49,.71,.83,.91) if seed==5 else (.29,.78)):
        root=stem(age,1 if age>.5 else -1)+[.15,.22,0]
        a,b=np.meshgrid(np.linspace(.002,np.pi-.002,15),np.linspace(0,2*np.pi,25),indexing="ij")
        n=np.stack([np.sin(a)*np.cos(b),np.cos(a),np.sin(a)*np.sin(b)],-1)
        patch(root+rng.uniform(.045,.105)*n,a/np.pi,b/(2*np.pi),2)
    # The route passes a different object in each world: folded star paper,
    # rose petals, meadow seeds, a copper staff, and a colonnade of lamplight.
    if seed==1:
        for phase in (.08,.32,.59,.86):
            tip=stem(phase,1 if phase>.5 else -1)
            a,v=np.meshgrid(np.linspace(0,2*np.pi,11),np.linspace(.02,1.,5),indexing="ij")
            radius=np.where(np.cos(a*5)>.5,.23,.105)*v
            p=tip+np.stack([radius*np.sin(a),radius*np.cos(a),.086*(1.-v)+.028*np.cos(5.*a)*v],-1)
            patch(p,a/(2*np.pi),v,4)
    elif seed==2:
        for phase in (.14,.42,.72,.91):
            tip=stem(phase,1 if phase>.5 else -1)
            for petal in range(13):
                angle=petal*2.39996
                u,v=np.meshgrid(np.linspace(0,1,12),np.linspace(-1,1,9),indexing="ij")
                radius=.055+.14*u+.036*(petal/13)
                spread=.102*np.sin(np.pi*u*.84)*v
                height=.14*np.sin(u*np.pi*.77)-.035*u*u*v*v+.007*petal
                p=tip+np.stack([radius*np.cos(angle)-spread*np.sin(angle),height,
                                 radius*np.sin(angle)+spread*np.cos(angle)],-1)
                patch(p,u,(v+1)*.5,5)
    elif seed in (10,11):
        for idx in range(5 if seed==10 else 9):
            u,v=np.meshgrid(np.linspace(0,1,101),np.linspace(0,1,3),indexing="ij")
            if seed==10:
                angle=u*5.2+.20
                p=np.stack([(1.03+idx*.045)*np.cos(angle),.67*np.sin(angle)+idx*.066+(v-.5)*.012,
                            6.6*(u-.50)],-1)
            else:
                angle=np.pi*u
                p=np.stack([(1.48+idx*.012)*np.cos(angle),1.55*np.sin(angle)-.77,
                            np.full_like(v,idx*.71-2.8)+(v-.5)*.023],-1)
            patch(p,u,v,3)
            for k in range(0,101,4):
                sparks.append([*p[k,0],k/100,rng.uniform(0,8)])
    prog=stage.ctx.program(vertex_shader=VERT,fragment_shader=material)
    verts=[];idx=[];offset=0
    for v,i in surfaces:
        verts.append(v);idx.append(i+offset);offset+=len(v)
    ctx=stage.ctx
    body=ctx.vertex_array(prog,[(ctx.buffer(np.vstack(verts).astype('f4').tobytes()),'3f 3f 2f 1f','position','normal','pattern','finish')],ctx.buffer(np.vstack(idx).astype('i4').tobytes()))
    glint=ctx.program(vertex_shader=GLINT_V,fragment_shader=GLINT_F)
    points=ctx.vertex_array(glint,[(ctx.buffer(np.array(sparks,'f4').tobytes()),'3f 2f','position','detail')])
    return prog,body,glint,points


def directed(original, routes, palette, seed, holds=()):
    class Film(original):
        def __init__(self,stage,cfg):
            super().__init__(stage,cfg)
            self.ways=[]
            for start,end,metre,hand in routes:
                axis=original.lens(self,(start+end)*.5,16/9,(0,0))
                self.ways.append((start,end,metre,hand,axis))
            material=getattr(original,"flight_material",FRAG)
            self.carvings=[scenery(stage,seed,crown,material) for crown in (False,True)]

        def lens(self,t,aspect,jitter):
            for a,b in holds:
                if a-1.5 < t < b+1.5:
                    mid=(a+b)*.5
                    w=kit.smooth(a-1.5,a,t)*(1.-kit.smooth(b,b+1.5,t))
                    t=t+(mid+.10*(t-mid)-t)*w
                    break
            base=original.lens(self,t,aspect,jitter)
            for a,b,metre,hand,axis in getattr(self,'ways',()):
                if not a<t<b: continue
                p=(t-a)/(b-a); w=math.sin(math.pi*p)**2
                # The lens crosses the near side of the sprig then passes the
                # open hearts and lifts over the small world they were lighting.
                lane=hand*(.48*math.sin(2*math.pi*p)-.22)
                y=-.20+.56*math.sin(math.pi*p*1.3)
                travel=axis.pos+metre*(axis.r*lane+axis.u*y+axis.f*(6.1*p-1.95))
                target=axis.pos+metre*(axis.r*(lane*.43)+axis.u*(.13+.34*p)+axis.f*(6.1*p-.03))
                pos=(1-w)*base.pos+w*travel
                direction=kit.unit((1-w)*base.f+w*kit.unit(target-travel))
                return kit.Lens(pos,pos+direction,base.fov+(13.-5.*p)*w,
                                base.focus*(1-w)+metre*1.8*w,base.blur*(1.-.7*w),
                                aspect,roll=hand*9.*math.sin(2*np.pi*p)*w,near=base.near,far=base.far,jitter=jitter)
            return base

        def draw(self,stage,lens,t,mirror):
            super().draw(stage,lens,t,mirror)
            for a,b,metre,hand,axis in self.ways:
                if not a<t<b: continue
                age=(t-a)/(b-a)
                fade=kit.smooth(0.,.17,age)*(1-kit.smooth(.78,1.,age))
                target=stage.ms if mirror>0 else stage.mirror
                target.use();target.depth_mask=False
                ctx=stage.ctx;ctx.enable(gl.BLEND|gl.DEPTH_TEST|gl.PROGRAM_POINT_SIZE)
                ctx.disable(gl.CULL_FACE)
                ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
                common=dict(vp=lens.vp,origin=tuple(axis.pos+axis.f*metre*1.45),
                            tangent=tuple(hand*axis.r),vertical=tuple(axis.u),heading=tuple(axis.f),
                            metre=metre,mirror=mirror,age=age,veil=fade,gold=palette[0],rose=palette[1])
                prog,body,glint,points=self.carvings[(a,b,metre,hand) == routes[-1] or (len(routes)>3 and a==routes[-2][0] and seed!=11)]
                kit.put(prog,eye=tuple(lens.pos),time=t,**common);body.render(gl.TRIANGLES)
                ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
                kit.put(glint,time=t,pixel=stage.H/(2*lens.tan),**common);points.render(gl.POINTS)
                target.depth_mask=True;ctx.disable(gl.BLEND)
    return Film
