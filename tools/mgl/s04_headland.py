"""The wooded shore. Sedimentary shelves carry a grove and shelter the two figures."""
import math
from pathlib import Path

import numpy as np
import moderngl as gl
from PIL import Image

import kit

PROBE = """
uniform sampler2D morningProbe;
vec3 reflectedSky(vec3 direction, float roughness) {
    vec3 d = normalize(direction);
    vec2 uv = vec2(atan(d.z,d.x)/6.283185 + .14, acos(clamp(d.y,-1.,1.))/3.141593);
    vec3 encoded = textureLod(morningProbe,uv,roughness*6.).rgb;
    return exp2(encoded*5.044394)-1.;
}
"""
VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat; in vec4 place,dims;
uniform mat4 vp; uniform float mirror,t;
out vec3 w,n; out float material,variation;
void main() {
    float co=cos(place.w),si=sin(place.w);
    mat2 heading=mat2(co,si,-si,co);
    vec3 local=pos*dims.xyz;
    if(mat>1.5 && mat<3.5) local.x+=.012*dims.y*max(pos.y,0.)*sin(t*.33+place.x*.11+pos.y*2.);
    w=vec3(place.x,place.y,place.z)+vec3((heading*local.xz).x,local.y,(heading*local.xz).y);
    vec3 nn=nrm/dims.xyz;
    n=normalize(vec3((heading*nn.xz).x,nn.y,(heading*nn.xz).y));
    material=mat; variation=dims.w;
    gl_Position=vp*vec4(w.x,w.y*mirror,w.z,1.);
}
"""
FRAG = "#version 330\n" + PROBE + """
in vec3 w,n;in float material,variation;out vec4 o;
uniform vec3 realEye,MOON,SUN,sunCol;uniform float moonGain,dawn,sunGain,t;
uniform sampler2D cloudTex;
void main() {
    vec3 E=normalize(realEye-w), N=normalize(n); if(dot(E,N)<0.) N=-N;
    float dist=length(realEye-w);
    float h=texture(cloudTex,w.xz*.041+w.y*.062).r;
    float stria=.5+.5*sin(w.y*30.+w.z*1.3+w.x*.6+5.*h);
    vec3 coat;
    if(material<.5) { // fissile, wet slate with mineral seams and lichen on its upper beds
        float mineral=smoothstep(.77,.95,stria)*smoothstep(.38,.83,h);
        coat=mix(vec3(.065,.080,.10),vec3(.26,.30,.31),h)*(.62+.38*stria);
        coat+=mineral*vec3(.12,.095,.067);
        coat=mix(coat,vec3(.14,.19,.095),smoothstep(.49,.72,h)*smoothstep(.43,.76,N.y)*.66);
    } else if(material>3.5) {
        float moss=texture(cloudTex,w.xz*.017).r;
        coat=mix(vec3(.033,.044,.044),vec3(.12,.15,.11),h*.48+moss*.43);
    } else if(material<1.5) {
        float scar=texture(cloudTex,vec2(w.x*.6+w.z*.4,w.y*1.3)).g;
        coat=mix(vec3(.038,.043,.042),vec3(.31,.27,.207),smoothstep(.30,.65,scar));
    } else {
        coat=mix(vec3(.014,.032,.038),vec3(.068,.105,.093),h*.58+.20*variation);
    }
    vec3 back=normalize(mix(MOON,SUN,dawn));
    float wrap=max(.0,(dot(N,back)+.32)/1.32);
    float rim=pow(1.-max(0.,dot(N,E)),3.);
    vec3 c=coat*(vec3(.14,.25,.37)+vec3(.46,.64,.95)*moonGain*wrap+sunCol*dawn*(.57+2.4*wrap));
    float skyBand=.13+.87*clamp(N.y*.78+.4,0.,1.);
    if(material<1.5) {
        vec3 R=reflect(-E,N);
        float fine=texture(cloudTex,w.xz*1.1+w.y*.68).r;
        float cracks=texture(cloudTex,w.xz*.74+w.y*2.).g;
        vec2 slope=vec2(dFdx(fine),dFdy(fine));
        vec3 rockNormal=normalize(N+vec3(slope.x,0.,slope.y)*2.);
        R=reflect(-E,rockNormal);
        vec3 env=reflectedSky(R,.38+.36*h);
        c*=.87+.22*fine+.10*cracks;
        vec3 tint=mix(vec3(.22,.42,.69),vec3(.96,.79,.58),dawn);
        c+=tint*env*(.038+.21*rim)*(.19+.70*skyBand);
        c+=vec3(.50,.68,.95)*moonGain*pow(max(dot(N,normalize(E+MOON)),0.),63.)*.16;
    } else if(material<3.5) c+=rim*(.022+.032*dawn)*vec3(.26,.49,.49);
    // The nearest headland is dark against the silver foothills, each farther
    // belt loses detail into a thin blue veil, with amber light at sunrise.
    float fog=1.-exp(-dist*(.0018+.0008*dawn));
    c=mix(c,mix(vec3(.026,.04,.090),vec3(.13,.18,.218),dawn),fog);
    o=vec4(clamp(c,0.,18.),dist);
}
"""

def merge(parts):
    vertices,faces=[],[]
    base=0
    for v,triangles in parts:
        vertices.append(v);faces.append(triangles+base);base+=len(v)
    return np.concatenate(vertices),np.concatenate(faces)

def rock(seed):
    rng=np.random.default_rng(seed)
    az=np.linspace(0,2*math.pi,29)
    rays=1.+.083*np.sin(3*az+rng.uniform(0,6))+.074*np.cos(5*az+.6)+.043*np.cos(8*az+1.9)
    rows=[]
    for ht,rad in ((-.38,.64),(-.18,1.),(-.04,.98),(.027,1.02),(.096,.92),(.15,.87),(.28,.61),(.32,.028)):
        offset=ht*.22
        r=rad*rays
        xx=r*np.cos(az)+offset
        zz=r*np.sin(az)
        yy=ht+.039*r*np.cos(az*3.+.4)+.062*xx
        rows.append(np.stack([xx,yy,zz],-1))
    return kit.sheet(np.array(rows))

def branch(a,b,r0,r1,mat,edges=7):
    axis=b-a; axis/=np.linalg.norm(axis)
    side=np.cross(axis,[0.,0.,1.])
    side/=max(np.linalg.norm(side),1e-6)
    other=np.cross(axis,side)
    ang=np.linspace(0,2*math.pi,edges+1)
    circle=np.cos(ang)[:,None]*side+np.sin(ang)[:,None]*other
    return kit.sheet(np.stack([a+circle*r0,b+circle*r1]),mat=mat)

def conifer(seed):
    rng=np.random.default_rng(seed)
    trunk=branch(np.array([0.,0.,0.]),np.array([.018,1.,0.]),.026,.004,1)
    parts=[trunk]
    for level in range(11):
        u=(level+.4)/11
        altitude=.098+.86*u
        count=6 if level<7 else 5
        for j in range(count):
            az=2*math.pi*j/count+level*2.41+rng.uniform(-.16,.16)
            forward=np.array([math.cos(az),0.,math.sin(az)])
            side=np.array([-math.sin(az),0.,math.cos(az)])
            length=(.29*(1.-u)**.73+.014)*rng.uniform(.85,1.13)
            origin=np.array([0.,altitude,0.])+forward*.009
            for scale,offset in ((1.,0.),(.68,-.30),(.65,.30)):
                axis=forward+offset*side
                # A drooping spray has a descending keel and two scalloped wings.
                rows=[]
                for q in np.linspace(0,1,9):
                    s=q*scale
                    w=(.36*math.sin(math.pi*q)**.71+.008)*length*scale*(.74+.26*math.cos(q*math.pi*8))
                    c=origin+axis*s*length
                    c[1]+=(.16*q-.53*q*q)*length*scale
                    mid=c+[0,.14*length*(1.-q),0]
                    rows.append(np.stack([c-side*w,mid,c+side*w]))
                parts.append(kit.sheet(np.array(rows),mat=2))
    return merge(parts)

class Headland:
    def __init__(self,stage):
        rgb=Image.open(Path(__file__).with_name('data')/'s04'/'spruit-light.png').convert('RGB')
        self.probe=stage.ctx.texture(rgb.size,3,rgb.tobytes())
        self.probe.build_mipmaps()
        self.probe.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        self.probe.repeat_y=False
        self.prog=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        rng=np.random.default_rng(72)
        # Three landforms, each with its own aspect and weathered surface. The first
        # is the continuing rock shelf under the pair, rising towards the left bank.
        stones=[[],[],[]];woods=[[],[],[]]
        def add(items,x,y,z,heading,sx,sy,sz):
            items[int(rng.integers(3))].append([x,y,z,heading,sx,sy,sz,rng.random()])
        add(stones,-16.265,-.244,-59.19,-.09,1.58,1.04,.86)
        for i in range(37):
            u=i/36.
            x=-16.36-51.*u; z=-59.24+32.*u+2.6*np.sin(3.*u)
            wide=.66+3.*u
            add(stones,x,-.29+min(.41,u),z,-.42+.22*np.sin(i*.81),1.28+wide,.98+2.5*u,wide*(.8+.25*np.sin(i*.9)))
            if i>2:
                add(stones,x+rng.normal(0,.45),-.08,z+wide*.79+rng.uniform(.05,.61),rng.uniform(-.35,.35),.30+.46*u,.35+.52*u,.34+.42*u)
            if i>7 and i%2==0:
                height=rng.uniform(2.7,5.8)*(1+.43*u)
                add(woods,x, .2+.5*u,z-0.92,rng.uniform(0,6),height,height,height)
        # A continuous valley floor connects the wooded shoreline to the far
        # mountains. Trees grow in groves at different advances from the water.
        def coast(a):
            angle=(a+.18+np.pi)%(2*np.pi)-np.pi
            return 133+23*np.sin(3*a+.5)+14*np.sin(7*a+1.2)+8*np.cos(11*a)+79*np.exp(-(angle/.39)**2)
        def bank_height(a,d):
            climb=(1.-np.exp(-np.maximum(d,0)/12.))
            foothills=3.8+1.8*np.cos(5*a+d*.023)+1.28*np.sin(12*a+d*.041)
            return -.44+climb*(foothills+np.maximum(0.,d-8)*.063)*(1.+.38*np.sin(a*9+d*.025))
        ang=np.linspace(0,2*np.pi,417)
        offsets=np.array([-2.,0.,2.,4.,7.,11.,17.,26.,38.,55.,76.,105.,150.,205.,290.,400.,540.])
        aa,dd=np.meshgrid(ang,offsets,indexing='ij')
        rr=coast(aa)+dd
        bank=np.stack([rr*np.sin(aa),bank_height(aa,dd),-70.-rr*np.cos(aa)],-1)
        mesh=stage.mesh(self.prog,kit.sheet(bank,mat=4,facing=(0,1e5,0)),
                        (np.array([[0,0,0,0,1,1,1,0]],'f4'),'4f 4f','place','dims'))
        self.bank=mesh
        self.batches=[]
        for j in range(67):
            axis=rng.uniform(-np.pi,np.pi)
            advance=rng.uniform(4.,37.)
            count=int(rng.integers(5,12))
            for _ in range(count):
                angle=axis+rng.normal(0,.043)
                offset=max(1.,advance+rng.normal(0,6.7))
                rr=coast(angle)+offset
                xx,zz=rr*np.sin(angle),-70.-rr*np.cos(angle)
                h=rng.uniform(3.4,10.5)*(.78+.22*np.cos(axis*4))
                spread=h*rng.uniform(.77,1.24)
                add(woods,xx,bank_height(angle,offset)-.25,zz,rng.uniform(0,6),spread,h,spread)
        for i in range(3):
            for geo,rows in ((rock(20+i),stones[i]),(conifer(203+i),woods[i])):
                records=np.asarray(rows,'f4')
                vertices,indices=geo
                ctx=stage.ctx
                instances=ctx.buffer(reserve=records.nbytes,dynamic=True)
                mesh=ctx.vertex_array(self.prog,[
                    (ctx.buffer(np.ascontiguousarray(vertices,'f4').tobytes()),
                     '3f 3f 2f 1f','pos','nrm','st','mat'),
                    (instances,'4f 4f/i','place','dims')],
                    index_buffer=ctx.buffer(np.ascontiguousarray(indices,'i4').tobytes()),
                    skip_errors=True)
                # Conservative spheres enclose the entire bough or rock. A mixed
                # stand around the whole lake normally has only a few in the lens.
                radii=records[:,4:7].max(axis=1)*1.55
                self.batches.append((mesh,instances,records,radii))

    def draw(self,values,lens_values):
        self.probe.use(8)
        kit.put(self.prog,**values,**lens_values)
        self.bank.render(instances=1)
        vp=np.frombuffer(lens_values['vp'],'f4').reshape(4,4).T
        planes=np.array([vp[3]+sign*vp[i] for i in (0,1,2) for sign in (-1,1)])
        planes/=np.maximum(np.linalg.norm(planes[:,:3],axis=1),1e-8)[:,None]
        planes[:,1]*=lens_values['mirror']
        for mesh,buffer,records,radii in self.batches:
            visible=np.all(records[:,:3]@planes[:,:3].T+planes[:,3]>=-radii[:,None],axis=1)
            shown=records[visible]
            if len(shown):
                buffer.write(shown.tobytes())
                mesh.render(instances=len(shown))
