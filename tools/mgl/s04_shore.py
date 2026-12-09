"""Two articulated figures on a low ledge. Their reconciliation starts the first warm ring."""
import math
from functools import lru_cache

import numpy as np
import kit

VERT = """#version 330
in vec3 pos, nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[20]; uniform float mirror;
out vec3 wp, wn; out vec2 uv; flat out int material;
void main(){
 int code=int(mat+.5); mat4 joint=bones[code/10]; material=code%10;
 vec4 p=joint*vec4(pos,1.); wp=p.xyz; wn=normalize(mat3(joint)*nrm); uv=st;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
FRAG = """#version 330
in vec3 wp, wn; in vec2 uv; flat in int material; out vec4 o;
uniform vec3 realEye, silk, flame, MOON, SUN, sunCol;
uniform float moonGain,dawn,light,t;
float filament(float s,float width){
 float aa=clamp(fwidth(s),.002,.5);
 return (1.-smoothstep(width,width+aa,min(fract(s),1.-fract(s))))*(1.-smoothstep(.20,.48,aa));
}
void main(){
 vec3 V=normalize(realEye-wp),N=normalize(wn);
 float rim=pow(1.-abs(dot(N,V)),2.);
 vec3 key=normalize(vec3(-.55,.73,.43));
 float wrapped=clamp(.32+.68*dot(N,key),0.,1.);
 float gloss=pow(max(dot(N,normalize(V+key)),0.),24.);
 float fil=filament(uv.y*12.+.34*sin(uv.x*9.),.033);
 float cross=filament(uv.x*7.+.28*sin(uv.y*5.),.032);
 float point=filament(uv.x*8.+.28*sin(uv.y*6.),.036)*filament(uv.y*13.,.032);
 float shimmer=.64+.36*sin(uv.x*83.+uv.y*58.+t*1.4);
 vec3 colour;
 if(material==0){ // slub silk, embroidered along the cut of the garment
   colour=silk*(.04+.26*wrapped)+flame*(.75*rim+.44*fil+.21*cross+point*shimmer*2.8);
 }else if(material==1){ // neck, ears, face and hands share a translucent warm rim
   colour=mix(silk,flame,.30)*(.18+.59*wrapped)+flame*(.55*rim+.16*gloss+.26*fil);
 }else if(material==2){ // swept hair strands
   colour=silk*.20+flame*(.035+.47*rim+.34*fil+.20*gloss);
 }else if(material==3){ // detail of eyes, hem, cuff or clasp
   colour=flame*(.48+.43*wrapped+.65*gloss);
 }else{ // the slate ledge, wet along the waterline
   float seam=.5+.5*sin(wp.x*5.3+wp.z*9.2+sin(wp.x*13.)*.34);
   colour=vec3(.023,.05,.068)*(.38+wrapped)+vec3(.055,.082,.1)*seam+gloss*vec3(.2,.25,.29);
 }
 colour*=material==4?1.:light;
 o=vec4(colour,length(wp-realEye));
}
"""

def translation(x=0., y=0., z=0.):
    m = np.eye(4)
    m[:3, 3] = x,y,z
    return m

def turn(angle, axis):
    c,s=math.cos(angle),math.sin(angle)
    m=np.eye(4)
    if axis=='y':
        m[0,0],m[0,2],m[2,0],m[2,2]=c,s,-s,c
    else:
        m[1,1],m[1,2],m[2,1],m[2,2]=c,-s,s,c
    return m

def point(m, xyz):
    return m[:3,:3]@xyz+m[:3,3]

def segment(a,b):
    up=kit.unit(b-a)
    side=kit.unit(np.cross(up,[0.,0.,1.]) if abs(up[2])<.94 else np.cross(up,[1.,0.,0.]))
    front=np.cross(side,up)
    m=np.eye(4)
    m[:3,:3]=np.stack([side,up,front],axis=1)
    m[:3,3]=a
    return m

class Sculpture:
    """Local surface of each joint, all joints drawn in one indexed mesh."""
    def __init__(self, stage, prog, elder):
        pieces=[]
        def loft(bone,mat,profile, centre=(0.,0.,0.),detail=32):
            a=np.linspace(0,2*np.pi,detail+1)
            rows=[]
            for h,rx,rz,bias in profile:
                rows.append(np.stack([rx*np.cos(a),np.full_like(a,h),rz*np.sin(a)+bias],axis=-1)+centre)
            xyz=np.array(rows)
            mesh=kit.sheet(xyz,mat=bone*10+mat)
            pieces.append(mesh)
        def ovoid(bone,mat,centre,rx,ry,rz,detail=26):
            curve=np.linspace(-np.pi/2+.003,np.pi/2-.003,15)
            loft(bone,mat,[(ry*np.sin(th),rx*np.cos(th),rz*np.cos(th),0) for th in curve],centre,detail)
        # A fitted coat, natural neck and a shaped head with forehead, chin and cheeks.
        width=1.08 if elder else 1.
        loft(1,0,[(.0,.20*width,.13,0),(.11,.24,.155,-.012),(.23,.17,.12,0),(.37,.19,.13,.007),
                  (.48,.232*width,.13,.005),(.53,.17,.103,.015),(.56,.067,.069,.015)])
        if elder:
            loft(1,0,[(-.35,.29,.18,-.018),(-.2,.265,.17,-.016),(0,.215,.143,0),(.22,.17,.12,0)])
        ovoid(1,3,(.044,.454,.132),.017,.022,.009)
        loft(2,1,[(-.079,.060,.061,0),(.025,.065,.069,.005),(.075,.060,.063,0)])
        loft(2,1,[(.011,.04,.068,.02),(.043,.083,.092,.021),(.098,.109,.112,.004),
                  (.156,.119,.116,0),(.215,.111,.116,-.008),(.254,.095,.099,-.012),(.276,.045,.07,-.016)])
        ovoid(2,1,(0,.127,.111),.022,.041,.032)
        for sign in (-1,1):
            ovoid(2,1,(sign*.111,.132,-.002),.022,.036,.017)
            ovoid(2,2,(sign*.048,.153,.103),.024,.006,.009,16)
        loft(2,2,[(.185,.117,.118,-.01),(.224,.114,.118,-.013),(.263,.086,.091,-.018),(.279,.039,.056,-.021)])
        ovoid(2,2,(0,.125,-.075),.107,.114,.067)
        if elder:
            ovoid(2,2,(0,.125,-.133),.070,.066,.062)
        for i in range(2):
            n=3+i*3
            loft(n,0,[(0,.093,.083,0),(.074,.10,.095,0),(.21,.081,.078,0),(.29,.068,.067,0)])
            loft(n+1,0,[(0,.068,.065,0),(.065,.079,.072,0),(.18,.059,.053,0),(.253,.043,.044,0)])
            loft(n+1,3,[(.224,.048,.048,0),(.236,.049,.048,0),(.240,.046,.046,0)])
            ovoid(n+2,1,(0,.042,.001),.046,.069,.025)
            for j in range(4):
                x=-.032+j*.020
                ovoid(n+2,1,(x,.107-.011*abs(j-1),.003),.0095,.049-.006*abs(j-1),.009)
            ovoid(n+2,1,(-.041,.054,.012),.020,.036,.012)
            leg=9+i*3
            loft(leg,0,[(0,.103,.113,0),(.11,.103,.105,0),(.28,.081,.078,0),(.393,.066,.069,0)])
            loft(leg+1,0,[(0,.066,.065,0),(.12,.083,.073,0),(.32,.048,.054,0),(.362,.045,.049,0)])
            ovoid(leg+2,2,(0,-.012,.045),.066,.052,.141)
        if not elder:
            ovoid(15,4,(0,-.18,0),1.84,.24,.73,64)
        vs,ts=[],[]
        count=0
        for v,tris in pieces:
            vs.append(v);ts.append(tris+count);count+=len(v)
        self.mesh=stage.mesh(prog,(np.concatenate(vs),np.concatenate(ts)))

@lru_cache(maxsize=8)
def pose(t,elder):
    s=kit.smooth
    # The left person bows, waits, then reaches. The right turns to listen a beat
    # later and reaches back when the first pair of rings meets.
    offer=s(34.,42.,t)*(1.-s(62.,72.,t))
    answer=s(41.6,48.3,t)*(1.-s(62.,72.,t))
    breath=.006*math.sin(t*1.46+int(elder))
    x=(-15.66-.13*s(42.,48.,t) if elder else -16.87+.10*s(34.,42.,t))
    root=translation(x,.052,-59.25+(.12-.096*s(42.,48.,t) if elder else .018*s(34.,42.,t)))
    yaw=(.15-1.20*s(38.,46.,t)) if elder else 1.065
    base=root@turn(yaw,'y')
    spine=base@translation(0,.755+breath,0)@turn((.03+.12*answer if elder else .06+.28*offer),'x')
    head=spine@translation(0,.562,.012)@turn((.14*answer if elder else .25*offer),'x')
    transforms=[np.eye(4) for _ in range(20)]
    transforms[:3]=[base,spine,head]
    for i,sign in enumerate((-1,1)):
        shoulder=point(spine,[sign*.204,.463,0])
        active=(i==1 if elder else i==0)
        reach=(answer if elder else offer) if active else 0.
        elbow_local=[sign*(.235-.07*reach),.204+.075*reach,.024+.20*reach]
        wrist_local=[sign*(.233-.077*reach),-.045+(.21 if elder else .32)*reach,.043+.399*reach]
        elbow=point(spine,elbow_local);wrist=point(spine,wrist_local)
        n=3+i*3
        transforms[n]=segment(shoulder,elbow);transforms[n+1]=segment(elbow,wrist)
        transforms[n+2]=segment(wrist,wrist+(wrist-elbow)*.6+np.array([0,.035*reach,0]))
        hip=point(base,[sign*.102,.805,0])
        knee=point(base,[sign*.116,.415,.022+sign*.041])
        ankle=point(base,[sign*.121,.060,-.016+sign*.056])
        n=9+i*3
        transforms[n]=segment(hip,knee);transforms[n+1]=segment(knee,ankle)
        transforms[n+2]=base@translation(sign*.121,.056,-.016+sign*.056)
    transforms[15]=translation(-16.27,-.012,-59.15)
    return np.array(transforms).transpose(0,2,1).astype('f4')

class Shore:
    def __init__(self,stage):
        self.prog=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.people=[Sculpture(stage,self.prog,elder) for elder in (False,True)]
    def draw(self,t,values,lens_values):
        for i,person in enumerate(self.people):
            light=.65+.42*kit.smooth(34.,48.,t)+.18*kit.smooth(66.,81.,t)
            kit.put(self.prog,**values,**lens_values,bones=pose(t,bool(i)),light=float(light),
                    silk=(.053,.19,.24) if i else (.28,.115,.088),
                    flame=(.64,.86,.99) if i else (1.,.64,.30))
            person.mesh.render()
