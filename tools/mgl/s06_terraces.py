"""Raised wheat terraces, their stone-lined watercourses and windbreaks of olive trees."""
import math

import numpy as np

import kit


# Each bank rises away from the camera. The same contour places the crop, walls and roots.
BANKS = ((15.8, .72), (27.5, .97), (47.0, 1.16), (76.0, 1.48))
STEPS = """
float bankPlace(vec2 p){return -p.y+3.8*sin(p.x*.083)+.94*sin(p.x*.27+.6);}
float bankHeight(vec2 p){
 float s=bankPlace(p);
 return .72*smoothstep(15.3,16.25,s)+.97*smoothstep(27.,27.95,s)
       +1.16*smoothstep(46.5,47.45,s)+1.48*smoothstep(75.5,76.45,s);
}
"""


def base_height(x,z):
    """Undisturbed swale before the first terrace. Mirrors fieldHeight in s06."""
    r = np.hypot(x,z)
    a = kit.smooth(12,45,r)
    b = kit.smooth(46,170,r)
    return (a*(.48*np.sin(.043*x+.026*z+.8*np.sin(.071*z))+.31*np.sin(.051*z-.012*x))
            + b*4.8*(.52+.24*np.sin(.023*x+.017*z)+.24*np.cos(.032*z-.009*x)))


def field_height(x,z):
    along=-z+3.8*np.sin(x*.083)+.94*np.sin(x*.27+.6)
    banks=sum(rise*kit.smooth(distance-.5,distance+.45,along) for distance,rise in BANKS)
    return base_height(x,z)+banks


def boundary(x, distance):
    return -distance + 3.8*math.sin(x*.083)+.94*math.sin(x*.27+.6)


VERT = """#version 330
in vec3 pos,nrm; in vec2 uv; in float mat; uniform mat4 vp; uniform float t;
out vec3 P,N; out vec2 st; flat out int kind;
void main(){
 P=pos; N=nrm; st=uv; kind=int(mat+.5);
 if(kind==3) P.x+=.052*sin(pos.z*.64+pos.x*.31-t*.93)*uv.y;
 gl_Position=vp*vec4(P,1.);
}
"""


FRAG = """#version 330
in vec3 P,N; in vec2 st; flat in int kind; out vec4 color;
uniform vec3 eye,SUN,sunCol,skyTop,skyLow; uniform float t,dawn,level,sunGain;
float h(vec2 p){vec3 x=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));x+=dot(x,x.yxz+19.19);return fract((x.x+x.y)*x.z);}
void main(){
 vec3 v=normalize(eye-P),n=normalize(N);
 float wet=.45+.35*sin(P.x*1.24+P.z*.71);
 vec3 c;
 if(kind==0){
   float layer=sin(14.*P.y+.42*sin(P.x*3.1)+.18*P.z);
   float mineral=.70+.18*h(floor(P.xy*17.+P.zy*3.))+.08*wet+.05*layer;
   vec3 slate=mix(vec3(.062,.049,.057),vec3(.139,.086,.052),dawn);
   c=slate*mineral*(.39+.51*max(n.y,0.)+.81*max(dot(n,SUN),0.));
   c+=sunCol*sunGain*.19*wet*pow(max(dot(n,normalize(v+SUN)),0.),28.);
 }else if(kind==1){
   vec3 waterN=normalize(vec3(.026*sin(P.z*8.-t*1.12)+.014*cos(P.x*11.+t),1.,.043*sin(P.x*3.12+t*.85)));
   float glancing=pow(1.-max(dot(waterN,v),0.),4.);
   c=mix(vec3(.014,.028,.050),skyLow*.43,glancing);
   c+=sunCol*(.08+.45*sunGain)*glancing*pow(max(dot(reflect(-v,waterN),SUN),0.),24.);
 }else if(kind==2){
   c=vec3(.019,.022,.024)+vec3(.11,.063,.029)*max(dot(n,SUN),0.)*(.22+sunGain);
 }else{
   // Layered olive crowns take cool skylight above and a warm edge from the same sunrise.
   vec2 leaf=P.xz*29.+P.yy*vec2(13.,21.);
   vec2 cell=floor(leaf), f=fract(leaf), blend=f*f*(3.-2.*f);
   float leaves=mix(mix(h(cell),h(cell+vec2(1.,0.)),blend.x),mix(h(cell+vec2(0.,1.)),h(cell+1.),blend.x),blend.y);
   float coverage=.13+.21*(1.-abs(dot(n,v)));
   if(leaves<coverage && fwidth(leaf.x)<1.3) discard;
   float scatter=.55+.55*leaves;
   c=(vec3(.012,.031,.030)+skyTop*.24*max(.1,n.y))*scatter;
   c+=vec3(.19,.17,.073)*(.13+.70*sunGain)*max(dot(n,SUN),0.)*scatter;
   c+=vec3(.023,.038,.044)*(.2+.8*leaves)*(.24+.76*abs(n.y));
   c+=sunCol*pow(max(dot(-v,SUN),0.),9.)*sunGain*.16*(.25+.75*abs(n.y));
 }
 float distanceToEye=length(eye-P);
 c=mix(c,skyLow*.32,1.-exp(-distanceToEye*.0045));
 color=vec4(c,distanceToEye);
}
"""


class Terraces:
    def __init__(self,stage):
        rng=np.random.default_rng(182)
        meshes=[]
        elevation=0.
        for row,(distance,height) in enumerate(BANKS):
            # The bank conceals a broken-joint dry limestone wall. Its face sits forward
            # of the earthen slope, so the terrain never cuts angular holes in the stones.
            courses=3 if row<2 else 4
            for course in range(courses):
                x=-106.-course*.28
                while x<106.:
                    right=x+rng.uniform(.37,.83)*(1.+.055*row)
                    low=height*course/courses
                    high=height*(course+1)/courses
                    front=[]; shoulder=[]; crown=[]
                    lean=rng.uniform(-.018,.025)
                    for at in (x+.008,right-.009):
                        z=boundary(at,distance)
                        ground=base_height(at,z)+elevation
                        face=z+.69-low*.12
                        front.append([at,ground+low-.012,face+.025])
                        shoulder.append([at,ground+high-.055,face-.015+lean])
                        crown.append([at,ground+high+.014,face-.087+lean])
                    meshes.append(kit.quad(front[0],front[1],shoulder[1],shoulder[0],0))
                    meshes.append(kit.quad(shoulder[0],shoulder[1],crown[1],crown[0],0))
                    if course==courses-1:
                        tops=np.asarray(crown)+[0.,-.035,-.80]
                        meshes.append(kit.quad(crown[0],crown[1],tops[1],tops[0],0))
                    x=right
            strip=[]
            for at in np.linspace(-104.,104.,420):
                z=boundary(at,distance)+.79
                h=base_height(at,z)+elevation+.042
                strip.append([[at,h,z],[at,h,z+.33+.08*math.cos(at*.41)]])
            meshes.append(kit.sheet(strip,1,facing=[0,500,0]))
            if row in (1,2,3):
                for centre in [-39.,-21.,-11.4,9.3,22.,41.,58.]:
                    for _ in range(rng.integers(1,4)):
                        x=centre+rng.normal(0,2.1)
                        z=boundary(x,distance)-rng.uniform(1.65,3.8)
                        root=np.array([x,base_height(x,z)+elevation+height,z])
                        self.olive(meshes,rng,root,rng.uniform(.68,1.24))
            elevation+=height
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        V,T=kit.join(meshes)
        self.drawables=stage.ctx.vertex_array(self.program,[(stage.ctx.buffer(V.tobytes()),'3f 3f 2f 1f','pos','nrm','uv','mat')],
                            index_buffer=stage.ctx.buffer(T.astype('i4').tobytes()))

    @staticmethod
    def olive(meshes,rng,base,scale):
        axis=np.array([.15,1.23,-.11])*scale
        crotch=base+axis
        meshes.append(kit.tube([base,base+axis*.48+[.11,0.,.02],crotch],[.14*scale,.109*scale,.075*scale],6,2))
        for b in range(5):
            ang=b*2.40+rng.uniform(-.3,.3)
            radial=np.array([math.cos(ang),0.,math.sin(ang)])
            limb=crotch+scale*(rng.uniform(.64,1.08)*radial+[0.,rng.uniform(.60,1.1),0.])
            shoulder=(limb+crotch)*.5+[0.,.23*scale,0.]
            meshes.append(kit.tube([crotch,shoulder,limb],[.069*scale,.043*scale,.021*scale],5,2))
            for _ in range(3):
                c=limb+scale*rng.normal(0.,[.35,.23,.32])
                latitude=np.linspace(-1.52,1.52,6)
                longitude=np.linspace(0,math.tau,12)
                rough=rng.uniform(.82,1.12,(6,11))
                rough=np.c_[rough,rough[:,0]]
                radius=.75*scale*np.cos(latitude[:,None])*rough
                P=np.stack([radius*np.cos(longitude),np.broadcast_to(.46*scale*np.sin(latitude[:,None]),radius.shape),radius*np.sin(longitude)],-1)
                V,T=kit.sheet(P+c,3)
                V[:,3:6]=P.reshape(-1,3)/np.maximum(np.linalg.norm(P.reshape(-1,3),axis=1,keepdims=True),1e-5)
                meshes.append((V,T))

    def draw(self,values,lens):
        kit.put(self.program,**(values | kit.lens_values(lens)))
        self.drawables.render()
