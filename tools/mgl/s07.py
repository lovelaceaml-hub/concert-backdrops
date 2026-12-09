"""May No One Ever Feel Lonely (Song 7): paper lanterns on a golden lake at dusk.

One lantern floats alone on a wide still lake. A second drifts into view and the two find
each other and glow brighter together. More arrive from across the lake in the colours of the
song's four expressions; one that has no flame is lit by a neighbour and the light is passed
on; a ring gathers round one lantern to listen; at a narrow place between two rocks one
lantern turns aside so another can pass. At the last climax, seen from above, hundreds of
lanterns form one great heart on the water; the heart becomes the emblem where it lies and the
night turns to a pastel day.

Each lantern is built part by part: a cedar raft, four posts and rails, a lattice, four panels
of dyed paper with a gold-leaf heart and gold bands, a gilded top frame, a wax candle and its
flame. The paper is lit from inside by the flame's real place, the water mirrors the whole
scene and breaks each light into a path, and every lantern throws its colour on the water
round it (a map of light drawn from above each frame, which the reeds, rocks and other
lanterns also catch).
"""
import math
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
import kit
import lettering
from measured_sky import SKY_PROBE, load_probe
from s07_boats import Companions
from s07_mist import Inscriptions
from s07_flight import Trails, flight, near_lanterns

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))

PAPER, WOOD, GOLD, WAX, FLAME, RAFT, SILK = range(7)
HB, HT, Y0, Y1 = 0.40, 0.48, 0.16, 1.12        # the shade: half width at foot and top, foot and top heights
FL0, FLY = 0.385, 0.50                         # where the flame starts, and its middle
NAMES = ["Greeting", "Consideration", "Respect", "Concession"]
FOUR = ["#FF4B5A", "#FF56AA", "#637AFF", "#3DB4FF"]          # concert bible, section 2

def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2

# ------------------------------------------------------------------ the lantern, part by part

def lantern():
    parts = [kit.box((0, 0.035, 0), (1.30, 0.11, 1.30), RAFT), kit.box((0, 0.125, 0), (1.0, 0.07, 1.0), RAFT)]
    hw = lambda f: HB + (HT - HB) * f
    yy = lambda f: Y0 + (Y1 - Y0) * f
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    for sx, sz in corners:
        parts.append(kit.tube(np.array([(sx * HB, Y0 - 0.01, sz * HB), (sx * HT, Y1 + 0.03, sz * HT)]), 0.034, 4, WOOD))
    for i in range(4):
        (ax, az), (bx, bz) = corners[i], corners[(i + 1) % 4]
        for f, r in ((0.0, 0.030), (1.0, 0.028)):
            parts.append(kit.tube(np.array([(ax * hw(f), yy(f), az * hw(f)), (bx * hw(f), yy(f), bz * hw(f))]), r, 4, WOOD))
        # the face between these two corners: its outward direction and its run
        out = np.array([(ax + bx) / 2, 0, (az + bz) / 2]); run = np.array([bx - ax, 0, bz - az]) / 2
        far = out * 9 + np.array([0, 0.6, 0])
        def at(u, f, lift):                      # a point on the face: u from -1 to 1 across, f from 0 to 1 up
            return (out + run * u) * (hw(f) + lift) + np.array([0, yy(f), 0])
        P = np.array([[at(-0.985, 0, -0.012), at(-0.985, 1, -0.012)], [at(0.985, 0, -0.012), at(0.985, 1, -0.012)]])
        uv = np.array([[(0, 0), (0, 1)], [(1, 0), (1, 1)]], "f8")
        parts.append(kit.sheet(P, PAPER, uv=uv, facing=far))
        w = 0.013                                # the lattice: two bars across and one up, in front of the paper
        for f in (1 / 3, 2 / 3):
            parts.append(kit.quad(at(-1, f - w, 0.004), at(1, f - w, 0.004), at(1, f + w, 0.004), at(-1, f + w, 0.004), WOOD, facing=far))
        parts.append(kit.quad(at(-w * 1.6, 0, 0.004), at(w * 1.6, 0, 0.004), at(w * 1.6, 1, 0.004), at(-w * 1.6, 1, 0.004), WOOD, facing=far))
        # the gilded frame round the top
        c = out * (HT + 0.012) + np.array([0, Y1 + 0.048, 0])
        size = np.abs(run) * (2 * HT + 0.13) + np.abs(out) * 0.10 + np.array([0, 0.035, 0])
        parts.append(kit.box(c, size, GOLD))
    parts.append(kit.lathe([np.array([(0.085, Y0), (0.085, 0.355)]), np.array([(0.085, 0.355), (0.05, 0.372), (0.0, 0.376)])], 8, WAX))
    fl = np.array([(0.0, 0.0), (0.036, 0.02), (0.052, 0.07), (0.042, 0.14), (0.020, 0.215), (0.0, 0.27)]) + np.array([0, FL0])
    parts.append(kit.lathe([fl], 6, FLAME))
    return kit.join(parts)

def dress_lantern():
    """Crown, arched bail, valance and knotted corner tassels carried by the seven principal lights."""
    pieces = []
    # A bamboo bail bound in gilt thread, with a real air gap above the wick.
    theta = np.linspace(0, np.pi, 51)
    bail = np.stack([.49*np.cos(theta), Y1+.036+.37*np.sin(theta), .075*np.sin(2*theta)], axis=-1)
    pieces.append(kit.tube(bail, .018, 8, WOOD))
    for side in (-1, 1):
        bound = bail[:15] if side == 1 else bail[-15:]
        pieces.append(kit.tube(bound+[0,.007,.004], .010, 7, GOLD))
    rng = np.random.default_rng(31)
    for quarter in range(4):
        # The silk scallops have fluted depth and a fine, continuous rolled edge.
        u = np.linspace(-1, 1, 48)
        tuck = (.5+.5*np.cos(u*5*np.pi))**.70
        layers = []
        for height in np.linspace(0., 1., 5):
            layers.append(np.stack([u*.492, Y1+.035-height*(.072+.081*tuck),
                                    .485+.022*tuck*height+.012*np.sin(u*10*np.pi)*height], axis=-1))
        silk = kit.sheet(layers, SILK, facing=(0,1,5))
        hem = kit.tube(layers[-1], .0065, 5, GOLD)
        pieces.extend(kit.move(mesh, turn=90*quarter) for mesh in (silk, hem))
        # True filaments surround a spindle. Mass and oscillation taper toward the knot.
        corner = np.array([.511, Y1+.045, .511])
        cord = np.array([[0.,0.,0.],[.025,-.035,.025],[.041,-.090,.041],[.042,-.12,.042]])+corner
        details = [kit.tube(cord,.009,7,GOLD)]
        spindle = kit.lathe([np.array([(.008,-.07),(.030,-.049),(.035,-.022),(.018,0.)])],12,GOLD)
        details.append(kit.move(spindle, offset=cord[-1]))
        v = np.linspace(0.,1.,8)
        for strand in range(16):
            a = strand*2*np.pi/16
            radius = .009+.026*np.sin(np.pi*v*.7)+.007*v
            length = .164+rng.uniform(0.,.054)
            hair = cord[-1] + np.stack([radius*np.cos(a)-.018*v*v, -.061-length*v,
                                        radius*np.sin(a)+.023*v*v],axis=-1)
            details.append(kit.tube(hair,.0055*(1.-.70*v),4,SILK))
        pieces.extend(kit.move(mesh, turn=90*quarter) for mesh in details)
    return kit.join(pieces)


def reed():
    """One blade a metre tall (it is stretched to its own height), and the head a reed mace carries."""
    y = np.linspace(0, 1, 7); w = 0.030 * (1 - y ** 1.6) + 0.003
    P = np.stack([np.stack([-w, y, 0 * y], axis=1), np.stack([w, y, 0 * y], axis=1)], axis=0)
    blade = kit.sheet(P, 0)
    a = np.linspace(-np.pi / 2, np.pi / 2, 6)
    head = kit.lathe([np.stack([0.024 * np.cos(a), 0.86 + 0.085 * np.sin(a)], axis=1)], 5, 1)
    return kit.join([blade, head])

def rocks(specs, seed=3):
    rng = np.random.default_rng(seed); out = []
    for s in specs:
        cx, cz = s["at"]; R, H = s["radius"], s["height"]
        rho = np.linspace(0, 1.08, 12)[:, None]; ang = np.linspace(0, 2 * np.pi, 29)[None, :]
        k = rng.uniform(0, 6.283, 4)
        lump = 1 + 0.16 * np.sin(ang * 2 + k[0]) + 0.10 * np.sin(ang * 3 + k[1]) + 0.06 * np.sin(ang * 5 + k[2])
        r = rho * R * lump
        y = H * np.cos(np.clip(rho, 0, 1) * np.pi / 2) ** 0.75 * (1 + 0.18 * np.sin(ang * 4 + rho * 5 + k[3])) - 0.12 * (rho > 1)
        P = np.stack([cx + r * np.cos(ang), y - 0.02, cz + r * np.sin(ang) * s.get("long", 1.0)], axis=-1)
        out.append(kit.sheet(P, 2, facing=(cx, 50, cz)))
    return kit.join(out)

# ------------------------------------------------------------------ shaders

SKY = SKY_PROBE + kit.NOISE + """
uniform float t, night, glowAmt, cloudAmt, readingAir;
uniform vec3 skyTop, skyLow, glowCol, glowDir, cloudCol, hillCol, hazeCol;
// Sample a periodic domain so either side of the stern sees the same ridge at due south.
float ridge(float az,float frequency,float seed){
 vec2 p=vec2(cos(az),sin(az))*frequency;
 return .55*noise2(p+vec2(seed,3.7))+.26*noise2(p*2.11+seed+13.)
       +.12*noise2(p*5.35+seed+31.)+.07*noise2(p*11.1+seed+17.);
}
// the dusk sky: gold where the sun went down, deep blue above, streaks of cloud lit from below, the first stars, three ranges of hills
vec3 sky(vec3 r){
 float h=max(r.y,0.); vec2 fl=normalize(r.xz+vec2(1e-5)); float tg=max(dot(fl,glowDir.xz),0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.36));
 c+=measuredSky(r,glowDir,0.)*(.009+.083*glowAmt)*mix(vec3(1.,.87,.94),vec3(.42,.53,.93),night);
 float lobe=.10+.90*pow(tg,3.);
 c=mix(c,glowCol*vec3(.9,.42,.5),clamp(exp(-h*3.6)*lobe*glowAmt*.30,0.,1.));
 c=mix(c,glowCol,clamp(exp(-h*11.)*lobe*glowAmt,0.,1.));
 c+=glowCol*glowAmt*pow(tg,20.)*exp(-h*12.)*.5;
 if(r.y>.012&&cloudAmt>.003){
  vec2 q=r.xz/(r.y+.08); float f=fbm2(q*vec2(.28,.85)+vec2(t*.003,2.));
  float streak=smoothstep(.50,.82,f)*smoothstep(.012,.10,r.y)*smoothstep(.8,.25,r.y);
  vec3 lit=mix(cloudCol,glowCol*1.1,clamp(pow(tg,2.)*glowAmt*exp(-h*3.5),0.,1.));
  c=mix(c,lit,streak*cloudAmt);
 }
 if(night>.003&&r.y>0.){
  for(int k=0;k<2;k++){
   float sc=k==0?90.:190.; vec3 q=r*sc; vec3 id=floor(q); float hs=hash3(id+float(k)*7.3);
   if(hs<.035){
    vec3 f=fract(q)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
    float tw=.75+.25*sin(t*(1.+3.*hash3(id+5.))+hs*900.);
    c+=night*mix(vec3(.75,.85,1.),vec3(1.,.86,.66),hash3(id+9.))*smoothstep(k==0?.09:.12,0.,length(f))*tw*(k==0?3.:1.3)*smoothstep(.02,.2,r.y);
   }
  }
 }
 // The dusk deepens towards the zenith; it remains rosy just above the far shore.
 float dusk=readingAir*smoothstep(.012,.32,h);
 c=mix(c,c*vec3(.38,.31,.60)+vec3(.018,.011,.067),dusk*.82);
 float az=atan(r.x,-r.z);
 float left=smoothstep(.06,.95,-fl.x);
 float m1=.039+.085*ridge(az,4.,9.)+.045*left;
 float m2=.014+.050*ridge(az,7.,21.)+.020*left;
 float m3=.004+.030*ridge(az,11.,41.);
 float e=.0012;
 // Oblique bands of rock and forest cast cool shadows down the distant hillsides.
 float shoulder=ridge(az+r.y*2.3,16.,4.);
 float ravine=smoothstep(.24,.77,shoulder+.10*sin(az*63.+r.y*42.));
 float slope=clamp((m1-r.y)/max(m1-m2,.016),0.,1.);
 float spines=fbm2(vec2(sin(az)*30.+r.y*81.,cos(az)*22.+r.y*55.));
 float breakLight=smoothstep(.30,.74,spines+.18*ravine)*(.65+.35*max(dot(fl,glowDir.xz),0.));
 vec3 farHill=mix(hillCol,hazeCol,.42+.21*slope)+glowCol*(.018+.099*glowAmt)*breakLight*(1.-.58*slope);
 c=mix(farHill,c,smoothstep(m1-e,m1+e,r.y));
 float foothill=ridge(az+r.y*.47,32.,22.);
 float clefts=fbm2(vec2(sin(az)*53.+r.y*101.,cos(az)*34.+r.y*72.+3.9));
 vec3 foothillColor=mix(hillCol,hazeCol,.13+.35*foothill+.16*clefts)+glowCol*.022*clefts*glowAmt;
 c=mix(foothillColor,c,smoothstep(m2-e,m2+e,r.y));
 c=mix(mix(hillCol,hazeCol,.30),c,smoothstep(m3-e,m3+e,r.y));
 c=mix(c,hazeCol,exp(-abs(r.y)*70.)*.40);
 return c;
}
"""

# The ivory centre settles under the final lettering. Moving lake colours remain at the edges.
CARD_FRAG = """#version 330
in vec2 uv; out vec4 o; uniform float arrive;
void main(){
 vec2 p=(uv-.5)*vec2(1.45,1.);
 float d=length(p*vec2(.94,.82));
 float feather=1.-smoothstep(.39,.94,d);
 float a=arrive*(.68+.32*feather);
 vec3 warm=vec3(.53,.19,.105), lavender=vec3(.07,.11,.31);
 vec3 c=mix(lavender,warm,clamp(.42+.58*uv.x-.31*uv.y,0.,1.));
 c=mix(c,vec3(.034,.052,.13),feather*.9);
 o=vec4(c*a,a);
}
"""

SKY_FRAG = "#version 330\n" + SKY + """
in vec2 uv; out vec4 o; uniform vec3 fw, rt, up; uniform float tanfov, aspect, mirror, skyDist;
void main(){
 vec2 q=uv*2.-1.;
 vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 o=vec4(sky(vec3(ray.x,ray.y*mirror,ray.z)),skyDist);
}
"""

WATER_VERT = """#version 330
in vec3 pos; uniform mat4 vp; uniform vec3 realEye; out vec3 wp;
void main(){wp=vec3(pos.x+realEye.x,0.,pos.z+realEye.z); gl_Position=vp*vec4(wp,1.);}
"""
WATER_FRAG = "#version 330\n" + kit.NOISE + """
// Still dark water: it mirrors the scene, breaks each light into a path, and carries the lanterns' colour round them.
in vec3 wp; out vec4 color;
uniform sampler2D reflTex, lightTex; uniform vec2 res; uniform vec4 lightRect;
uniform vec3 eye, waterCol, hazeCol, globeCol, glowDir; uniform float t, haze, ripple, poolGain, reflGain, aspect;
uniform vec3 globe;   // the globe of light at the end: its place in the picture and its radius (in picture heights), and
uniform float globeGain;
vec2 slope(vec2 x,float ph){
 vec2 g=vec2(0.); vec2 d;
 d=vec2(.64,.77);  g+=d*.020*cos(dot(x,d)*1.9-t*.80+ph+.6*sin(x.y*.37));
 d=vec2(-.31,.95); g+=d*.022*cos(dot(x,d)*4.1-t*1.30+ph*1.7+.5*sin(x.x*1.1));
 d=vec2(.19,.98);  g+=d*.014*cos(dot(x,d)*7.7-t*1.80+noise2(x*.7+ph)*2.);
 d=vec2(.86,-.51); g+=d*.010*cos(dot(x,d)*13.3+t*2.30+noise2(x*1.4)*2.4);
 return g;
}
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec2 g=slope(wp.xz,0.)*ripple; vec2 g2=slope(wp.xz*2.3+11.,2.)*ripple;
 float calm=1./(1.+dist*.02);
 vec3 n=normalize(vec3(-(g.x+g2.x*.5)*3.*calm,1.,-(g.y+g2.y*.5)*3.*calm));
 float cosv=clamp(dot(n,v),0.,1.);
 float F=.025+.975*pow(1.-cosv,5.);
 vec2 suv=gl_FragCoord.xy/res;
 float amp=mix(1.,.35,smoothstep(6.,140.,dist));
 vec3 R=textureLod(reflTex,suv+vec2(g.x*.40,g.y*.9)*amp,.4).rgb*.55
       +textureLod(reflTex,suv+vec2(g2.x*.6,g2.y*2.2+.002)*amp,1.2).rgb*.28
       +textureLod(reflTex,suv+vec2(-g2.y*.5,-g.x*3.2-.004)*amp,2.0).rgb*.17;
 vec3 L=texture(lightTex,(wp.xz+(g+g2)*14.-lightRect.xy)*lightRect.zw).rgb;
 float glit=.72+.28*sin(dot(wp.xz,vec2(3.1,2.3))+t*1.7+noise2(wp.xz*1.3)*6.);
 float relief=clamp(1.-((g.x+g2.x)*glowDir.x+(g.y+g2.y)*glowDir.z)*9.*calm,.5,1.6);       // the ripples catch the light of the sky
 vec3 body=waterCol*relief+L*poolGain*glit;
 if(globeGain>.002){
  vec2 q=(suv-globe.xy)*vec2(aspect,1.)/globe.z; float gr=length(q);
  body+=globeCol*globeGain*(exp(-gr*gr*1.6)*.55+exp(-49.*(gr-1.)*(gr-1.))*1.1)*glit;
 }
 vec3 c=body*(1.-F*.7)+R*F*reflGain;
 c=mix(hazeCol,c,exp(-dist*haze));
 if(any(isnan(c))||any(isinf(c))) c=hazeCol;
 color=vec4(clamp(c,0.,24.),max(dist,.05));
}
"""

# where a lantern's centre is on the water, how far it has gone into the heart (sA) and the emblem (sB), and its light
PLACE = """
in vec4 ia;   // home (x, z), size, seed
in vec4 ib;   // turn, turn rate, sway phase, paper
in vec4 ic;   // when it arrives, how long it travels, where it comes from (x, z, from its home)
in vec4 id;   // its place in the heart (x, z), when it sets off, takes part in the shapes (1) or not
in vec4 ie;   // its place in the emblem (x, z), when it sets off, when its flame is lit
in vec4 ig;   // its colour in the emblem, its number among the lanterns with a part to play (-1: none)
in vec4 ih;   // its colour in the heart
uniform float t, heartT, heartDur, emblemT, emblemDur, formSize, emblemSize, level, pulse, heartTint;
uniform vec4 heroP[10]; uniform float heroS[10]; uniform vec3 glows[5];
uniform vec4 ripples[6]; uniform vec2 rippleV[6];
float goA(){return id.w>.5?smoothstep(0.,1.,(t-heartT-id.z)/heartDur):0.;}
float goB(){return id.w>.5?smoothstep(0.,1.,(t-emblemT-ie.z)/emblemDur):0.;}
vec2 centre(float sA,float sB,out float yaw,out float mine,out float shown){
 float u=clamp((t-(ic.x-ic.y))/max(ic.y,1e-3),0.,1.); float e=u*u*(3.-2.*u);
 vec2 from=ic.zw; vec2 dirn=normalize(from+vec2(1e-4)); vec2 perp=vec2(-dirn.y,dirn.x);
 vec2 p=ia.xy+from*(1.-e)+perp*sin(u*6.283+ib.z)*(1.-e)*3.;
 p+=vec2(sin(t*.11+ib.z),cos(t*.09+ib.z*1.7))*.30;
 yaw=ib.x+ib.y*t; mine=smoothstep(0.,.12,u); shown=smoothstep(0.,.05,u);
 if(ig.w>-.5){vec4 h=heroP[int(ig.w+.5)]; p=h.xy; yaw=h.z; mine=h.w; shown=heroS[int(ig.w+.5)];}
 if(id.w>.5){
  vec2 a=id.xy+vec2(sin(t*.23+ib.z),cos(t*.19+ib.z*1.3))*.10;
  vec2 d=a-p; p=mix(p,a,sA)+vec2(-d.y,d.x)*sin(3.14159*sA)*.16*sin(ib.z*3.);
  vec2 b=ie.xy+vec2(sin(t*.23+ib.z),cos(t*.19+ib.z*1.3))*.04;
  d=b-p; p=mix(p,b,sB)+vec2(-d.y,d.x)*sin(3.14159*sB)*.20*sin(ib.z*5.);
 }
 return p;
}
float sizeNow(float sA,float sB,float shown){return mix(mix(ia.z,formSize,sA),emblemSize,sB)*shown;}
vec3 glowNow(float sA,float sB){return mix(mix(glows[int(ib.w+.5)],ih.rgb,sA*heartTint),ig.rgb*vec3(1.,.9,.8)+vec3(.22,.10,.03),sB);}
// a ring of brightness that travels out over the water from each wave's origin
float ripple(vec2 c){float s=0.; for(int i=0;i<6;i++){ if(rippleV[i].y<=0.) continue;
  float x=(t-ripples[i].w-distance(c,ripples[i].xy)/rippleV[i].x)/.45; s+=rippleV[i].y*exp(-x*x)*step(-3.,x);} return s;}
// how strongly its flame burns
float flameNow(vec2 c,float mine){
 float k=smoothstep(0.,1.5,t-ie.w)*mine;
 return k*level*(1.+.2*pulse)+exp(-max(t-ie.w,0.)*1.4)*step(ie.w,t)*mine*.9+ripple(c)*k;
}
"""

LANT_VERT = "#version 330\n" + PLACE + f"""
#define FL0 {FL0}
""" + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float mirror; uniform vec3 eye;
out vec3 wp, wn, lp, ln, le, glowc, tintTo; out vec2 uv; out float part, g, paper, seed, toEmblem;
void main(){
 float sA=goA(), sB=goB(), yaw, mine, shown; vec2 c=centre(sA,sB,yaw,mine,shown);
 float size=sizeNow(sA,sB,shown);
 vec3 q=pos;
 if(mat>3.5&&mat<4.5){                             // the flame leans and stretches as it burns
  float h=max(pos.y-FL0,0.);
  q.x+=(sin(t*9.+ia.w*40.)*.12+sin(t*23.+ia.w*17.)*.05)*h;
  q.z+=cos(t*7.3+ia.w*31.)*.10*h;
  q.y=FL0+h*(1.+.10*sin(t*13.+ia.w*50.)+.06*sin(t*31.+ia.w*9.));
 }
 if(mat>5.5){
  float drop=max(1.13-q.y,0.);
  float amplitude=drop*drop*step(.49,max(abs(q.x),abs(q.z)));
  q.x+=amplitude*.30*sin(t*1.41+ib.z+drop*3.); q.z+=amplitude*.19*cos(t*1.17+ib.z);
 }
 vec3 r=q; vec3 n=nrm;
 r.x-=r.y*.020*sin(t*.73+ib.z*5.); r.z-=r.y*.020*sin(t*.90+ib.z*3.);      // it rocks a little on the water
 float cy=cos(yaw), sy=sin(yaw);
 r=vec3(r.x*cy+r.z*sy,r.y,-r.x*sy+r.z*cy); n=vec3(n.x*cy+n.z*sy,n.y,-n.x*sy+n.z*cy);
 vec3 base=vec3(c.x,.018*sin(t*1.1+ib.z*7.),c.y);
 wp=base+r*size; wn=n; lp=q; ln=nrm; uv=st; part=mat; paper=ib.w; seed=ia.w;
 vec3 e=(eye-base)/max(size,1e-3); le=vec3(e.x*cy-e.z*sy,e.y,e.x*sy+e.z*cy);
 glowc=glowNow(sA,sB); tintTo=ig.rgb; toEmblem=sB;
 g=flameNow(c,mine);
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""

LANT_FRAG = "#version 330\n" + SKY_PROBE + kit.NOISE + f"""
#define FL0 {FL0}
const vec3 F=vec3(0.,{FLY},0.);
""" + """
in vec3 wp, wn, lp, ln, le, glowc, tintTo; in vec2 uv; in float part, g, paper, seed, toEmblem;
uniform vec3 eye, skyTop, skyLow, glowCol, glowDir, hazeCol; uniform float glowAmt, haze, ambGain, lightGain, t;
uniform vec3 tints[5]; uniform sampler2D lightTex; uniform vec4 lightRect;
out vec4 color;
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 n=normalize(wn); vec3 nl=normalize(ln);
 vec3 rd=normalize(lp-le);                                   // the line of sight, in the lantern's own space
 float inner=step(0.,dot(nl,rd));                            // 1 when we see a face from inside the lantern
 vec3 nv=dot(n,v)<0.?-n:n;
 vec3 near=texture(lightTex,(wp.xz-lightRect.xy)*lightRect.zw).rgb*lightGain;     // light from the lanterns round it
 vec3 amb=mix(skyLow,skyTop,.5+.5*nv.y)*ambGain+glowCol*glowAmt*.22*max(dot(nv,glowDir),0.)*ambGain;
 amb+=measuredSky(nv,glowDir,5.0)*(.049+.035*glowAmt)*ambGain;
 vec3 toF=F-lp; float d2=dot(toF,toF); vec3 lf=toF*inversesqrt(d2);
 vec3 c;
 if(part<.5){
  // paper: fibres and a cloudiness in the sheet, a hot place where the flame is nearest, the flame itself seen through
  vec3 base=mix(tints[int(paper+.5)],tintTo*.5+.45,toEmblem);
  float fibre=noise3(lp*vec3(70.,16.,70.)+seed*9.)*.55+noise3(lp*190.)*.45;
  float cloudy=noise3(lp*5.+seed*3.);
  float through=abs(dot(lf,nl))/(d2*5.+.30);
  float dm=length(cross(toF,rd)); float core=exp(-dm*dm/.012), wide=exp(-dm*dm/.09);
  vec3 alb=base*(.80+.25*fibre)*(.92+.12*cloudy);
  vec3 outside=alb*(amb+near*.55);
  vec3 inside=glowc*base*through*(.60+.65*fibre-.22*cloudy)*g*2.6
             +mix(glowc,vec3(1.,.80,.50),.55)*(core*1.9+wide*.35)*g*(.8+.3*fibre);
  c=outside*(1.-.6*inner)+inside*(1.+.35*inner);
  // a heart of gold leaf on each panel and a gold band at its foot and top
  vec2 q=(uv-vec2(.5,.47))/.15; q.x=abs(q.x);
  float h=dot(q,q)-1.; float hf=h*h*h-q.x*q.x*q.y*q.y*q.y;
  float leaf=(1.-smoothstep(-.06,.06,hf))*step(length(q),1.6);
  leaf=max(leaf,max(step(uv.y,.055),step(.945,uv.y)));
  float tooth=noise3(lp*vec3(260.,260.,90.));
  vec3 hv=normalize(v+glowDir);
  vec3 gold=vec3(1.,.72,.30)*(.72+.5*tooth)*(amb*1.7+near*.9+glowCol*glowAmt*pow(max(dot(nv,hv),0.),24.)*1.5+glowc*g*(.10+.5*inner));
  c=mix(c,gold,leaf);
 }else if(part>5.5){
  float ribs=.5+.5*cos(uv.x*101.+uv.y*9.);
  vec3 dye=mix(vec3(.48,.095,.029),vec3(.80,.23,.095),paper*.16);
  float direct=abs(dot(nl,lf))/(1.+d2);
  vec3 reflected=measuredSky(reflect(-v,nv),glowDir,4.5);
  float sheen=pow(1.-abs(dot(v,nv)),2.5);
  c=dye*(.14+amb*1.5+near*.9+glowc*g*(.25+direct*.9))*(.88+.19*ribs)
     +vec3(1.,.65,.36)*(.05+sheen*.38)*(reflected*.16+glowc*g*.32);
 }else if(part<1.5||part>4.5){
  // cedar: the frame and lattice are dark against the paper, lit warm where they face the flame; the raft catches the shade's glow
  float grain=noise3(lp*vec3(9.,95.,9.)+seed*5.)*.6+noise3(lp*44.)*.4;
  vec3 alb=mix(vec3(.15,.080,.042),vec3(.30,.17,.09),grain);
  float direct=max(dot(nl,lf),0.)/(d2*3.+.15);
  c=alb*(amb+near*.7+glowc*g*(direct*1.3+.05));
  if(part>4.5){float m=max(abs(lp.x),abs(lp.z)); c+=alb*glowc*g*max(nl.y,0.)*1.5*smoothstep(.72,.42,m)*smoothstep(.0,.10,lp.y);}
 }else if(part<2.5){
  // gold leaf round the top: it mirrors the sky and the flame below it
  vec3 r=reflect(-v,nv); float tooth=noise3(lp*130.);
  vec3 env=measuredSky(r,glowDir,2.0)*ambGain*.11+mix(skyLow,skyTop,smoothstep(-.2,.8,r.y))*ambGain+glowCol*glowAmt*pow(max(dot(r,glowDir),0.),6.)*ambGain;
  float leafy=.8+.4*hash3(floor(lp*vec3(9.,40.,9.)+seed*7.));                          // the squares the leaf was laid in
  c=vec3(1.,.70,.28)*(.62+.45*tooth)*leafy*(env*1.5+amb+near*.6+glowc*g*(.07+.45*max(-nl.y,0.)+.2*inner));
 }else if(part<3.5){
  c=vec3(.95,.84,.68)*(amb*.6+near*.3+glowc*g*(.5+2.2*smoothstep(.20,.37,lp.y)));       // wax, glowing near the wick
 }else{
  float h=clamp((lp.y-FL0)/.27,0.,1.);
  c=mix(vec3(1.,.80,.48),vec3(1.,.52,.16),h)*g*(7.5-3.5*h)+vec3(.10,.16,.5)*g*smoothstep(.2,0.,h);
 }
 c=mix(hazeCol,c,exp(-dist*haze));
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(clamp(c,0.,24.),max(dist,.05));
}
"""

HALO_VERT = "#version 330\n" + PLACE + f"""
#define FLY {FLY}
""" + """
uniform mat4 vp; uniform vec3 rt, up; uniform float mirror;
out vec2 q; out vec3 col;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID];
 float sA=goA(), sB=goB(), yaw, mine, shown; vec2 c=centre(sA,sB,yaw,mine,shown);
 float size=sizeNow(sA,sB,shown);
 col=glowNow(sA,sB)*flameNow(c,mine);
 vec3 p=vec3(c.x,FLY*size*mirror,c.y)+(rt*q.x+up*q.y)*size*2.6;
 gl_Position=vp*vec4(p,1.);
}
"""
HALO_FRAG = """#version 330
in vec2 q; in vec3 col; out vec4 color; uniform float haloGain;
void main(){
 float r2=dot(q,q);
 float a=exp(-r2*26.)*.40+exp(-r2*6.)*.075+.008*(1.-smoothstep(.1,1.,r2));
 a*=1.-smoothstep(.6,1.,r2);
 color=vec4(col*a*haloGain,0.);
}
"""

# the map of light on the water, drawn from straight above: each lantern's colour, strongest beside it
MAP_VERT = "#version 330\n" + PLACE + """
uniform vec4 lightRect;
out vec2 q; out vec3 col;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID];
 float sA=goA(), sB=goB(), yaw, mine, shown; vec2 c=centre(sA,sB,yaw,mine,shown);
 float size=sizeNow(sA,sB,shown);
 col=glowNow(sA,sB)*flameNow(c,mine)*size;
 vec2 p=c+q*size*7.;
 gl_Position=vec4((p-lightRect.xy)*lightRect.zw*2.-1.,0.,1.);
}
"""
MAP_FRAG = """#version 330
in vec2 q; in vec3 col; out vec4 o;
void main(){
 float r2=dot(q,q); float m=r2*49.;
 float a=1./pow(1.+m/.9,1.5)*(1.-smoothstep(.55,1.,r2));
 o=vec4(col*a,1.);
}
"""

SHORE_REED_VERT = """#version 330
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
in vec4 ra;   // where it stands (x, z), height, turn
in vec4 rb;   // lean, sway phase, carries a head (1) or not, tone
uniform mat4 vp; uniform float mirror, t;
out vec3 wp, wn; out float part, hgt, tone;
void main(){
 float h=pos.y; vec3 q=pos;
 if(mat>.5&&rb.z<.5) q=vec3(0.,pos.y,0.);
 float cy=cos(ra.w), sy=sin(ra.w);
 vec3 r=vec3(q.x*cy+q.z*sy,q.y,-q.x*sy+q.z*cy);
 float lean=rb.x*h*h+(sin(t*.8+rb.y)+.5*sin(t*1.7+rb.y*2.3))*.030*h*h;
 r.xz+=vec2(cos(rb.y*7.),sin(rb.y*7.))*lean;
 wp=vec3(ra.x,0.,ra.y)+vec3(r.x,r.y*ra.z-.02,r.z)*vec3(1.+ra.z*.25,1.,1.+ra.z*.25);
 wn=vec3(nrm.x*cy+nrm.z*sy,nrm.y,-nrm.x*sy+nrm.z*cy); part=mat; hgt=h; tone=rb.w;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
SHORE_ROCK_VERT = """#version 330
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float mirror;
out vec3 wp, wn; out float part, hgt, tone;
void main(){wp=pos; wn=nrm; part=mat; hgt=0.; tone=.5; gl_Position=vp*vec4(pos.x,pos.y*mirror,pos.z,1.);}
"""
SHORE_FRAG = "#version 330\n" + kit.NOISE + """
in vec3 wp, wn; in float part, hgt, tone; out vec4 color;
uniform vec3 eye, skyTop, skyLow, glowCol, glowDir, hazeCol; uniform float glowAmt, haze, ambGain, lightGain;
uniform sampler2D lightTex; uniform vec4 lightRect;
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 n=normalize(wn); if(dot(n,v)<0.) n=-n;
 vec3 L=texture(lightTex,(wp.xz-lightRect.xy)*lightRect.zw).rgb*lightGain;
 vec3 amb=mix(skyLow,skyTop,.5+.5*n.y)*ambGain;
 vec3 alb; float back=0.;
 if(part<.5){alb=mix(vec3(.09,.12,.035),vec3(.24,.21,.07),hgt)*(.65+.7*tone); back=pow(max(dot(-v,glowDir),0.),3.)*glowAmt*(.3+.7*hgt);}
 else if(part<1.5){alb=vec3(.17,.095,.05)*(.75+.5*noise3(wp*70.));}
 else{
  float f=fbm3(wp*vec3(1.6,3.,1.6)); float fine=noise3(wp*23.);
  alb=mix(vec3(.10,.095,.10),vec3(.24,.21,.19),f)*(.8+.4*fine);
  alb=mix(alb,vec3(.07,.12,.04),smoothstep(.55,.9,n.y)*smoothstep(.35,.7,noise3(wp*3.+7.)));     // moss
  alb*=mix(.35,1.,smoothstep(.02,.22,wp.y));                                                    // wet at the waterline
  amb+=glowCol*glowAmt*.25*max(dot(n,glowDir),0.)*ambGain;
 }
 vec3 c=alb*(amb+L*(.25+.75*exp(-wp.y*.6))*1.2)+alb*glowCol*back*.9*ambGain;
 c=mix(hazeCol,c,exp(-dist*haze));
 color=vec4(clamp(c,0.,24.),max(dist,.05));
}
"""

# small lights far across the lake, out to the shores
FAR_VERT = """#version 330
in vec4 fa;   // place (x, z), size, seed
in vec4 fb;   // colour, when it shows
uniform mat4 vp; uniform vec3 eye; uniform float t, pxScale, level, haze, mirror;
out vec3 col;
void main(){
 vec3 p=vec3(fa.x+sin(t*.07+fa.w*40.)*.6,.5*mirror,fa.y+cos(t*.06+fa.w*31.)*.6);
 float dist=length(p-eye);
 float px=fa.z/dist*pxScale; gl_PointSize=clamp(px,1.6,7.);
 float k=smoothstep(0.,6.,t-fb.w)*(.25+.75*level)*min(px*px/2.6,1.)*exp(-dist*haze);
 col=fb.rgb*k*(.8+.2*sin(t*(1.5+2.*fa.w)+fa.w*300.));
 gl_Position=vp*vec4(p,1.);
}
"""
FAR_FRAG = """#version 330
in vec3 col; out vec4 color; uniform float farGain;
void main(){vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 color=vec4(col*exp(-r2*3.2)*(1.-smoothstep(.7,1.,r2))*farGain,0.);}
"""

# fine gold motes in the air over the water, travelling with the lens
DUST_VERT = "#version 330\n" + kit.NOISE + """
in vec4 seed;
uniform mat4 vp; uniform vec3 eye; uniform float t, pxScale, focus, blurPx;
out float a, soft;
void main(){
 float id=seed.w;
 vec3 vel=(vec3(hash1(id*1.3),hash1(id*2.7),hash1(id*4.1))-.5)*vec3(.10,.05,.10);
 vec3 p=seed.xyz+vel*t+vec3(sin(t*.31+id),cos(t*.23+id*1.7),sin(t*.27+id*.6))*.07;
 p=eye+mod(p-eye+12.,24.)-12.;
 float dist=length(p-eye);
 float coc=abs(dist-focus)/max(dist,.05)*blurPx;
 float size=(.004+.007*hash1(id*9.1+3.))/dist*pxScale;
 float px=max(size+coc,1.3);
 gl_PointSize=min(px,40.);
 float tw=.35+.65*pow(.5+.5*sin(t*(1.+2.*hash1(id*5.))+id*40.),3.);
 a=size*size/(px*px)*tw*smoothstep(12.,9.,dist)*smoothstep(.3,.8,dist)*smoothstep(.02,.25,p.y);
 soft=px;
 gl_Position=vp*vec4(p,1.);
}
"""
DUST_FRAG = """#version 330
in float a, soft; out vec4 color; uniform vec3 dustCol; uniform float dustGain;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float d=soft>3.?smoothstep(1.,.72,r2)*(.8+.2*r2):exp(-r2*2.5);
 color=vec4(dustCol*d*a*dustGain,0.);
}
"""

# a small light that carries a flame from one lantern to another, and the embers that rise where lanterns meet
SPARK_VERT = """#version 330
in vec4 cs;   // when along the flight the grain is shed (below 0: the head), three random numbers
uniform mat4 vp; uniform vec3 eye, p0, p1, p2; uniform float t, t0, dur, pxScale, life, mode, spread;
out float k, hot;
vec3 path(float s){return mix(mix(p0,p1,s),mix(p1,p2,s),s);}
void main(){
 vec3 rnd=cs.yzw-.5; vec3 p; float size; k=0.; hot=0.;
 if(mode<.5){
  if(cs.x<0.){
   float s=clamp((t-t0)/dur,0.,1.); p=path(s*s*(3.-2.*s));
   k=step(t0,t)*step(t,t0+dur+.05)*4.; size=.10; hot=1.;
  }else{
   float age=t-(t0+dur*cs.x); float mine=life*(.35+cs.y);
   float s=cs.x; p=path(s*s*(3.-2.*s))+rnd*spread*(.10+age*.5)+vec3(0.,.10*age,0.);
   if(age>0.&&age<mine){float f=1.-age/mine; k=f*f*2.*(.5+.5*sin(age*(9.+14.*cs.z)+cs.w*40.)); hot=f*f;}
   size=.016+.03*cs.z*cs.z;
  }
 }else{
  float age=t-t0-cs.y*.5; float mine=life*(.4+.6*cs.z);
  vec3 dir=normalize(vec3(rnd.x,abs(rnd.y)*.9+.12,rnd.z)); float sp=spread*(.25+cs.x*cs.x);
  p=p0+dir*sp*(1.-exp(-age*1.1))/1.1+vec3(sin(age*1.3+cs.w*20.)*.12,.22*age,cos(age*1.1+cs.z*20.)*.12);
  if(age>0.&&age<mine){float f=1.-age/mine; k=f*f*2.6*pow(.5+.5*sin(age*(6.+12.*cs.w)+cs.z*60.),2.)*smoothstep(0.,.25,age); hot=f;}
  size=.014+.034*cs.w*cs.w;
 }
 float dist=length(p-eye);
 float px=size/dist*pxScale; gl_PointSize=clamp(px,1.5,22.);
 k*=min(px*px/2.2,1.);
 gl_Position=vp*vec4(p,1.);
}
"""
SPARK_FRAG = """#version 330
in float k, hot; out vec4 color; uniform vec3 tone;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float a=(exp(-r2*9.)+.16*exp(-r2*2.2))*(1.-smoothstep(.7,1.,r2));
 color=vec4(mix(tone,vec3(1.,.9,.72),hot*.6)*a*k,0.);
}
"""

# ------------------------------------------------------------------ the scene

def spread_points(cands, m, d0, rng):
    """Choose m of the candidate places, no two closer than a distance that is lowered until m fit."""
    d = d0
    while True:
        keep, cells = [], {}
        for p in cands:
            x, y = p
            ix, iy = math.floor(x / d), math.floor(y / d)
            neighbours = (q for du in (-1, 0, 1) for dv in (-1, 0, 1)
                          for q in cells.get((ix + du, iy + dv), ()))
            if any((x - q[0])**2 + (y - q[1])**2 < d*d for q in neighbours):
                continue
            keep.append(p)
            cells.setdefault((ix, iy), []).append(p)
            if len(keep) == m:
                return np.asarray(keep), d
        d *= 0.93

def pair_up(a, b):
    """Give each place in `a` a place in `b` (same count) so that neighbours stay neighbours: columns by x, then by z."""
    n = len(a); cols = max(int(round(math.sqrt(n) * 0.8)), 1)
    def order(p):
        o = np.argsort(p[:, 0]); out = []
        for part in np.array_split(o, cols):
            out.extend(part[np.argsort(p[part, 1])])
        return np.asarray(out)
    oa, ob = order(a), order(b)
    to = np.empty(n, int); to[oa] = ob
    return to


class Lake:
    mirrored = True
    # A steady aperture keeps the far lantern rims from blinking together above the water.
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx; self.f = cfg["field"]; self.stage = stage
        self.sky_probe,self.source_key=load_probe(C,"s07")
        self.track = kit.Track(cfg["camera"]); self.look = kit.Track(cfg["look"])
        self.aspect = stage.W / stage.H
        self.p_sky = stage.screen(SKY_FRAG)
        self.p_water = C.program(vertex_shader=WATER_VERT, fragment_shader=WATER_FRAG)
        self.p_lant = C.program(vertex_shader=LANT_VERT, fragment_shader=LANT_FRAG)
        self.p_halo = C.program(vertex_shader=HALO_VERT, fragment_shader=HALO_FRAG)
        self.p_map = C.program(vertex_shader=MAP_VERT, fragment_shader=MAP_FRAG)
        self.p_reed = C.program(vertex_shader=SHORE_REED_VERT, fragment_shader=SHORE_FRAG)
        self.p_rock = C.program(vertex_shader=SHORE_ROCK_VERT, fragment_shader=SHORE_FRAG)
        self.p_far = C.program(vertex_shader=FAR_VERT, fragment_shader=FAR_FRAG)
        self.p_dust = C.program(vertex_shader=DUST_VERT, fragment_shader=DUST_FRAG)
        self.p_spark = C.program(vertex_shader=SPARK_VERT, fragment_shader=SPARK_FRAG)
        # A single nine-kilometre quad loses depth precision against the feet of the moving
        # lanterns. Subdivide where the lens sees the nearest water and widen towards the horizon.
        water_axis = np.array([-4500, -1500, -500, -180, -64, -24, -8, 0, 8, 24, 64, 180, 500, 1500, 4500])
        x, z = np.meshgrid(water_axis, water_axis)
        self.water = stage.mesh(self.p_water, kit.sheet(np.stack([x, np.zeros_like(x), z], axis=-1)))
        self.heroes = [dict(h, track=kit.Track(h["keys"])) for h in cfg["heroes"]]
        self.names = {h["name"]: i for i, h in enumerate(self.heroes)}
        self.build_field()
        inst = self.inst.astype("f4"); names = ("ia", "ib", "ic", "id", "ie", "ig", "ih"); fmt = "4f 4f 4f 4f 4f 4f 4f"
        self.lanterns = stage.mesh(self.p_lant, lantern(), (inst, fmt, *names))
        hero_rows = inst[inst[:,23] >= 0.]
        self.fittings = stage.mesh(self.p_lant, dress_lantern(), (hero_rows, fmt, *names))
        self.fitting_count = len(hero_rows)
        ibuf = C.buffer(inst.tobytes())
        self.halos = C.vertex_array(self.p_halo, [(ibuf, fmt + "/i", *names)], skip_errors=True)
        self.splats = C.vertex_array(self.p_map, [(ibuf, fmt + "/i", *names)], skip_errors=True)
        # the map of light on the water
        m = cfg["lake"]["light_map"]
        self.rect = (m["x0"], m["z0"], 1.0 / m["width"], 1.0 / m["depth"])
        self.light = C.texture((m["cells"][0], m["cells"][1]), 4, dtype="f2")
        self.light.filter = (gl.LINEAR, gl.LINEAR); self.light.repeat_x = self.light.repeat_y = False
        self.light_fbo = C.framebuffer([self.light])
        self.build_shore(stage)
        rng = np.random.default_rng(5); nd = self.f.get("dust", 7000)
        dust = np.concatenate([rng.uniform(-12, 12, (nd, 3)), rng.uniform(0, 1000, (nd, 1))], axis=1)
        self.dust = C.vertex_array(self.p_dust, [(C.buffer(dust.astype("f4").tobytes()), "4f", "seed")], skip_errors=True)
        self.n_dust = nd
        srng = np.random.default_rng(9); ns = 1800
        sp = srng.random((ns, 4)); sp[0, 0] = -1.0
        self.sparks = C.vertex_array(self.p_spark, [(C.buffer(sp.astype("f4").tobytes()), "4f", "cs")], skip_errors=True)
        self.n_sparks = ns
        for p in (self.p_lant, self.p_halo, self.p_map):
            if "tints" in p: p["tints"].write(np.array(self.papers, "f4").tobytes())
            if "glows" in p: p["glows"].write(np.array(self.glows, "f4").tobytes())
        self.trails=Trails(stage)
        self.inscriptions = Inscriptions(stage, cfg["inscriptions"])
        self.companions = Companions(stage, cfg["companions"])
        self.card_field = stage.screen(CARD_FRAG)
        self.setup_words(stage)
        print(f"lake: {len(self.inst)} lanterns ({len(self.actors)} in the heart), {len(self.farpts)} far lights, {self.n_reeds} reeds", flush=True)

    # ---- the lanterns: where each floats, when it arrives, when it is lit, and its places in the heart and the emblem
    def hero_at(self, i, t):
        tr = self.heroes[i]["track"]; at = tr("at", t)
        return np.array([at[0], at[1], tr("yaw", t), tr("glow", t), tr("show", t)])

    def place(self, where, t):
        return self.hero_at(self.names[where], t)[:2] if isinstance(where, str) else np.array(where, float)

    def build_field(self):
        f = self.f; rng = np.random.default_rng(f["seed"]); T = self.cfg["output"]["seconds"]
        papers = [np.array([0.93, 0.86, 0.72])] + [0.50 * rgb(h) / rgb(h).max() + 0.50 * np.array([0.92, 0.86, 0.78]) for h in FOUR]
        glows = [np.array([1.0, 0.60, 0.24])] + [0.62 * rgb(h) / max(rgb(h).max(), 1e-3) + np.array([0.38, 0.24, 0.10]) for h in FOUR]
        self.papers, self.glows = papers, np.array(glows)
        ts = np.arange(0, T + 0.01, 0.5); path = np.array([self.track("pos", t) for t in ts])
        low = path[:, 1] < f["low_camera"]
        # homes: scattered over the lake, closer together near the camera's journey, none in its way or on a set place
        homes = []; keep = [np.array(k, float) for k in self.cfg.get("keep_out", [])]
        tries = 0
        while len(homes) < f["count"] and tries < 200000:
            tries += 1
            p = np.array([rng.normal(0, f["spread"]), rng.uniform(f["z_far"], f["z_near"])])
            if abs(p[0]) > f["half_width"]: continue
            if np.min(np.hypot(path[low, 0] - p[0], path[low, 2] - p[1])) < f["clear"]: continue
            if any(np.hypot(p[0] - k[0], p[1] - k[1]) < k[2] for k in keep): continue
            if homes and np.min(np.sum((np.asarray(homes) - p) ** 2, axis=1)) < f["apart"] ** 2: continue
            homes.append(p)
        homes = np.asarray(homes); n0 = len(homes)
        d = np.hypot(homes[:, None, 0] - path[None, :, 0], homes[:, None, 1] - path[None, :, 2]); j = d.argmin(axis=1)
        when = np.clip(ts[j] - rng.uniform(4, 22, n0), f["first_arrival"], f["last_arrival"])
        when = np.where(d[np.arange(n0), j] > 45, rng.uniform(f["first_arrival"], f["last_arrival"], n0), when)
        takes = np.clip(when - f["sets_off_after"] - rng.uniform(0, 12, n0), 28, 80)
        away = homes - np.stack([path[j, 0], path[j, 2]], axis=1); away /= np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-3)
        dirn = away * 0.7 + np.array([0.0, -1.0]) * rng.uniform(0.5, 1.2, (n0, 1))
        a = rng.uniform(-0.3, 0.3, n0); dirn = np.stack([dirn[:, 0] * np.cos(a) - dirn[:, 1] * np.sin(a), dirn[:, 0] * np.sin(a) + dirn[:, 1] * np.cos(a)], axis=1)
        dirn /= np.linalg.norm(dirn, axis=1, keepdims=True)
        come = dirn * (takes * rng.uniform(1.5, 2.3, n0))[:, None]
        size = rng.uniform(f["sizes"][0], f["sizes"][1], n0)
        share = np.array([f["cream_share"]] + [(1 - f["cream_share"]) / 4] * 4)
        paper = rng.choice(5, n0, p=share).astype(float)
        rows = []
        for i in range(n0):
            rows.append(dict(home=homes[i], size=size[i], paper=paper[i], arrive=when[i], takes=takes[i], come=come[i], hero=-1.0,
                             dark=rng.random() < f["dark_share"]))
        for s in self.cfg.get("placed", []):          # lanterns with a set place: the ring that gathers to listen
            c = np.array(s["at"], float); ang = rng.uniform(0, 6.283)
            rows.append(dict(home=c, size=s.get("size", 1.0), paper=float(s.get("paper", 0)), arrive=s["arrive"], takes=s.get("takes", 30.0),
                             come=np.array(s.get("from", [math.cos(ang) * 50, math.sin(ang) * 50]), float), hero=-1.0, dark=False))
        for i, h in enumerate(self.heroes):
            rows.append(dict(home=np.array(h["keys"][0]["at"], float), size=h.get("size", 1.0), paper=float(h.get("paper", 0)), arrive=-1000.0, takes=1.0,
                             come=np.zeros(2), hero=float(i), dark=False))
        n = len(rows); inst = np.zeros((n, 28))
        P = np.array([r["home"] for r in rows])
        inst[:, 0:2] = P; inst[:, 2] = [r["size"] for r in rows]; inst[:, 3] = rng.uniform(0.02, 1.0, n)
        inst[:, 4] = rng.uniform(0, 6.283, n); inst[:, 5] = rng.uniform(-0.05, 0.05, n); inst[:, 6] = rng.uniform(0, 6.283, n)
        inst[:, 7] = [r["paper"] for r in rows]
        inst[:, 8] = [r["arrive"] for r in rows]; inst[:, 9] = [r["takes"] for r in rows]; inst[:, 10:12] = [r["come"] for r in rows]
        inst[:, 12:14] = P; inst[:, 16:18] = P; inst[:, 19] = -1000.0
        inst[:, 20:23] = 1.0; inst[:, 23] = [r["hero"] for r in rows]; inst[:, 24:27] = 1.0
        # a share of them come with no flame, and are lit as the light is passed on
        dark = np.array([r["dark"] for r in rows]); lit = np.full(n, -1000.0); wlit = np.full(n, 1e6); jit = rng.uniform(0, 1, n)
        for w in self.cfg.get("waves", []):
            if w.get("lights", True):
                at = self.place(w["from"] if "from" in w else w["at"], w["t"])
                dd = np.hypot(P[:, 0] - at[0], P[:, 1] - at[1])
                ok = dd <= w.get("reach", 1e9)
                wlit[ok] = np.minimum(wlit[ok], (w["t"] + dd / w["speed"] + jit * w.get("scatter", 0.6))[ok])
        lit[dark & (wlit < 1e5)] = wlit[dark & (wlit < 1e5)]
        inst[:, 19] = lit
        self.shape(inst, rng, n0)
        self.inst = np.concatenate([inst,near_lanterns()])
        # small lights far across the lake
        m = f["far_count"]
        fx = rng.uniform(-f["far_half_width"], f["far_half_width"], m); fz = rng.uniform(f["far_z"], f["z_near"], m)
        inside = (np.abs(fx) < f["half_width"] * 0.8) & (fz > f["z_far"] + 30)
        fcol = self.glows[rng.choice(5, m, p=share)] * 0.6 + np.array([1.0, 0.8, 0.5]) * 0.4
        far = np.concatenate([np.stack([fx, fz, rng.uniform(0.7, 1.3, m), rng.uniform(0, 1, m)], axis=1), fcol,
                              rng.uniform(f["far_from"], f["far_until"], (m, 1))], axis=1)
        self.farpts = far[~inside]
        self.far = self.stage.ctx.vertex_array(self.p_far, [(self.stage.ctx.buffer(self.farpts.astype("f4").tobytes()), "4f 4f", "fa", "fb")], skip_errors=True)

    def emblem_lens(self):
        sh = self.cfg["shapes"]
        return self.lens(sh["mark_at"] + sh["mark_takes"], self.aspect, (0, 0))

    def on_water(self, lens, x, y, frac):
        """Where on the water a place of the emblem lies (emblem units: 1 high, y up), so that it is true to the lens."""
        u = np.asarray(x) * frac * 2 / lens.aspect; v = np.asarray(y) * frac * 2
        ray = lens.f[None] + lens.r[None] * (u * lens.tan * lens.aspect)[:, None] + lens.u[None] * (v * lens.tan)[:, None]
        s = -lens.pos[1] / ray[:, 1]
        return (lens.pos[None] + ray * s[:, None])[:, [0, 2]]

    def shape(self, inst, rng, n0):
        """Choose the lanterns that form the heart and then the emblem, and give each its place in both."""
        from p3d import brand
        sh = self.cfg["shapes"]; m = sh["count"]; c = np.array(sh["centre"], float); P = inst[:, 0:2]
        # every lantern that floats where the heart will lie, and a share of those round it (the rest stay as the lake of lights about it)
        s = sh["heart_height"] / 2.236
        hx = (P[:, 0] - c[0]) / (s * 1.12); hy = 0.118 - (P[:, 1] - c[1]) / (s * sh.get("heart_stretch", 1.2) * 1.12)
        inside = ((hx * hx + hy * hy - 1) ** 3 - hx * hx * hy ** 3 <= 0)
        # and those that would float under the end card's words: they go to the heart, so the words stand on clear water
        end = self.lens(self.cfg["output"]["seconds"], self.aspect, (0, 0)); x0, y0, x1, y1 = sh.get("card_clear", [0, 0, 0, 0])
        q = np.stack([P[:, 0], 0 * P[:, 0], P[:, 1]], axis=1) - end.pos; zc = q @ end.f
        sx = (0.5 + 0.5 * (q @ end.r) / (zc * end.tan * end.aspect)) * 1920; sy = (0.5 - 0.5 * (q @ end.u) / (zc * end.tan)) * 1080
        inside |= (zc > 1) & (sx > x0) & (sx < x1) & (sy > y0) & (sy < y1)
        inside[n0:] = False
        d = np.hypot(P[:, 0] - c[0], (P[:, 1] - c[1]) * 0.8); d[n0:] = 1e9; d[inside] = 1e9
        want = m - sum(1 for h in self.heroes if h.get("joins")) - int(inside.sum())
        ring = np.argsort(d)[:int(want * sh.get("from_among", 1.6))]
        who = list(np.flatnonzero(inside)) + list(rng.choice(ring, want, replace=False))
        who += [len(inst) - len(self.heroes) + i for i, h in enumerate(self.heroes) if h.get("joins")]
        who = np.array(who); m = len(who)
        # the heart: filled, lying on the water with its lobes away from the lens
        cand = np.stack([rng.uniform(-1.16, 1.16, 60000), rng.uniform(-1.02, 1.26, 60000)], axis=1)
        x, y = cand[:, 0], cand[:, 1]
        cand = cand[(x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0]
        pts, gap = spread_points(cand, m, math.sqrt(3.66 / m) * 1.05, rng)
        heart = np.stack([c[0] + pts[:, 0] * s, c[1] - (pts[:, 1] - 0.118) * s * sh.get("heart_stretch", 1.2)], axis=1)
        # the emblem: its two hearts, the globe and the branches, laid on the water so that the lens sees it true
        L = brand.logo_points(n=6000, seed=7)
        lx, ly, lc, lw, part = (np.asarray(L[k]) for k in ("x", "y", "rgb", "weight", "part"))
        o = rng.permutation(len(lx)); o = o[np.argsort(-(lw[o] + rng.random(len(o)) * 0.5), kind="stable")]
        epts, egap = spread_points(np.stack([lx[o], ly[o]], axis=1), m, 0.040, rng)
        idx = [int(np.argmin((lx - p[0]) ** 2 + (ly - p[1]) ** 2)) for p in epts]
        ecol = lc[idx].astype(float)
        if ecol.max() > 1.5: ecol = ecol / 255.0
        lens = self.emblem_lens(); frac = sh["emblem_frac"]
        emblem = self.on_water(lens, epts[:, 0], epts[:, 1], frac)
        gl_ = part == 3
        gc = np.array([lx[gl_].mean(), ly[gl_].mean()]); gr = float(np.sqrt(((lx[gl_] - gc[0]) ** 2 + (ly[gl_] - gc[1]) ** 2).max()))
        self.globe = (gc, gr)
        self.anchor = self.on_water(lens, np.array([0.0, 0.0, gc[0], 0.0]), np.array([0.5, -0.5, gc[1], 0.0]), frac)   # top, foot, globe, middle
        t1 = pair_up(P[who], heart); heart = heart[t1]
        t2 = pair_up(heart, emblem); emblem = emblem[t2]; ecol = ecol[t2]
        hue = np.clip(0.5 + (heart[:, 0] - c[0]) / (1.2 * s) + rng.normal(0, 0.12, m), 0, 1)[:, None]
        hcol = (1 - hue) * np.array([1.0, 0.50, 0.12]) + hue * np.array([1.0, 0.22, 0.30])       # the emblem's orange and rose
        inst[who, 12:14] = heart; inst[who, 14] = rng.uniform(0, sh.get("heart_spread", 6.0), m); inst[who, 15] = 1.0
        inst[who, 16:18] = emblem; inst[who, 18] = rng.uniform(0, sh.get("emblem_spread", 1.6), m)
        inst[who, 20:23] = ecol ** 2.2; inst[who, 24:27] = hcol
        self.actors = who
        print(f"shapes: heart spacing {gap * s:.2f} m, emblem spacing {egap:.3f} of its height", flush=True)

    def build_shore(self, stage):
        C = stage.ctx; rng = np.random.default_rng(21); rows = []
        for c in self.cfg.get("reeds", []):
            for _ in range(c["count"]):
                r = c["radius"] * math.sqrt(rng.random()); a = rng.uniform(0, 6.283)
                h = c.get("height", 2.0) * rng.uniform(0.55, 1.15)
                rows.append((c["at"][0] + r * math.cos(a), c["at"][1] + r * math.sin(a) * c.get("long", 1.0), h, rng.uniform(0, 6.283),
                             rng.uniform(0.05, 0.42), rng.uniform(0, 6.283), float(rng.random() < 0.22), rng.random()))
        self.n_reeds = len(rows)
        self.reeds = stage.mesh(self.p_reed, reed(), (np.array(rows, "f4").reshape(-1, 8), "4f 4f", "ra", "rb")) if rows else None
        self.rocks = stage.mesh(self.p_rock, rocks(self.cfg["rocks"])) if self.cfg.get("rocks") else None

    def setup_words(self, stage):
        from p3d import brand
        L = self.letters = lettering.Lettering(stage)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16)}
        for name, h in zip(NAMES, FOUR):
            c = rgb(h); cols[name.lower()] = tuple(0.92 * c / c.max() * 0.85 + 0.12)
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.blocks = {}
        for spec in self.cfg.get("words", []):
            b = lettering.Block(L, spec, cols, {"emblem": logo})
            if "glint" in spec: b.spec["_glint"] = cols[spec["glint"]]
            self.blocks[spec["id"]] = b
        self.emblem = L.picture(logo, 1.0)

    # ---- the values of a moment
    def ripples(self, t):
        act = [w for w in self.cfg.get("waves", []) if w["t"] <= t <= w["t"] + w.get("lasts", 14.0) and w.get("flash", 0.7) > 0]
        act = sorted(act, key=lambda w: -w["t"])[:6]
        R = np.zeros((6, 4), "f4"); V = np.zeros((6, 2), "f4")
        for i, w in enumerate(act):
            R[i, :2] = self.place(w["from"] if "from" in w else w["at"], w["t"]); R[i, 3] = w["t"]; V[i] = (w["speed"], w.get("flash", 0.7))
        return R, V

    def pulse(self, t):
        return float(sum(h[1] * math.exp(-(t - h[0]) / 0.30) for h in self.cfg.get("hits", []) if 0 <= t - h[0] < 2.0))

    def reading(self,t):
        # Keep the reading composition through the silent breath, including the moment
        # one boat gives the other room. The action itself moves across that settled lens.
        for cue in self.cfg["inscriptions"]:
            start,end=cue["start"],cue["end"]
            release=5.35 if cue["name"] in ("Greeting","Consideration") else 3.2
            if start-3. < t < end+release:
                k=kit.smooth(start-3.,start+.05,t)*(1.-kit.smooth(end-.05,end+release,t))
                return cue,k
        return None,0.

    def values(self, t):
        L, k, sh = self.look, self.cfg["lake"], self.cfg["shapes"]
        a = math.radians(k["glow_turn"])
        return {"t": t, "readingAir": self.reading(t)[1], "night": L("night", t), "glowAmt": L("glow_amount", t), "cloudAmt": k["cloud"],
                "skyProbe": 11, "sourceKey": self.source_key, "skyTop": tuple(L("sky_top", t)), "skyLow": tuple(L("sky_low", t)), "glowCol": tuple(L("glow", t)),
                "glowDir": (math.sin(a), 0.0, -math.cos(a)), "cloudCol": tuple(L("cloud", t)), "hillCol": tuple(L("hill", t)),
                "hazeCol": tuple(L("haze_colour", t)), "haze": L("haze", t), "waterCol": tuple(L("water", t)),
                "ambGain": L("ambient", t), "lightGain": k["near_light"], "poolGain": k["pool"] * L("pool", t), "reflGain": k["mirror"],
                "ripple": L("ripple", t), "level": L("level", t), "pulse": self.pulse(t), "heartTint": sh.get("heart_tint", 0.55),
                "heartT": sh["heart_at"], "heartDur": sh["heart_takes"], "emblemT": sh["emblem_at"], "emblemDur": sh["emblem_takes"],
                "formSize": sh.get("heart_lantern", 1.0), "emblemSize": sh.get("emblem_lantern", 0.6),
                "lightTex": 3, "reflTex": 4, "lightRect": self.rect}

    def lens(self, t, aspect, jitter):
        tr = self.track
        pos = np.asarray(tr("pos", t))
        look = np.asarray(tr("look", t))
        # At the first greeting, drift round to the stern to see the hands above the gunwale.
        # Travel back to the score camera before the lettering settles over the lake.
        encounter=kit.smooth(13.8,18.3,t)*(1.-kit.smooth(26.3,29.7,t))
        first=self.hero_at(self.names["first"],t)
        facing=first[2]
        person=np.array([first[0]-.90*np.sin(facing),1.23,first[1]-.90*np.cos(facing)])
        turn=-1.84-.72*kit.smooth(19.,26.4,t)
        distance=3.28+1.10*kit.smooth(21.4,26.4,t)
        close_eye=person+np.array([distance*np.sin(turn),.34+.23*kit.smooth(18.,24.,t),distance*np.cos(turn)])
        blend=lambda start,end: start+(end-start)*encounter
        arrival=self.hero_at(self.names["second"],t)
        friend=np.array([arrival[0]-.90*np.sin(arrival[2]),1.06,arrival[1]-.90*np.cos(arrival[2])])
        two_shot=.39*kit.smooth(22.9,26.0,t)
        close_look=person+(friend-person)*two_shot
        pos=blend(pos,close_eye); look=blend(look,close_look)
        fov=blend(tr("fov",t),37.)
        focus=blend(tr("focus",t),np.linalg.norm(close_eye-close_look))
        blur=blend(tr("blur",t),.52)
        roll=tr("roll",t)*(1.-encounter)
        cue,read=self.reading(t)
        if cue:
            here=self.place(cue["source"],t)
            other=self.place(cue["other"],t) if "other" in cue else here+[-2.4,-.4]
            mid=.53*here+.47*other
            settings={"Greeting":(-2.64,9.0), "Consideration":(-.56,11.),
                      "Respect":(-.38,12.8), "Concession":(.16,13.5)}
            azimuth,distance=settings[cue["name"]]
            azimuth+=.08*np.sin((t-cue["start"])*.089)
            distance+=.51*np.sin((t-cue["start"])*.099)
            distance=max(distance,1.32*np.linalg.norm(here-other)+3.)
            height=1.88
            eye=np.array([mid[0]+np.sin(azimuth)*distance,height,mid[1]+np.cos(azimuth)*distance])
            # Aim just over the far shore to leave the upper third to the writing.
            target=np.array([mid[0],height+.010*distance,mid[1]])
            if cue["name"]=="Concession":
                # Hold the lens back while the two hulls pass. Only after the turn do
                # we travel with the companion who went through the opening.
                follow=kit.smooth(150.,159.,t)
                shore_eye=np.array([2.2+.07*np.sin(t*.16),1.88,-175.8])
                shore_target=np.array([-.4,2.01,-191.4])
                eye=shore_eye+(eye-shore_eye)*follow
                target=shore_target+(target-shore_target)*follow
                distance=np.linalg.norm(eye-target)
            travel_arc=(cue["name"]=="Greeting" and t>cue["end"]-.05) or cue["name"]=="Consideration"
            if travel_arc and 0.<read<1.:
                # Orbit the actor instead of taking a chord through their lantern when
                # changing the side of the lake. Keep a finite focus distance throughout.
                a=pos-look
                b=eye-target
                angle_a=np.arctan2(a[0],a[2])
                angle_b=np.arctan2(b[0],b[2])
                angle_change=np.arctan2(np.sin(angle_b-angle_a),np.cos(angle_b-angle_a))
                angle=angle_a+angle_change*read
                radius=(1.-read)*np.hypot(a[0],a[2])+read*np.hypot(b[0],b[2])
                lift=.52*np.sin(np.pi*read)*abs(angle_change)
                look=look+(target-look)*read
                pos=look+[np.sin(angle)*radius,(1.-read)*a[1]+read*b[1]+lift,np.cos(angle)*radius]
            else:
                pos=pos+(eye-pos)*read
                look=look+(target-look)*read
            fov+=(39.-fov)*read
            focus+=(distance-focus)*read
            blur+=(.46-blur)*read
            roll*=1.-read
        pos,look,fov,focus,blur,roll=flight(self,t,pos,look,fov,focus,blur,roll)
        return kit.Lens(pos,look,fov,focus,blur,aspect,roll=roll,
                        near=.15,far=4000.,jitter=(0.,0.))

    def project(self, lens, xz):
        c = np.array([xz[0], 0.0, xz[1]]) - lens.pos; z = c @ lens.f
        return np.array([0.5 + 0.5 * (c @ lens.r) / (z * lens.tan * lens.aspect), 0.5 + 0.5 * (c @ lens.u) / (z * lens.tan)])

    def draw(self, stage, lens, t, mirror):
        self.sky_probe.use(11)
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens, mirror); target = C.fbo
        hp = np.zeros((10, 4), "f4"); hs = np.zeros(10, "f4")
        for i in range(len(self.heroes)):
            h = self.hero_at(i, t); hp[i] = h[:4]; hs[i] = h[4]
        R, V = self.ripples(t)
        for p in (self.p_lant, self.p_halo, self.p_map):
            p["heroP"].write(hp.tobytes()); p["heroS"].write(hs.tobytes()); p["ripples"].write(R.tobytes()); p["rippleV"].write(V.tobytes())
        n = len(self.inst)
        if mirror < 0:                               # the map of light on the water, once for each moment
            self.light_fbo.use(); self.light_fbo.clear(0, 0, 0, 1)
            C.disable(gl.DEPTH_TEST); C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE)
            kit.put(self.p_map, **v)
            self.splats.render(gl.TRIANGLES, vertices=6, instances=n)
            C.disable(gl.BLEND); target.use()
        self.light.use(3); stage.mirror_tex.use(4)
        C.disable(gl.DEPTH_TEST)
        # the painted sky and hills stay in focus: they are soft already, and a small lens blur on the hard line of the
        # hills made it jump a few pixels on some frames (171 one-frame faults in the first full render)
        kit.put(self.p_sky[0], skyDist=float(lens.focus), **v, **lv); self.p_sky[1].render(vertices=3)
        C.enable(gl.DEPTH_TEST)
        if mirror > 0:
            sh = self.cfg["shapes"]; gg = self.look("globe", t); globe = (0.5, 0.5, 0.1)
            if gg > 0.002:
                a = self.project(lens, self.anchor[0]); b = self.project(lens, self.anchor[1]); g = self.project(lens, self.anchor[2])
                globe = (float(g[0]), float(g[1]), float(abs(a[1] - b[1]) * self.globe[1] * sh.get("globe_size", 1.0)))
            kit.put(self.p_water, res=(stage.W, stage.H), globe=globe, globeGain=gg, globeCol=tuple(self.cfg["lake"]["globe_colour"]), **v, **lv)
            self.water.render()
        kit.put(self.p_lant, **v, **lv)
        self.lanterns.render(instances=n)
        if t < self.cfg["shapes"]["heart_at"]:
            self.fittings.render(instances=self.fitting_count)
        for prog, vao, count in ((self.p_reed, self.reeds, self.n_reeds), (self.p_rock, self.rocks, 0)):
            if vao is not None:
                kit.put(prog, **v, **lv)
                vao.render(instances=count) if count else vao.render()
        self.companions.draw(self, lens, t, mirror)
        self.trails.draw(lens,t,mirror)
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target.depth_mask = False
        self.trails.glow(lens,t,mirror)
        k = self.cfg["lake"]
        kit.put(self.p_halo, haloGain=k["halo"], **v, **lv)
        self.halos.render(gl.TRIANGLES, vertices=6, instances=n)
        C.enable(gl.PROGRAM_POINT_SIZE)
        px = stage.H / (2 * lens.tan)
        kit.put(self.p_far, pxScale=px, farGain=k["far"] * self.look("far", t), **v, **lv)
        self.far.render(gl.POINTS, vertices=len(self.farpts))
        if mirror > 0:
            kit.put(self.p_dust, pxScale=px, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5,
                    dustCol=tuple(k["dust_colour"]), dustGain=k["dust"] * (0.25 + 0.75 * v["level"]) * self.look("far", t), **v, **lv)
            self.dust.render(gl.POINTS, vertices=self.n_dust)
        for c in self.cfg.get("comets", []):
            if c["t"] - 0.1 <= t <= c["t"] + c["takes"] + c.get("life", 2.0) * 1.4:
                a2, b2 = self.place(c["from"], c["t"]), self.place(c["to"], c["t"] + c["takes"])
                a3 = np.array([a2[0], c.get("height", 0.55) * mirror, a2[1]]); b3 = np.array([b2[0], c.get("height", 0.55) * mirror, b2[1]])
                mid = (a3 + b3) / 2 + np.array([0, c.get("lift", 0.9) * mirror, 0])
                kit.put(self.p_spark, mode=0.0, p0=tuple(a3), p1=tuple(mid), p2=tuple(b3), t0=c["t"], dur=c["takes"], life=c.get("life", 2.0),
                        spread=c.get("spread", 0.25), pxScale=px, tone=tuple(self.glows[c.get("paper", 0)] * c.get("gain", 1.0)), **v, **lv)
                self.sparks.render(gl.POINTS, vertices=int(self.n_sparks * 0.5))
        for b in self.cfg.get("bursts", []):
            if b["t"] <= t <= b["t"] + b.get("life", 4.0) + 0.6:
                at = self.place(b["at"], b["t"])
                kit.put(self.p_spark, mode=1.0, p0=(float(at[0]), b.get("height", 0.7) * mirror, float(at[1])), t0=b["t"], life=b.get("life", 4.0),
                        spread=b.get("speed", 2.0) * (1.0 if mirror > 0 else 1.0), pxScale=px, tone=tuple(self.glows[b.get("paper", 0)] * b.get("gain", 1.0)), **v, **lv)
                if mirror > 0:
                    self.sparks.render(gl.POINTS, vertices=int(self.n_sparks * b.get("share", 1.0)))
        C.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
        self.inscriptions.draw(self, lens, t, mirror)
        target.depth_mask = True; C.disable(gl.BLEND)

    def over(self, stage, t):
        """The lettering and the emblem, laid sharp over the picture."""
        L = self.letters; L.exposure = self.track("exposure", t)
        sh = self.cfg["shapes"]
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        if t > 237.8:
            kit.put(self.card_field[0], arrive=kit.smooth(237.8,241.9,t))
            self.card_field[1].render(vertices=3)
        if show > 0:
            # the emblem lies where the lanterns made it, then rises to its place on the end card
            lens = self.lens(min(t, sh["card_at"]), L.aspect, (0, 0))
            a = self.project(lens, self.anchor[0]); b = self.project(lens, self.anchor[1]); m = self.project(lens, self.anchor[3])
            h = abs(a[1] - b[1]) * 1080; x = m[0] * 1080 * L.aspect; y = (1 - (a[1] + b[1]) / 2) * 1080
            k = kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t)
            cx, cy, ch = sh["card"]
            x, y, h = x + (cx - x) * k, y + (cy - y) * k, h + (ch - h) * k
            w = h * self.emblem["w"]
            glow = 1.0 + sh.get("mark_glow", 0.5) * math.exp(-((t - sh["mark_at"] - sh["mark_takes"]) / 1.2) ** 2)
            L.put(self.emblem, x - w / 2, y - h / 2, colour=(glow, glow, glow), alpha=float(show), w=w, h=h)
        for b in self.blocks.values():
            b.draw(t, self.blocks)

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}


if __name__ == "__main__":
    kit.render("s07", Lake)
