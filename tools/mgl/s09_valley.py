"""A true depth-buffered river valley beyond the aperture. Coordinates are metres on the stage."""
from pathlib import Path
from PIL import Image
import numpy as np
import moderngl as gl
import kit

def noise(x,z,scale):
    x,z=x*scale,z*scale
    ix,iz=np.floor(x),np.floor(z);u,v=x-ix,z-iz
    u=u*u*(3-2*u);v=v*v*(3-2*v)
    def h(i,j):
        a=np.sin(i*127.19+j*311.73)*43758.546
        return a-np.floor(a)
    return (h(ix,iz)*(1-u)+h(ix+1,iz)*u)*(1-v)+(h(ix,iz+1)*(1-u)+h(ix+1,iz+1)*u)*v

def channel(z):
    return .54*np.sin(z*.22+.31)+.020*(-z)+1.63*np.sin(z*.081+1.1)

def height(x,z):
    dist=np.abs(x-channel(z))
    shore=np.clip((dist-1.45)/3.4,0.,1.); shore=shore*shore*(3-2*shore)
    flank=np.clip((dist-2.4)/9.8,0.,1.);flank=flank*flank*(3-2*flank)
    mass=(2.4+5.2*noise(x+12,z+22,.061)+1.55*noise(x-7,z,.23))
    strata=(1.-abs(noise(x+.49*z,z,.37)*2.-1.))*.53
    return -.39+shore*(.34+.64*noise(x,z,.34))+flank*(mass+strata)

SURFACE_V="""#version 330
in vec3 p,n;
uniform mat4 vp;
out vec3 W,N;
void main(){W=p;N=n;gl_Position=vp*vec4(p,1.);}
"""
SURFACE_F="""#version 330
in vec3 W,N;out vec4 o;uniform vec3 eye,fw;uniform float t,route;uniform sampler2D granite,relief,skyMap;
float river(float z){return .54*sin(z*.22+.31)+.020*(-z)+1.63*sin(z*.081+1.1);}
float hash(vec2 p){return fract(sin(dot(p,vec2(17.13,113.91)))*43758.5);}
float noise(vec2 p){vec2 i=floor(p),a=fract(p);a=a*a*(3.-2.*a);
return mix(mix(hash(i),hash(i+vec2(1,0)),a.x),mix(hash(i+vec2(0,1)),hash(i+1.),a.x),a.y);}
void main(){
    float band=abs(W.x-river(W.z)); vec3 v=normalize(eye-W);
    float moss=noise(W.xz*1.35)*.57+noise(W.xz*4.95)*.27+noise(W.xz*.32)*.16;
    vec3 n=normalize(N);if(n.y<0.)n=-n;
    vec2 geo=W.xz*.33+vec2(W.y*.21,-W.y*.38);
    vec3 sampleRock=pow(texture(granite,geo).rgb,vec3(2.15));
    vec3 normDetail=texture(relief,geo).xyz*2.-1.;
    n=normalize(n+vec3(normDetail.x,.0,normDetail.y)*.35);
    vec3 keyDir=normalize(vec3(-.43,.28,-.86));
    float direct=max(0.,dot(n,keyDir)),sky=max(.0,n.y);
    float crack=pow(abs(sin(W.y*9.3+W.x*.58+2.9*noise(W.xz*.85))),.52);
    float minerals=.62+.33*moss+.14*crack;
    vec3 stone=mix(vec3(.036,.045,.062),vec3(.186,.162,.157),moss)*minerals;
    vec3 mossland=mix(vec3(.015,.049,.039),vec3(.125,.126,.072),moss);
    float grass=smoothstep(.63,.94,sky)*smoothstep(.39,.63,moss+.14);
    vec3 base=mix(stone,mossland,grass);
    float filmed=dot(sampleRock,vec3(.2126,.7152,.0722));
    base*=.42+3.8*filmed;
    base+=sampleRock*vec3(.063,.073,.095);
    vec3 col=base*(vec3(.23,.37,.53)*(sky*.62+.24)+vec3(1.68,.88,.48)*direct);
    col+=vec3(.087,.073,.088)*pow(1.-abs(dot(n,v)),3.);
    float littoral=1.-smoothstep(1.42,2.05,band);
    // River facets reflect the coloured sky and the silhouettes of their own banks.
    vec2 p=W.xz*.73;
    float chop=noise(p*vec2(2.7,16.)+vec2(.06*t,-.20*t));
    float small=noise(p*vec2(3.4,43.)+vec2(-.08*t,.14*t));
    vec3 wn=normalize(vec3((chop-.5)*.20,1.,(small-.5)*.098+(chop-.5)*.145));
    vec3 refl=reflect(-v,wn);
    float bank=abs(refl.x)*(.56+.11*noise(vec2(W.z*.31,refl.x*7.)));
    float skyReflection=smoothstep(bank-.07,bank+.14,refl.y);
    vec3 water=mix(vec3(.010,.041,.052),vec3(.116,.144,.175),skyReflection);
    float fresnel=.16+.84*pow(1.-max(dot(wn,v),0.),3.);
    float glint=pow(max(dot(refl,keyDir),0.),78.);
    vec2 suv=vec2(fract(.89+atan(refl.x,-refl.z)*.159155),.386-asin(clamp(max(0.,refl.y)*.78,0.,.99))*.263);
    vec3 clouds=pow(texture(skyMap,suv).rgb,vec3(2.2));
    water+=clouds*vec3(.11,.115,.16)*skyReflection;
    water=mix(vec3(.004,.032,.040),water,fresnel)+vec3(.65,.37,.16)*glint;
    float wake=exp(-abs(W.x-river(W.z)-.19)*4.)*exp(-abs(W.z-route)*.67);
    water+=vec3(.46,.137,.065)*wake*chop;
    col=mix(col,water,littoral);
    float z=max(.05,dot(W-eye,fw)),fog=1.-exp(-.022*z);
    col=mix(col,vec3(.129,.133,.177),fog*.87);
    o=vec4(col,z);
}
"""
SKY="""#version 330
in vec2 uv;out vec4 o;uniform vec3 fw,rt,up;uniform float tanfov,aspect,t;uniform sampler2D skyMap;
float h(vec2 p){return fract(sin(dot(p,vec2(125.7,18.97)))*43837.21);}
float n(vec2 p){vec2 i=floor(p),a=fract(p);a=a*a*(3.-2.*a);return mix(mix(h(i),h(i+vec2(1,0)),a.x),mix(h(i+vec2(0,1)),h(i+1.),a.x),a.y);}
void main(){vec3 d=normalize(fw+rt*(uv.x*2.-1.)*aspect*tanfov+up*(uv.y*2.-1.)*tanfov);
float horizon=exp(-abs(d.y-.023)*4.);
vec3 light=normalize(vec3(-.39,.125,-.93));float s=length(d-light);
vec2 p=d.xz/(max(.025,d.y+.135))*1.2+vec2(t*.0008,0);
float veil=(.60*n(p*1.4)+.28*n(p*3.6)+.12*n(p*9.7));
float cloud=smoothstep(.36,.72,veil)*smoothstep(-.06,.2,d.y);
vec3 c=mix(vec3(.012,.023,.067),vec3(.186,.150,.190),horizon);
c+=vec3(.47,.19,.079)*exp(-s*4.2)*(1.-cloud*.42);
c=mix(c,vec3(.112,.115,.167)+vec3(.36,.17,.081)*exp(-s*3.2),cloud*.68);
c+=vec3(.84,.52,.24)*exp(-s*15.)*.39+vec3(3.,2.2,1.1)*(1.-smoothstep(.016,.022,s));
vec2 suv=vec2(fract(.89+atan(d.x,-d.z)*.159155),.386-asin(clamp(max(0.,d.y)*.78,0.,.998))*.263);
vec3 photo=pow(texture(skyMap,suv).rgb,vec3(2.2));
float warmth=exp(-s*2.7);
photo*=mix(vec3(.215,.208,.28),vec3(.60,.38,.27),warmth);
c=mix(c,photo,.66)+vec3(.090,.032,.012)*exp(-s*9.);
o=vec4(c,170.);}
"""
LEAF_V="""#version 330
in vec3 shape;in vec4 pos;in vec2 bend;
uniform mat4 vp;uniform float t,route;out vec3 W;out vec3 ink;
void main(){
    vec3 p=shape;float opened=.46+.54*smoothstep(-2.,2.,pos.z-route);
    float a=bend.x+.045*sin(t*.52+pos.x*3.);
    p.xz=mat2(cos(a),sin(a),-sin(a),cos(a))*p.xz;
    p*=pos.w; p.xz*=opened; W=pos.xyz+p;
    float gilded=clamp(shape.y*.7+.26*bend.y,0.,1.);
    ink=mix(vec3(.010,.034,.028),vec3(.16,.15,.061),gilded);
    ink+=vec3(.21,.095,.04)*exp(-abs(pos.z-route)*.5)*(.3+.7*gilded);
    gl_Position=vp*vec4(W,1.);}
"""
LEAF_F="""#version 330
in vec3 W,ink;out vec4 o;uniform vec3 eye,fw;
void main(){float z=max(.05,dot(W-eye,fw));o=vec4(mix(ink,vec3(.26,.225,.232),1.-exp(-.017*z)),z);}
"""

FOREST_V="""#version 330
in vec3 p,n;in vec4 root;in vec2 seed;uniform mat4 vp;
uniform float route,t;out vec3 W,N;out float crown;
void main(){
float a=seed.x;mat2 turn=mat2(cos(a),sin(a),-sin(a),cos(a));
vec3 q=p;q.xz=turn*q.xz; q.x+=q.y*.055*sin(seed.x+t*.24);
W=root.xyz+q*root.w;N=n;N.xz=turn*N.xz;
crown=seed.y+.12*sin(p.y*13.87+a);gl_Position=vp*vec4(W,1.);}
"""
FOREST_F="""#version 330
in vec3 W,N;in float crown;out vec4 o;uniform vec3 eye,fw;uniform float route;
void main(){
vec3 n=normalize(N),v=normalize(eye-W);
float key=max(dot(n,normalize(vec3(-.5,.48,-.73))),0.);
vec3 leaf=mix(vec3(.011,.030,.031),vec3(.079,.113,.065),crown);
vec3 c=leaf*(vec3(.32,.42,.66)+key*vec3(1.65,1.04,.53));
c+=vec3(.107,.075,.056)*pow(1.-abs(dot(n,v)),3.)*(.42+key);
c+=vec3(.041,.024,.008)*exp(-abs(W.z-route)*.83)*max(0.,n.y);
float z=max(.05,dot(W-eye,fw));o=vec4(mix(c,vec3(.124,.13,.178),1.-exp(-.020*z)),z);}
"""

def forest(ctx,rng):
    # A silver olive: one old trunk, five branches, and open fans of small leaves.
    # Plant instances share the topology; orientation and crown colour vary by bank.
    verts=[];faces=[]
    def branch(start,end,radius):
        start,end=np.array(start),np.array(end)
        d=kit.unit(end-start);u=kit.unit(np.cross(d,[0.,0.,1.]));v=np.cross(d,u)
        angles=np.linspace(0,2*np.pi,8)
        ring=np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*v
        xyz=np.stack((start+ring*radius,end+ring*radius*.34))
        surface,idx=kit._grid(xyz,np.zeros((*xyz.shape[:2],2)),0,wrap=True)
        faces.append(idx+sum(map(len,verts)));verts.append(surface[:,:6])
    branch([0,0,0],[.035,.66,.026],.052)
    for j in range(6):
        ang=2.4*j;tip=np.array([np.sin(ang)*.31,.77+.10*np.cos(1.9*j),np.cos(ang)*.28])
        branch([.018,.32,.012],tip,.028)
        for _ in range(17):
            spray=tip+rng.normal(0,[.077,.095,.076])
            for k in range(3):
                along=kit.unit(rng.normal([.03,.22,.16],[.76,.42,.76]))*rng.uniform(.045,.128)
                side=kit.unit(np.cross(along,[.1,1.,.1]))*.028
                start=spray+rng.normal(0,.028,3)
                xyz=np.array([start,start+along*.45+side,start+along,start+along*.45-side])
                n=kit.unit(np.cross(side,along));n=n if n[1]>0 else -n
                ids=sum(map(len,verts));faces.append(np.array([[ids,ids+1,ids+2],[ids,ids+2,ids+3]]))
                verts.append(np.column_stack((xyz,np.tile(n,(4,1)))))
    count=960;z=rng.uniform(-81,1,count)
    x=channel(z)+rng.choice([-1,1],count)*(2.83+rng.exponential(5.3,count))
    scale=rng.uniform(.29,1.14,count)
    inst=np.column_stack((x,height(x,z)-.055,z,scale,rng.uniform(0,6.28,count),rng.uniform(.1,.93,count))).astype("f4")
    prog=ctx.program(vertex_shader=FOREST_V,fragment_shader=FOREST_F)
    tree_instances=ctx.buffer(inst.tobytes(),dynamic=True)
    vao=ctx.vertex_array(prog,[(ctx.buffer(np.concatenate(verts).astype("f4").tobytes()),"3f 3f","p","n"),
        (tree_instances,"4f 2f/i","root","seed")],ctx.buffer(np.concatenate(faces).astype("i4").tobytes()))
    return prog,vao,tree_instances,inst

class Valley:
    def __init__(self,stage):
        c=stage.ctx; self.sky=stage.screen(SKY)
        root=Path(__file__).resolve().parents[2]/"assets/s09-flight"
        self.textures=[]
        for file in ("rocky_terrain_02_diff_1k.jpg","rocky_terrain_02_nor_gl_1k.jpg","blouberg_sunrise_sky.jpg"):
            with Image.open(root/file) as im:
                rgb=im.convert("RGB")
                tex=c.texture(rgb.size,3,rgb.tobytes());tex.build_mipmaps()
                self.textures.append(tex)
        self.p=c.program(vertex_shader=SURFACE_V,fragment_shader=SURFACE_F)
        xx,zz=np.meshgrid(np.linspace(-35,35,231),np.linspace(-92,2,362))
        yy=height(xx,zz); dz,dx=np.gradient(yy,zz[:,0],xx[0,:])
        xyz=np.stack((xx,yy,zz,-dx,np.ones_like(dx),-dz),axis=-1).astype('f4')
        i,j=np.meshgrid(np.arange(zz.shape[0]-1),np.arange(xx.shape[1]-1),indexing='ij')
        v=i*xx.shape[1]+j; w=xx.shape[1]
        idx=np.stack((v,v+w,v+1,v+1,v+w,v+w+1),axis=-1).astype('i4').ravel()
        self.surface=c.vertex_array(self.p,[(c.buffer(xyz.tobytes()),'3f 3f','p','n')],c.buffer(idx.tobytes()))
        self.leaves=c.program(vertex_shader=LEAF_V,fragment_shader=LEAF_F)
        # Folded blades cluster around the channel, catching the heart's wave in order.
        rng=np.random.default_rng(15974); count=18000
        z=rng.uniform(-76,0,count); x=channel(z)+rng.choice([-1,1],count)*(1.65+rng.exponential(3.4,count))
        instances=np.column_stack((x,height(x,z)-.035,z,rng.uniform(.05,.29,count),rng.uniform(0,6.28,count),rng.random(count))).astype('f4')
        blade=np.array([[0,0,0],[.13,.65,.31],[0,.58,.38],
                        [0,0,0],[0,.58,.38],[-.13,.66,.30],
                        [0,.58,.38],[.13,.65,.31],[0,1.3,.56],
                        [-.13,.66,.30],[0,.58,.38],[0,1.3,.56]],'f4')
        self.reeds=c.vertex_array(self.leaves,[(c.buffer(blade.tobytes()),'3f','shape'),
                            (c.buffer(instances.tobytes()),'4f 2f/i','pos','bend')])
        self.count=count
        self.canopy,self.woods,self.tree_buffer,self.trees=forest(c,rng)

    def draw(self,stage,lens,fb,t,route):
        c=stage.ctx; values=kit.lens_values(lens)
        fb.use();fb.clear(0,0,0,1,depth=1)
        c.disable(gl.DEPTH_TEST|gl.BLEND|gl.CULL_FACE)
        for i,tex in enumerate(self.textures):
            tex.use(6+i)
        stage.run(self.sky,fb,t=t,skyMap=8,**values);c.enable(gl.DEPTH_TEST)
        kit.put(self.p,t=t,route=route,granite=6,relief=7,skyMap=8,**values);self.surface.render()
        kit.put(self.leaves,t=t,route=route,**values);self.reeds.render(instances=self.count)
        delta=self.trees[:,:3]-lens.pos
        depth=delta@lens.f
        visible=(depth>-.4)&(depth<68)&(abs(delta@lens.r)<depth*lens.tan*lens.aspect+1)&(abs(delta@lens.u)<depth*lens.tan+1)
        stand=self.trees[visible]
        if len(stand):
            self.tree_buffer.write(stand.tobytes())
            kit.put(self.canopy,t=t,route=route,**values);self.woods.render(instances=len(stand))
