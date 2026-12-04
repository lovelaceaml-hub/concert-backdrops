"""First Light: a flock of folded paper cranes climbs a canyon of blue mist. On the cue the
leader breaks through the cloud tops into the first sun; one after another the cranes cross
into the light and their paper turns from grey-blue to glowing gold over a sea of cloud.

The cranes are real folded shapes (flat facets, creases, thin paper the sun shines through),
each flying its own path. The cloud is a real volume the picture is marched through: its
own shadows, bright rims toward the sun, and the same mist between the lens and each crane.
"""
import math
import numpy as np
import moderngl as gl
import kit

# ------------------------------------------------------------------ the folded crane
# x forward, y up, z to the right. Wingspan about 1.3 before sizing.

def crane():
    V = {
        "Bp": (0.00, 0.13, 0.0), "Bf": (0.20, -0.02, 0.0), "Br": (-0.20, -0.02, 0.0), "Bk": (0.00, -0.09, 0.0),
        "Nb1": (0.13, 0.03, 0.0), "Nb2": (0.19, -0.035, 0.0), "Nt": (0.50, 0.36, 0.0), "Nf": (0.452, 0.312, 0.0),
        "H": (0.59, 0.232, 0.0),
        "Tb1": (-0.13, 0.03, 0.0), "Tb2": (-0.19, -0.035, 0.0), "Tt": (-0.53, 0.41, 0.0),
    }
    tris = []   # (a, b, c, part, layers, span weights)
    def add(a, b, c, part, layers, w=(0, 0, 0)):
        tris.append((np.array(a, "f8"), np.array(b, "f8"), np.array(c, "f8"), part, layers, w))
    for s in (1, -1):
        S = (0.0, 0.0, s * 0.07)
        add(V["Bp"], V["Bf"], S, 0, 4); add(V["Bp"], S, V["Br"], 0, 4)
        add(V["Bk"], S, V["Bf"], 0, 4); add(V["Bk"], V["Br"], S, 0, 4)
        Ns = (0.30, 0.135, s * 0.022); Hs = (0.505, 0.298, s * 0.016); Ts = (-0.31, 0.155, s * 0.022)
        add(V["Nb1"], V["Nt"], Ns, 1, 2); add(V["Nb2"], Ns, V["Nt"], 1, 2)
        add(V["Nt"], V["H"], Hs, 1, 2); add(V["Nf"], Hs, V["H"], 1, 2)
        add(V["Tb1"], Ts, V["Tt"], 1, 2); add(V["Tb2"], V["Tt"], Ts, 1, 2)
        Wf = (0.165, 0.02, s * 0.05); Wr = (-0.155, 0.02, s * 0.05); Wm = (0.0, 0.065, s * 0.03)
        Wt = (0.035, 0.03, s * 0.66); Wl = (0.158, 0.035, s * 0.30); Wb = (-0.115, 0.025, s * 0.34)
        add(Wm, Wf, Wl, 2, 2, (0, 0, .47)); add(Wm, Wl, Wt, 2, 1, (0, .47, 1))
        add(Wm, Wt, Wb, 2, 1, (0, 1, .5)); add(Wm, Wb, Wr, 2, 2, (0, .5, 0))
    rows = []
    bary = ((1, 0), (0, 1), (0, 0))
    for a, b, c, part, layers, w in tris:
        side = 1.0 if (a[2] + b[2] + c[2]) > 0 else -1.0
        for p, wt, bc in zip((a, b, c), w, bary):
            rows.append((*p, wt, side, layers, *bc, part))
    Vt = np.array(rows, "f4")
    return Vt, np.arange(len(Vt), dtype="i4").reshape(-1, 3)

# ------------------------------------------------------------------ flight (the same sums in Python and in the shader)

def path_y(x, f):
    tt = x / f["speed"]
    return f["start_height"] + f["rise"] * kit.smooth(f["rise_from"], f["rise_to"], tt) + f["climb"] * tt

def leader(t, f):
    """Where the leading crane is at time t."""
    seed, wander = 0.37, f["leader_wander"]
    x = f["speed"] * t
    p = np.array([x, path_y(x, f), 0.0])
    p += wander * np.array([0.9 * math.sin(t * 0.31 + seed * 6.283), 0.55 * math.sin(t * 0.43 + seed * 9.1),
                            1.6 * math.sin(t * 0.27 + seed * 4.7) + 0.7 * math.sin(t * 0.61 + seed * 2.3)])
    return p

COMMON = kit.NOISE + """
uniform sampler3D noiseTex; uniform sampler2D heightTex;
uniform float t, speed, startHeight, rise, riseFrom, riseTo, climb, mist, thick, sunGain;
uniform vec3 SUN, sunCol, skyTop, skyLow, shadeCol; uniform vec4 gaps[4];

// a smooth read of the noise block (no creases where its cells meet)
vec4 soft3(vec3 q){q=q*96.+.5; vec3 i=floor(q),f=fract(q); f=f*f*(3.-2.*f); return textureLod(noiseTex,(i+f-.5)/96.,0.);}
float pathY(float x){float tt=x/speed; return startHeight+rise*smoothstep(riseFrom,riseTo,tt)+climb*tt;}
// height of the cloud tops: a valley along the flight, billows and a few towers to the sides
float deck(vec2 xz){
 vec4 h=textureLod(heightTex,xz/460.,0.);
 float side=smoothstep(7.,26.,abs(xz.y));
 return -2.+(6.5*h.r*h.r+17.*pow(h.g,4.))*mix(.22,1.,side);
}
// how much cloud is at a point (0 none). mode 0: quick, for shadows; 1: with the mist; 2: with the small wisps too
float cloud(vec3 p,int mode){
 float below=deck(p.xz)-p.y;
 if(below<-5.5) return 0.;
 float n=soft3(p*vec3(1.,1.7,1.)/41.+vec3(t*.004,0.,t*.002)).r;
 float d=below/4.5+(n-.5)*2.3;
 // the canyon the flock flies along, its walls billowing in and out
 vec2 q=vec2(p.z/11.,(p.y-pathY(p.x)-1.)/7.);
 float lq=length(q);
 float open=1.,haze=0.;
 if(lq<2.2){
  float wall=soft3(p*vec3(1.,1.4,1.)/67.+.37).r;
  float r=lq+(n-.5)*.45+(wall-.5)*.9;
  open=smoothstep(.72,1.22,r);
  if(mode>0&&r<1.35){
   float wisp=textureLod(noiseTex,p*vec3(.6,1.5,1.)/15.+vec3(0.,t*.006,.2),0.).g;
   haze=mist*(1.-smoothstep(.5,1.35,r))*smoothstep(-1.,2.5,below)*(.15+2.6*wisp*wisp*wisp);
  }
 }
 if(d<=0.||open<=0.) return haze;
 // gaps in the sunward wall: the first sun comes through them as shafts across the canyon
 if(p.z>1.5&&p.z<90.&&p.y<14.){
  for(int k=0;k<4;k++){
   vec3 rel=p-vec3(gaps[k].x,pathY(gaps[k].x)+gaps[k].y,0.); float al=dot(rel,SUN);
   if(al>0.) open*=smoothstep(gaps[k].z*.55,gaps[k].z*1.2,length(rel-SUN*al)+(n-.5)*1.6);
  }
 }
 if(mode==2){   // billows on billows at the edges
  float e=soft3(p/9.7+vec3(0.,t*.008,0.)).g;
  float e2=textureLod(noiseTex,p/3.1+vec3(t*.01,0.,0.),0.).g;
  float e3=textureLod(noiseTex,p/1.07,0.).g;
  d-=((1.-e)*.9+(1.-e2)*.40+(1.-e3)*.16)*(1.-smoothstep(0.,1.6,d));
 }
 return max(clamp(d,0.,1.)*open*smoothstep(-26.,-16.,p.y),haze);
}
float hg(float c,float g){float g2=g*g; return (1.-g2)/pow(1.+g2-2.*g*c,1.5)*.0796;}
// how much sun reaches a point through the cloud
float sunReach(vec3 p){
 float s=cloud(p+SUN*3.,0)*3.5+cloud(p+SUN*11.,0)*10.+cloud(p+SUN*34.,0)*30.;
 if(s<4.) s+=cloud(p+SUN*80.,0)*40.;
 return exp(-s*thick*.9);
}
vec3 sky(vec3 r){
 float h=max(r.y,0.); float toSun=max(dot(r,SUN),0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.42));
 c=mix(c,sunCol*vec3(1.05,.62,.36),exp(-h*7.)*(.25+.75*pow(toSun,3.))*.85);
 c+=sunCol*vec3(1.,.72,.42)*(pow(toSun,18.)*.55+pow(toSun,160.)*1.6);
 c+=sunCol*smoothstep(.99985,.99996,toSun)*14.;                  // the sun's disc
 // high streaks of cloud catching the light from below
 if(r.y>.015){vec2 q=r.xz/r.y*.9; float f=fbm2(q*vec2(.55,1.7)+vec2(t*.01,3.));
  float streak=smoothstep(.5,.85,f)*smoothstep(.015,.12,r.y);
  c=mix(c,mix(vec3(.95,.55,.50),sunCol*vec3(1.25,.85,.55),pow(toSun,2.))*.9,streak*.6);}
 return c;
}
// light inside the cloud at a point, seen along `ray`; `dense` says it is cloud, not thin mist
vec3 cloudGlow(vec3 p,vec3 ray,float reach,bool dense){
 float c=dot(ray,SUN);
 float phase=mix(hg(c,.55),hg(c,-.2),.35)*4.+.25;
 float up=smoothstep(-9.,3.,p.y-deck(p.xz));
 float open=1.;
 if(dense) open=exp(-(cloud(p+vec3(0.,5.,0.),0)*7.5)*thick*.7);   // open sky above: deeper in is darker
 vec3 amb=mix(shadeCol*.30,mix(shadeCol,skyTop*1.5+vec3(.05),.5),up*open)*(.55+.45*open);
 return sunCol*sunGain*reach*phase+amb;
}
"""

SKY_FRAG = "#version 330\n" + COMMON + """
// The sky and the cloud volume, marched from the lens. Colour out, with the cloud's distance in alpha.
in vec2 uv; out vec4 o; uniform vec3 eye, fw, rt, up; uniform float tanfov, aspect, seedf;
void main(){
 vec2 q=uv*2.-1.;
 vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 float T=1.; vec3 S=vec3(0.); float dsum=0.,wsum=0.;
 float top=24.;
 float t0=0., t1=650.;
 if(eye.y>top){ if(ray.y>=0.) t1=0.; else t0=(top-eye.y)/ray.y; }
 else if(ray.y>0.) t1=min(t1,(top-eye.y)/ray.y);
 float d=t0+.28*fract(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))+seedf*.61803);
 for(int i=0;i<140;i++){
  if(d>t1||T<.02) break;
  float st=max(.30,d*.028);
  vec3 p=eye+ray*d;
  float c=cloud(p,d<150.?2:1);
  if(c>.0005){
   float a=1.-exp(-c*thick*st);
   vec3 g=cloudGlow(p,ray,sunReach(p),c>mist*3.);
   g=mix(g,mix(skyLow,sunCol*vec3(1.05,.62,.36),.25+.5*pow(max(dot(ray,SUN),0.),3.)),1.-exp(-d*.0035));
   S+=T*a*g; dsum+=T*a*d; wsum+=T*a; T*=1.-a;
  }
  d+=st;
 }
 vec3 c=sky(ray)*T+S;
 float far=mix(dsum/max(wsum,1e-4),3000.,T);
 // far haze so the cloud sea melts into the horizon
 o=vec4(c,far);
}
"""
BACK_FRAG = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D src;
void main(){vec2 px=.5/vec2(textureSize(src,0));
 o=(texture(src,uv+px*vec2(1,1))+texture(src,uv+px*vec2(-1,1))+texture(src,uv+px*vec2(1,-1))+texture(src,uv+px*vec2(-1,-1)))*.25; gl_FragDepth=.999999;}
"""

CRANE_VERT = "#version 330\n" + COMMON + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;     // nrm carries: span weight, side, paper layers
in vec4 ia;   // along the stream, sideways, up, size
in vec4 ib;   // wing phase, wing rate, paper, seed
uniform mat4 vp; uniform vec3 eye; uniform float leaderWander;
out vec3 wp, lp, bary; out vec4 mistv; out float reach, layers, part, paper, seed, flap;
vec3 flight(float tt){
 float w=ib.w<0.?leaderWander:1.;
 float sd=abs(ib.w);
 float x=speed*tt+ia.x;
 vec3 p=vec3(x,pathY(x)+ia.z,ia.y);
 p+=w*vec3(.9*sin(tt*.31+sd*6.283),.55*sin(tt*.43+sd*9.1),1.6*sin(tt*.27+sd*4.7)+.7*sin(tt*.61+sd*2.3));
 return p;
}
void main(){
 vec3 c=flight(t), a=flight(t-.12), b=flight(t+.12);
 vec3 f=normalize(b-a);
 float turn=(b.z-2.*c.z+a.z)/(.12*.12);
 vec3 right=normalize(cross(f,vec3(0,1,0))); vec3 upv=cross(right,f);
 float roll=clamp(turn*.25,-.6,.6); float cr=cos(roll),sr=sin(roll);
 vec3 r2=right*cr+upv*sr, u2=upv*cr-right*sr;
 // the wing beat: a quick down stroke, a slower rise, the outer wing following late; now and then a glide
 float ph=t*ib.y*6.283+ib.x;
 float beat=.5+.5*sin(t*.55+abs(ib.w)*40.); float amp=mix(.18,1.,smoothstep(.25,.6,beat));
 float w=nrm.x; float sgn=nrm.y;
 float ang=(.40*sin(ph)+.09*sin(2.*ph+.7))*amp*w+(.26*sin(ph-1.0)*amp-.06)*w*w+.20*w;
 vec3 q=pos; float y0=.03;
 float ca=cos(ang),sa=sin(ang);
 float zz=q.z-sgn*.04, yy=q.y-y0;
 q.y=y0+yy*ca+abs(zz)*sa; q.z=sgn*.04+sgn*(abs(zz)*ca-yy*sa);
 q.y-=.035*sin(ph)*amp;                      // the body rides the beat
 lp=pos; flap=sin(ph)*amp;
 wp=c+(f*q.x+u2*q.y+r2*q.z)*ia.w;
 bary=vec3(st,1.-st.x-st.y); layers=nrm.z; part=mat; paper=ib.z; seed=abs(ib.w);
 // the mist between the lens and this point, and the sun that reaches it
 vec3 d=wp-eye; float len=length(d); vec3 ray=d/len;
 float T=1.; vec3 S=vec3(0.);
 for(int i=0;i<10;i++){
  float s=(float(i)+.5)/10.; vec3 p=eye+d*s;
  float cl=cloud(p,1);
  if(cl>.0005){float al=1.-exp(-cl*thick*len/10.); S+=T*al*cloudGlow(p,ray,sunReach(p),cl>mist*3.); T*=1.-al;}
 }
 float hz=1.-exp(-len*.0035);
 vec3 hazeCol=mix(skyLow,sunCol*vec3(1.05,.62,.36),.25+.5*pow(max(dot(ray,SUN),0.),3.));
 S+=T*hz*hazeCol; T*=1.-hz;
 mistv=vec4(S,T);
 reach=sunReach(wp);
 gl_Position=vp*vec4(wp,1.);
}
"""

CRANE_FRAG = "#version 330\n" + kit.NOISE + """
in vec3 wp, lp, bary; in vec4 mistv; in float reach, layers, part, paper, seed, flap;
uniform vec3 eye, SUN, sunCol, skyTop, shadeCol; uniform float sunGain, t;
uniform vec3 tints[10];
out vec4 color;
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 n=normalize(cross(dFdx(wp),dFdy(wp))); if(dot(n,v)<0.) n=-n;   // flat facets, like folded paper
 int pi=int(paper+.5);
 vec3 base=tints[pi];
 // paper: fibres, a faint tooth, creases a touch darker, the cut edge a touch lighter
 float fibre=noise3(lp*vec3(260.,60.,260.))*.6+noise3(lp*520.)*.4;
 float cloudy=noise3(lp*14.+seed*9.);
 float edge=min(bary.x,min(bary.y,bary.z));
 float crease=smoothstep(.0,.035,edge);
 vec3 alb=base*(.86+.16*fibre)*(.93+.1*cloudy)*mix(.80,1.,crease);
 // gold foil: a fine edge line and scattered little stars on some papers
 float foil=0.;
 if(pi==0||mod(seed*97.,3.)<1.){
  vec2 g=lp.xz*34.+seed*5.; vec2 cell=floor(g); vec2 f=fract(g)-.5;
  float star=max(abs(f.x)*abs(f.y)*40.,length(f)*1.9);
  foil=step(.8,hash2(cell+seed))*smoothstep(.34,.26,star);
  foil=max(foil,smoothstep(.022,.012,abs(edge-.05))*step(1.5,part));
 }
 float sun=reach*sunGain;
 float ndl=dot(n,SUN);
 float thin=mix(.62,.16,clamp((layers-1.)/3.,0.,1.));           // one layer lets most light through
 vec3 warm=mix(base,vec3(1.,.78,.5),.35);
 vec3 lit=alb*sunCol*vec3(1.,.9,.74)*sun*max((ndl+.25)/1.25,0.)*.74;
 float behind=smoothstep(.15,-.25,ndl);
 lit+=alb*alb*warm*sunCol*sun*behind*(.4+.6*abs(ndl))*thin*1.9*(.8+.4*fibre);   // sun through the paper
 // soft light from the sky above and the cloud below
 float upw=n.y*.5+.5;
 vec3 amb=mix(shadeCol*.55+sunCol*.10*reach,skyTop*1.25+vec3(.06),upw);
 float ao=mix(.6,1.,smoothstep(0.,.12,length(lp.yz)))*mix(.75,1.,crease);
 lit+=alb*amb*ao;
 // sheen and the foil's glint
 vec3 h=normalize(v+SUN);
 float nh=max(dot(n,h),0.);
 lit+=sunCol*sun*pow(nh,24.)*.10;
 vec3 gold=vec3(1.,.74,.32);
 vec3 foilc=gold*(amb*1.4+sunCol*sun*(pow(nh,60.)*9.+max(ndl,0.)*.5+max(-ndl,0.)*.15));
 lit=mix(lit,foilc,foil*.9);
 vec3 c=lit*mistv.a+mistv.rgb;
 color=vec4(c,dist);
}
"""

RAYS_FRAG = """#version 330
// Shafts from the sun: brightness smeared away from the sun's place in the picture, so clouds and cranes cut it.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 sunAt; uniform float gain, seedf, aspect;
float hash2(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
void main(){
 const int N=28; vec2 d=(sunAt-uv); float len=length(d*vec2(aspect,1.));
 vec2 stp=d/float(N)*min(1.,.8/max(len,1e-3));
 float j=hash2(gl_FragCoord.xy+seedf*3.1);
 vec3 acc=vec3(0.); float w=1.,ws=0.;
 for(int i=0;i<N;i++){
  vec3 s=texture(src,uv+stp*(float(i)+j)).rgb;
  float l=max(s.r,max(s.g,s.b));
  acc+=s*smoothstep(.9,2.6,l)*w; ws+=w; w*=.94;
 }
 o=vec4(acc/ws*gain*smoothstep(1.6,.2,len),0.);
}
"""

# ------------------------------------------------------------------ the scene

class Cranes:
    def __init__(self, stage, cfg):
        self.cfg = cfg; f = self.f = cfg["flight"]; C = stage.ctx
        self.track = kit.Track(cfg["camera"])
        look = cfg["look"]
        puff = np.abs(2 * kit.fractal_noise((96, 96, 96), 2.3, 4) - 1) ** 0.8          # creased between rounded puffs
        n3 = np.stack([kit.fractal_noise((96, 96, 96), 2.9, 3), puff], axis=-1)
        self.noise = C.texture3d((96, 96, 96), 2, n3.astype("f2").tobytes(), dtype="f2")
        self.noise.filter = (gl.LINEAR, gl.LINEAR)
        h2 = np.stack([kit.fractal_noise((512, 512), 2.6, 5), kit.fractal_noise((512, 512), 2.2, 6)], axis=-1)
        self.height = C.texture((512, 512), 2, h2.astype("f2").tobytes(), dtype="f2")
        self.height.filter = (gl.LINEAR, gl.LINEAR)
        self.p_sky = stage.screen(SKY_FRAG)
        self.p_back = stage.screen(BACK_FRAG)
        self.p_rays = stage.screen(RAYS_FRAG)
        self.p_crane = C.program(vertex_shader=CRANE_VERT, fragment_shader=CRANE_FRAG)
        rng = np.random.default_rng(f["seed"]); n = f["count"]
        u = rng.random(n - 1)
        along = np.concatenate([[0.0], np.where(u < f["share_behind"], -f["behind"] * rng.random(n - 1), f["ahead"] * rng.random(n - 1) ** 1.3)])
        r = np.sqrt(rng.random(n)); a = rng.uniform(0, 2 * np.pi, n)
        narrow = 1.0 / (1.0 + np.maximum(along, 0) / 90.0)
        side = r * np.cos(a) * f["spread"][0] * narrow + np.maximum(along, 0) * f["drift"]
        upo = r * np.sin(a) * f["spread"][1] * narrow
        # keep the air round the leader and the lens clear, then place a few chosen companions
        near = (along > -f["clear"][0]) & (along < f["clear"][1]) & (np.hypot(side, upo * 1.5) < f["clear"][2])
        ang = np.arctan2(upo[near], side[near] + 1e-3)
        side[near] = f["clear"][2] * np.cos(ang) * rng.uniform(1.0, 1.5, near.sum())
        upo[near] = f["clear"][2] * np.sin(ang) * 0.66
        size = rng.uniform(f["sizes"][0], f["sizes"][1], n)
        along[0] = side[0] = upo[0] = 0.0; size[0] = f["leader_size"]
        for i, (ca, cs, cu, cz) in enumerate(f["companions"], start=1):
            along[i], side[i], upo[i], size[i] = ca, cs, cu, cz
        papers = rng.choice(len(look["papers"]), n, p=np.array(look["paper_share"]) / sum(look["paper_share"]))
        papers[0] = 0
        for i, k in enumerate(f["companion_papers"], start=1):
            papers[i] = k
        seeds = rng.uniform(0.05, 1.0, n); seeds[0] = -0.37
        inst = np.stack([along, side, upo, size, rng.uniform(0, 6.283, n), rng.uniform(1.25, 1.9, n) / np.sqrt(size), papers, seeds], axis=1)
        inst[0, 4], inst[0, 5] = 0.6, 1.35
        self.cranes = stage.mesh(self.p_crane, crane(), (inst, "4f 4f", "ia", "ib"))
        self.n = n
        self.p_crane["tints"].write(np.array((look["papers"] + [[1, 1, 1]] * 10)[:10], "f4").tobytes())
        print(f"cranes: {n} in the flock", flush=True)

    def values(self, t):
        f, k = self.f, self.cfg["look"]
        return {"t": t, "speed": f["speed"], "startHeight": f["start_height"], "rise": f["rise"], "riseFrom": f["rise_from"],
                "riseTo": f["rise_to"], "climb": f["climb"], "leaderWander": f["leader_wander"], "mist": k["mist"], "thick": k["thick"],
                "sunGain": k["sun"], "SUN": tuple(kit.unit(k["sun_toward"])), "sunCol": tuple(k["sun_colour"]),
                "skyTop": tuple(k["sky_top"]), "skyLow": tuple(k["sky_low"]), "shadeCol": tuple(k["shade"]),
                "noiseTex": 2, "heightTex": 3, "gaps": np.array(k["gaps"], "f4")}

    def lens(self, t, aspect, jitter):
        tr = self.track; h = leader(t, self.f)
        return kit.Lens(h + tr("pos", t), h + tr("look", t), tr("fov", t), tr("focus", t), tr("blur", t), aspect,
                        roll=tr("roll", t), near=0.08, far=4000.0, jitter=jitter)

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens)
        self.noise.use(2); self.height.use(3)
        C.disable(gl.DEPTH_TEST)
        stage.run(self.p_sky, stage.scratch_fbo, seedf=float(int(t * 6000) % 97), **v, **lv)
        stage.ms.use()
        C.enable(gl.DEPTH_TEST)
        stage.scratch.use(0)
        kit.put(self.p_back[0], src=0); self.p_back[1].render(vertices=3)
        kit.put(self.p_crane, **v, **lv)
        self.cranes.render(instances=self.n)

    def air(self, stage, lens, t):
        sun = kit.unit(self.cfg["look"]["sun_toward"])
        z = sun @ lens.f
        if z <= 0.02:
            return
        at = (0.5 + 0.5 * (sun @ lens.r) / (z * lens.tan * lens.aspect), 0.5 + 0.5 * (sun @ lens.u) / (z * lens.tan))
        stage.hdr.use(0)
        stage.run(self.p_rays, stage.scratch_fbo, src=0, sunAt=at, gain=self.cfg["look"]["rays"] * kit.smooth(0.02, 0.3, z),
                  seedf=float(int(t * 6000) % 89), aspect=lens.aspect)
        stage.add_scratch()

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    kit.render("cranes", Cranes)
