"""God Bless You! Dew, thin-film bubbles and rising light in a mountain meadow."""

from bisect import bisect_right
import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

import kit
from flight_path import directed
from s05_flight_score import ROUTES, PALETTE, HOLDS, PAGES, TRAVELING
from stars import NAMES, NINE, rgb
from s05_people import MeadowPeople

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
from p3d import brand


WATERLINE = -.57
SHADOW_SIZE = 1536


# The slopes frame the meadow with several ridgelines and leave a gap for the rising sun.
SUMMITS = [
    (-76, -118, 24, 39, 44), (72, -153, 33, 45, 53),
    (-133, -202, 62, 52, 72), (-64, -240, 46, 42, 73), (128, -214, 61, 50, 69),
    (-217, -299, 118, 66, 65), (-128, -341, 105, 53, 82),
    (113, -319, 93, 45, 72), (228, -347, 143, 70, 86),
    (-320, -477, 190, 115, 135), (-187, -527, 151, 73, 104),
    (183, -510, 155, 88, 103), (322, -491, 207, 95, 114),
]


def creek(z):
    centre = 3.5 + 6.7*np.sin(.036*z+.84) + 3.4*np.sin(.079*z-.51) + .036*(-z)
    width = 1.1+.56*np.sin(z*.053+1.8)+.38*np.sin(z*.113+1.7)
    return centre, width


def ground(x, z):
    h = (.50*np.sin(.12*x+.10*z) + .27*np.cos(.23*x-.17*z)
         + .14*np.sin(.41*x+.23*z) + .47*np.sin(.052*z))
    # A hollow runs down the centre, with rounded shoulders on either side.
    axis = 4.7*np.sin(z*.044)+2.0*np.sin(z*.14)
    h += 2.8*(1-np.exp(-((x-axis)/16)**2))*(.72+.28*np.cos(z*.037))
    mass = np.zeros_like(h)
    for cx, cz, height, wx, wz in SUMMITS:
        u, v = (x-cx)/wx, (z-cz)/wz
        ridged = (1+.093*np.cos(u*6+v*3)+.058*np.sin(u*13-v*5)
                  +.023*np.sin(u*21+v*13))
        mass = np.maximum(mass, height*np.exp(-(u*u+v*v))*ridged)
    rounded = h + mass*kit.smooth(55, 112, -np.asarray(z))
    c,w = creek(z)
    wet = np.abs(x-c)/w
    waterline = WATERLINE
    flooded = (1-kit.smooth(1.0,2.45,wet))*(1-kit.smooth(151,195,-np.asarray(z)))
    return rounded*(1-flooded)+(waterline+.009*np.sin(x*.92+z*.64))*flooded


def sphere(rings, sides):
    a = np.linspace(-np.pi / 2, np.pi / 2, rings)
    return kit.lathe([np.stack([np.cos(a), np.sin(a)], axis=1)], sides)


def terrain():
    x = np.unique(np.r_[np.linspace(-550,-62,114), np.linspace(-62,-22,56), np.linspace(-22,22,201), np.linspace(22,62,56), np.linspace(62,550,114)])
    z = np.unique(np.r_[np.linspace(-760,-130,179), np.linspace(-130,24,267)])
    x, z = np.meshgrid(x, z, indexing="ij")
    return kit.sheet(np.stack((x, ground(x,z), z), axis=-1), facing=(0, 950, 0))


def glass_heart():
    """Loft the heart's outline into two rounded faces and join them at the rim."""
    angle = np.linspace(0.,math.tau,89)
    x = np.sin(angle)**3
    y = (13*np.cos(angle)-5*np.cos(2*angle)-2*np.cos(3*angle)-np.cos(4*angle)+2.5)/16.
    radius = np.sin(np.linspace(.018,math.pi/2,13))[:,None]
    depth = .24*np.sqrt(np.maximum(1-radius**2,0.))
    xx,yy = radius*x,radius*y
    zz = depth*np.ones_like(xx)
    return kit.join([kit.sheet(np.stack((xx,yy,side*zz),axis=-1),facing=(0.,0.,side*2.))
                     for side in (1.,-1.)])


def petal(a, detail):
    u, v = np.meshgrid(np.linspace(0, 1, 10 if detail else 3),
                       np.linspace(-1, 1, 7 if detail else 3), indexing="ij")
    length = .281 + .017*np.sin(a*9) + .018*np.cos(a*3)
    d = .092 + length*u - .042*v*v*u**6
    profile = np.sin(np.pi*(.052+.745*u))**.67
    w = (.052+.005*np.sin(a*7))*profile*v
    y = (.829 - .018*u + .028*u**4 - .012*v*v*np.sin(np.pi*u)
         + .013*np.sin(a*5)*u + .0019*np.cos(v*14+u*2)*np.sin(np.pi*u))
    return kit.sheet(np.stack([np.cos(a)*d - np.sin(a)*w, y,
                               np.sin(a)*d + np.cos(a)*w], axis=-1),
                     mat=1, uv=np.stack((u, v*.5+.5), axis=-1), facing=(0, 3, 0))


def leaf(a, y0, length):
    u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 3), indexing="ij")
    span = length*u
    w = .06 * v * np.sin(np.pi*u)**.8
    y = y0 + .115*np.sin(u*1.92) - .17*u**3 - .04*np.abs(v)*np.sin(np.pi*u)
    return kit.sheet(np.stack([.047 + np.cos(a)*span - np.sin(a)*w, y,
                               np.sin(a)*span + np.cos(a)*w], axis=-1),
                     mat=3, uv=np.stack((u, v*.5+.5), axis=-1), facing=(0, 3, 0))


def daisy(detail):
    stalk = np.array([(0,0,0),(.012,.18,0),(.043,.36,.012),
                      (.064,.57,.012),(.037,.74,0),(0,.83,0)])
    parts = [kit.tube(stalk if detail else stalk[[0,2,5]], .014 if detail else .019, 6 if detail else 4)]
    petals = 23 if detail else 10
    parts.extend(petal(n * math.tau / petals, detail) for n in range(petals))
    parts += [kit.lathe([np.array([(.10,.805),(.119,.83),(.103,.873),(.061,.903),(.001,.914)])],
                        16 if detail else 8, mat=2)]
    parts.extend([leaf(1.1,.36,.28), leaf(3.8,.53,.235)] if detail else [leaf(2.2,.46,.22)])
    if detail:
        # The disc is packed with individual raised florets on a golden-angle spiral.
        bud = kit.lathe([np.array([(.004,0),(.009,.009),(.006,.017),(.001,.019)])], 5, mat=2)
        for n in range(92):
            r = .108 * math.sqrt((n + .5)/92)
            a = n * 2.39996323
            parts.append(kit.move(bud, (r*math.cos(a), .905-.058*(r/.11)**2, r*math.sin(a))))
    return kit.join(parts)


def grass():
    parts = []
    for n in range(5):
        a = n * 2.39996323
        u, v = np.meshgrid(np.linspace(0, 1, 4), [-1, 1], indexing="ij")
        d = .06 + (.21+.035*n)*u**1.8
        w = v * .024 * (1-.98*u)
        y = (.29+.055*n)*u - .074*u**3
        parts.append(kit.sheet(np.stack([np.cos(a)*d - np.sin(a)*w, y,
                                         np.sin(a)*d + np.cos(a)*w], axis=-1), mat=4,
                               uv=np.stack((u, v*.5+.5), axis=-1), facing=(0, 2, 0)))
    return kit.join(parts)


def orchard_tree():
    """A low, bifurcating fruit tree with pointed leaves and five cupped petals per blossom."""
    rng=np.random.default_rng(526)
    root=np.array([0.,0.,0.])
    fork=np.array([-.11,.85,.0])
    wood=[kit.tube([root,(-.045,.43,.035),fork],.075,8,mat=6)]
    blades=[]
    a=np.linspace(0,math.tau,7)
    for branch in range(9):
        angle=branch*2.399963
        ray=np.array([math.cos(angle),0.,math.sin(angle)])
        side=np.array([-ray[2],0.,ray[0]])
        shoulder=fork+ray*(.26+.18*rng.random())+np.array([0.,.42+.22*rng.random(),0.])
        tip=shoulder+ray*(.31+.32*rng.random())+np.array([0.,.24+.26*rng.random(),0.])
        wood.append(kit.tube([fork,shoulder,tip],.024,6,mat=6))
        for q in range(7):
            bud=shoulder+(tip-shoulder)*rng.uniform(.05,.98)
            lean=side*rng.uniform(-.43,.43)+ray*.16
            end=bud+lean+np.array([0.,rng.uniform(.13,.41),0.])
            wood.append(kit.tube([bud,(bud+end)/2+ray*.02,end],.007,4,mat=6))
            for j in range(8):
                foot=end+lean*rng.uniform(-.24,.58)+rng.normal(0,.085,3)
                blade=ray*.084+side*rng.uniform(-.11,.11)+[0,-.05,0]
                mid=foot+blade*.56
                points=np.array([[foot,foot+blade*.02],[mid-side*.033,mid+side*.033],
                                 [foot+blade,foot+blade*1.01]])
                blades.append(kit.sheet(points,mat=7,facing=(0,4,0)))
                if j%2==0:
                    for petal_no in range(5):
                        u=petal_no*math.tau/5+.38*q
                        pet=np.array([math.cos(u),.50,math.sin(u)])*.053
                        wing=np.array([-math.sin(u),0.,math.cos(u)])*.022
                        centre=foot+pet*.60
                        petal=np.array([[foot,foot+.012*pet],[centre-wing,centre+wing],
                                        [foot+pet-wing*.28,foot+pet+wing*.28]])
                        blades.append(kit.sheet(petal,mat=8,facing=(0,4,0)))
    return kit.join(wood+blades)


AIR = kit.NOISE + """
uniform float time, level, warm, mist, pastel, prism, gates;
uniform vec3 eye, sun, palette[9];
uniform vec2 prismOrigin,letterGround;
uniform vec3 letterHue;
uniform float letterLight;
float sq(float x){return x*x;}
vec3 surfaceNormal(vec3 n){
    return dot(n,n)>1.e-10 ? normalize(n) : vec3(0.,1.,0.);
}
vec3 airLow(){return mix(mix(vec3(.105,.185,.235),vec3(.68,.48,.28),warm),
                         vec3(.80,.55,.57),pastel);}
vec3 airTop(){return mix(mix(vec3(.027,.071,.139),vec3(.115,.29,.47),warm*.84),
                         vec3(.39,.59,.75),pastel);}
vec3 skyColour(vec3 d){
    float h = max(d.y,0.);
    float s = max(dot(d,sun),0.);
    vec3 sky = mix(airLow(),airTop(),pow(smoothstep(0.,.50,h),.43));
    float aureole = pow(s,16.)*.24+pow(s,140.)*.43;
    float disc = smoothstep(.99943,.99965,s);
    sky += vec3(1.,.48,.20)*(aureole*(.15+.66*warm)+disc*(.28+1.65*warm))*(1.-.72*pastel);
    float eventide=smoothstep(123.,142.,time);
    vec3 dusk=mix(vec3(.16,.065,.10),vec3(.015,.023,.092),smoothstep(-.01,.39,h));
    dusk+=vec3(.41,.16,.085)*aureole;
    return mix(sky,dusk,eventide*.91)*level;
}
// Light crosses the same window in the cloud layer before it reaches plants or valley mist.
float opening(vec3 p){
    vec2 c = p.xz + sun.xz*(44.-p.y)/max(.10,sun.y);
    float edge = sin(c.y*.044+c.x*.046)*5. + 3.*sin(c.y*.12+c.x*.082);
    float broad = (1.-smoothstep(4.,11.,abs(c.x-10.+edge)));
    float slit = (1.-smoothstep(1.,4.8,abs(c.x+19.-edge*.59)));
    float beyond = (1.-smoothstep(2.5,7.,abs(c.x-41.+edge*.58)));
    return (.08+.92*clamp(broad+slit*.86+beyond*.71,0.,1.))*gates;
}
vec3 distanceFog(vec3 col, vec3 p){
    vec3 d = p-eye;
    float dist = length(d);
    float low = exp(-max(p.y-1.,0.)*.13);
    float bands = .40+.60*noise2(p.xz*.064+vec2(time*.035,1.2));
    float density = (.00097 + .00064*mist)*dist + .0052*mist*min(dist,115.)*low*bands;
    density *= mix(1.,.64,prism)*(1.+.59*pastel);
    vec3 veil = mix(airLow(),airTop(),.43+.31*max(normalize(d).y,0.)) * level;
    return mix(col,veil,1.-exp(-density));
}
vec3 meadowLight(vec3 p){
    vec2 wordFalloff=(p.xz-letterGround)*vec2(.32,.21);
    vec3 spill=letterHue*letterLight*exp(-dot(wordFalloff,wordFalloff));
    vec3 tint=vec3(0.);
    if(prism<.008 || length(p.xz-prismOrigin)>55.) return spill;
    for(int i=0;i<9;i++){
        float j=float(i);
        vec2 c=prismOrigin+vec2((j-4.)*3.7 + sin(time*.40+j)*2.6, -mod(j*7.7,24.));
        vec2 q=p.xz-c;
        vec2 d=vec2(q.x*.62+q.y*.115,q.y*.25);
        float r=length(d);
        float arc=exp(-sq((r-.68)*2.5));
        float ripple=.38+.62*pow(.5+.5*cos(r*12.-time*1.75+j),2.);
        float w=arc*ripple*(.55+.45*sin(j*2.+time*.46));
        tint+=palette[i]*w;
    }
    return min(tint,vec3(1.))*prism*1.85+spill;
}
"""


SKY = """#version 330
in vec2 uv; out vec4 o;
uniform vec3 fw,rt,up;
uniform float tanfov,aspect,skyDist;
uniform sampler3D vapour;
""" + AIR + """
float mass(vec3 p){
    vec3 q=p*vec3(.0041,.009,.0049)+vec3(.085+time*.00039,0.,.27-time*.00047);
    vec3 broad=texture(vapour,q*.70).rgb;
    vec3 small=texture(vapour,q*2.6+vec3(.23,.07,.31)).rgb;
    float bank = .128*sin(p.x*.022+p.z*.012+.31)+.073*cos(p.z*.021-p.x*.018);
    float cut = p.x-16.+sin(p.z*.015)*14.;
    float vault = .32*exp(-sq(cut/26.))*gates*exp(-sq((p.z+270.)/305.));
    float shelf = 45.+59.*smoothstep(.44,.83,broad.r*.68+broad.g*.32+bank);
    float edge=smoothstep(29.,45.,p.y)*(1.-smoothstep(shelf-19.,shelf,p.y));
    float den=broad.r*.72+broad.g*.15+small.g*.13+bank-vault-.435;
    float lace=small.b*.67+texture(vapour,q*6.3).r*.33;
    den-=(1.-lace)*.107*(1.-smoothstep(.035,.32,den));
    return max(0.,den*edge*3.0);
}
void main(){
    vec2 q=uv*2.-1.;
    vec3 d=normalize(fw+tanfov*(q.x*aspect*rt+q.y*up));
    vec3 sky=skyColour(d);
    // The pearlescent arc is in celestial coordinates. Cloud transmittance and the
    // ridgeline naturally occlude its filaments as the camera travels.
    vec2 chart=vec2(atan(d.x,-d.z),asin(clamp(d.y,-1.,1.)));
    float loop=.31+.105*sin(chart.x*2.3-.46);
    float h=chart.y-loop;
    float drift=texture(vapour,vec3(chart*.70+vec2(.28,.61),.31)).r;
    float fine=texture(vapour,vec3(chart*1.7+vec2(.09,.43),.52)).g;
    float wide=exp(-h*h*33.);
    float lace=exp(-abs(h-.050*(drift-.5)-.012*sin(chart.x*13.))*46.);
    sky=mix(sky,sky*vec3(.59,.65,.95)+vec3(.033,.021,.077)*level,wide*.72);
    sky+=vec3(.31,.139,.114)*(wide*drift*drift*.63+lace*fine*.46)*level;
    vec2 heavens=chart*162., cell=floor(heavens);
    float dotSeed=fract(sin(dot(cell,vec2(15.69,77.19)))*43758.5453);
    vec2 delta=fract(heavens)-(.24+.52*vec2(dotSeed,fract(dotSeed*81.6)));
    float star=exp(-dot(delta,delta)*83.)*smoothstep(.971,.995,dotSeed);
    sky+=vec3(1.28,.90,.61)*star*(.36+.64*wide)*smoothstep(.045,.12,d.y);

    float eventide=smoothstep(123.,142.,time);
    float dust=texture(vapour,vec3(chart*.94+vec2(.42,.17),.38)).r;
    float secondVeil=exp(-abs(h+.13+drift*.09)*12.)*smoothstep(.34,.76,dust);
    sky+=eventide*(vec3(.20,.084,.23)*wide*fine+vec3(.18,.15,.41)*secondVeil+vec3(.75,.50,.27)*star);
    if(d.y>.025){
        float a=max(0.,(35.-eye.y)/d.y);
        float b=min(880.,(121.-eye.y)/d.y);
        if(b>a){
            float ds=(b-a)/18.;
            vec3 integrated=vec3(0.);
            float trans=1.;
            float sunward=max(dot(d,sun),0.);
            for(int i=0;i<18;i++){
                vec3 p=eye+d*(a+(float(i)+.5)*ds);
                float den=mass(p);
                if(den>.004){
                    float ahead=mass(p+sun*23.)*.68+mass(p+sun*48.)*.32;
                    float edge=clamp((den-ahead)*5.5+.12,0.,1.);
                    float sunlit=exp(-ahead*7.1)*(.31+.69*edge);
                    float alpha=1.-exp(-den*.080*ds);
                    vec3 shadow=mix(vec3(.037,.072,.122),vec3(.169,.122,.165),warm*.63);
                    vec3 rim=mix(vec3(.36,.47,.61),vec3(1.32,.83,.49),warm);
                    vec3 c = shadow + rim*sunlit*(.43 + .63*pow(sunward,6.));
                    c=mix(c,vec3(.77,.58,.66)+c*.26,pastel*.75);
                    c=mix(c,c*vec3(.47,.37,.68)+vec3(.029,.016,.044)*sunlit,eventide*.90);
                    integrated+=trans*alpha*c*level;
                    trans*=1.-alpha;
                    if(trans<.009) break;
                }
            }
            sky=mix(sky,sky*trans+integrated,smoothstep(.025,.11,d.y));
        }
    }
    o=vec4(clamp(sky,0.,24.),max(skyDist,.05));
}
"""

BACKDROP = """#version 330
in vec2 uv; out vec4 o;
uniform sampler2D cloud;
void main(){o=texture(cloud,uv);}
"""

SHAFTS = """#version 330
in vec2 uv; out vec4 o;
uniform vec3 fw,rt,up;
uniform float tanfov,aspect;
uniform sampler2D terrainDepth;
""" + AIR + """
void main(){
    vec2 q=uv*2.-1.;
    vec3 d=normalize(fw+tanfov*(q.x*aspect*rt+q.y*up));
    float distance=min(texture(terrainDepth,uv).a/max(.32,dot(d,fw)),185.);
    float sum=0.;
    for(int i=0;i<12;i++){
        float x=(float(i)+.5)/12.;
        float k=distance*pow(x,1.45);
        vec3 p=eye+d*k;
        float silk = .68+.32*noise2(p.xz*.062+vec2(p.y*.12+time*.042,p.y*.047));
        float veils=exp(-sq((p.y-2.)*.12))*.51+exp(-max(p.y,0.)*.026)*.14;
        sum += pow(opening(p),3.0)*silk*veils*smoothstep(4.,19.,k);
    }
    float angle = .23+.77*pow(max(dot(d,sun),0.),4.);
    float bead = 1.-exp(-sum*distance*.00355);
    vec3 c=mix(vec3(.57,.69,.87),vec3(1.0,.655,.305),warm*.94);
    float onRight=.24+.76*smoothstep(-.48,.42,q.x);
    o=vec4(c*bead*angle*onRight*level*(1.-.83*pastel),0.);
}
"""


TITLE_AIR = """#version 330
in vec2 uv;
out vec4 o;
uniform float opening, closing, warmth;
void main(){
    vec2 p = vec2(uv.x-.5,.5-uv.y);
    // Edge-free cloud shade for the ivory letters, then a lighter veil for the ink card.
    vec2 shade = vec2(p.x/.29,(p.y+.01+p.x*.09)/.40);
    vec2 veil = vec2(p.x/.32,(p.y-.04+p.x*.11)/.45);
    float dusk = opening*.27*exp(-dot(shade,shade)*1.72);
    float dawn = closing*(.40+.29*exp(-dot(veil,veil)*1.38));
    vec3 cool = mix(vec3(.023,.051,.084),vec3(.053,.061,.078),warmth);
    vec3 mist = vec3(.009,.014,.038);
    o = vec4(cool*dusk+mist*dawn,dusk+dawn);
}
"""


MEADOW_VERTEX = """#version 330
in vec3 pos,nrm;
in vec2 st;
in float mat;
in vec4 root;
in vec2 seed;
uniform mat4 vp;
uniform float time,waterline;
uniform int terrainPass, reflected;
out vec3 p,N;
out vec2 uv;
flat out float kind,variant;
void main(){
    p=pos; N=nrm; uv=st; kind=mat; variant=seed.y;
    if(terrainPass==1){kind=5.; variant=0.;}
    else{
        float c=cos(seed.x),s=sin(seed.x);
        mat2 spin=mat2(c,-s,s,c);
        p.xz=spin*p.xz;
        N.xz=spin*N.xz;
        float tilt=(seed.y-.5)*.44;
        p.x += p.y*sin(seed.x)*tilt;
        p.z += p.y*cos(seed.x)*tilt;
        vec3 tilted=N+vec3(N.y*sin(seed.x),0.,N.y*cos(seed.x))*tilt;
        N=dot(tilted,tilted)>1.e-10 ? normalize(tilted) : vec3(0.,1.,0.);
        float wind=sin(time*1.16+root.x*.48+root.z*.17)
                   +.32*sin(time*2.15+root.z*.88+seed.x);
        p.xz+=p.y*p.y*vec2(.072,.041)*wind*(kind>=6. ? .13 : 1.);
        p=p*root.w+root.xyz;
    }
    vec3 projected=p;
    if(reflected==1) projected.y=2.*waterline-p.y;
    gl_Position=vp*vec4(projected,1.);
}
"""


MEADOW_FRAGMENT = """#version 330
in vec3 p,N;
in vec2 uv;
flat in float kind,variant;
out vec4 o;
uniform vec3 fw;
uniform mat4 lightVP;
uniform int reflected;
uniform float waterline;
uniform vec2 viewport;
uniform sampler2DShadow shad;
uniform sampler2D reflectionPlate;
""" + AIR + """
float sunlight(vec3 p,vec3 n){
    vec4 light=lightVP*vec4(p+n*.016,1.);
    vec3 q=.5+.5*light.xyz;
    if(any(lessThan(q,vec3(.003)))||any(greaterThan(q,vec3(.997)))) return 1.;
    vec2 b=vec2(.00087,.00106);
    float sh=texture(shad,vec3(q.xy,q.z-.00046))*.32;
    sh+=texture(shad,vec3(q.xy+vec2(b.x,b.y),q.z-.00046))*.17;
    sh+=texture(shad,vec3(q.xy+vec2(-b.x,-b.y),q.z-.00046))*.17;
    sh+=texture(shad,vec3(q.xy+vec2(-b.y,b.x),q.z-.00046))*.17;
    sh+=texture(shad,vec3(q.xy+vec2(b.y,-b.x),q.z-.00046))*.17;
    vec3 border=min(q,1.-q);
    float inside=smoothstep(.006,.092,min(border.x,border.y));
    return mix(1.,sh,inside);
}
float creekCentre(float z){
    return 3.5+6.7*sin(.036*z+.84)+3.4*sin(.079*z-.51)-.036*z;
}
float creekWidth(float z){
    return 1.1+.56*sin(z*.053+1.8)+.38*sin(z*.113+1.7);
}
vec3 creekReflection(vec3 p, vec3 V, vec3 other, float share){
    float wave=sin(p.z*6.8+p.x*2.7+time*2.1)*.027+sin(p.z*13.-p.x*8.+time*3.1)*.010;
    float cross=cos(p.x*4.5-p.z*4.7-time*1.62)*.033+sin(p.x*14.+p.z*15.+time*3.6)*.009;
    vec3 n=normalize(vec3(cross,1.,wave));
    vec3 r=reflect(-V,n);
    vec2 st=gl_FragCoord.xy/viewport;
    float distance=length(p-eye);
    vec2 bend=vec2(cross*1.28,wave)*mix(.23,.069,smoothstep(8.,120.,distance));
    vec3 reflectance=texture(reflectionPlate,st+bend).rgb*.77;
    reflectance+=texture(reflectionPlate,st+bend*1.34+vec2(.0009,-.0009)).rgb*.23;
    float sunspot=max(dot(r,sun),0.);
    vec3 gold=mix(vec3(.51,.66,1.),vec3(1.8,.93,.38),warm);
    reflectance+=gold*opening(p)*(.25*pow(sunspot,45.)+1.40*pow(sunspot,240.))*level;
    float fresnel=pow(1.-clamp(dot(V,n),0.,1.),3.8);
    float bed=noise2(p.xz*13.)+.36*noise2(p.xz*32.8);
    vec3 base=vec3(.017,.055,.049)*(.57+.56*bed)*level;
    vec3 water=mix(base,reflectance,.31+.69*fresnel)+meadowLight(p)*.095*fresnel;
    return mix(other,water,share*share*(3.-2.*share));
}
void main(){
    if(reflected==1 && p.y<waterline+.013) discard;
    vec3 n=surfaceNormal(N);
    if(n.y<0. && kind>.5 && kind<1.5) n=-n;
    if(kind>.5 && kind<1.5){
        vec3 Ndetail=vec3(.038*sin(uv.y*85.+uv.x*14.),0.,.023*cos(uv.x*64.));
        n=normalize(n+Ndetail);
    }
    if(kind>4.5 && kind<5.5){
        float high=smoothstep(0.,19.,p.y);
        vec2 rocky=p.xz*.83+vec2(.31,.73)*p.y;
        float centre=noise2(rocky);
        vec2 slope=vec2(noise2(rocky+vec2(.069,0.)),noise2(rocky+vec2(0.,.069)))-centre;
        n=normalize(n+vec3(slope.x,0.,slope.y)*(.39+high*1.8));
    }
    vec3 V=normalize(eye-p);
    vec3 halfway=V+sun;
    halfway*=inversesqrt(max(dot(halfway,halfway),1.e-6));
    float diffuse=max(dot(n,sun),0.);
    float translucency=max(dot(-n,sun),0.);
    float fleck=noise2(p.xz*28.3);
    vec3 albedo=mix(vec3(.020,.062,.026),vec3(.121,.226,.076),variant);
    vec3 sheen=vec3(0.);
    if(kind>.5 && kind<1.5){
        float vein=pow(.5+.5*cos((uv.y-.5)*70.+uv.x*5.),16.);
        float rib=exp(-abs(uv.y-.5)*43.);
        albedo=mix(vec3(.54,.44,.28),vec3(.99,.94,.85),smoothstep(.05,.73,uv.x));
        // Distinct drifts of apricot, mother-of-pearl and mauve, sharing the same sun.
        float drift=noise2(p.xz*.081)+.22*sin(p.z*.14+p.x*.10);
        vec3 tint=mix(vec3(.70,.76,.99),vec3(1.,.93,.84),smoothstep(.28,.53,drift));
        tint=mix(tint,vec3(1.,.46,.50),smoothstep(.59,.83,drift));
        albedo*=mix(tint,vec3(1.),.30*exp(-uv.x*6.));
        albedo*=.89+.105*variant+.06*fleck-.056*vein+.053*rib;
        sheen=vec3(.55,.31,.12)*translucency*(.29+.71*warm);
    } else if(kind>1.5 && kind<2.5){
        float grain=noise2(p.xz*185.);
        albedo=mix(vec3(.29,.111,.015),vec3(.88,.50,.038),grain*.7+n.y*.25);
        sheen=vec3(.265,.119,.012)*pow(max(dot(n,halfway),0.),12.);
    } else if(kind>4.5 && kind<5.5){
        float patch=noise2(p.xz*.23), silt=noise2(p.xz*5.6);
        vec2 stoneUV=vec2(p.x*.22+p.z*.13,p.y*.76+p.z*.11);
        float ore = noise2(stoneUV)*.55+noise2(stoneUV*2.7)*.31+noise2(stoneUV*9.0)*.14;
        float strata = sin(stoneUV.y*.92+noise2(stoneUV*.47)*2.65);
        float rock=.70*ore+.30*(strata*.5+.5);
        float height=smoothstep(7.,49.,p.y);
        float ledge=smoothstep(.16,.79,1.-n.y+height*.36);
        float grassMix=patch*.63+silt*.37;
        vec3 sod=mix(vec3(.021,.059,.024),vec3(.143,.225,.074),grassMix);
        vec3 cliff=mix(vec3(.066,.090,.105),vec3(.215,.176,.131),rock);
        float limestone=smoothstep(.51,.83,noise2(p.xz*.12+p.y*.085))*ledge;
        cliff += vec3(.183,.153,.147)*limestone;
        float scree=smoothstep(.28,.85,strata*.5+.5)*smoothstep(25.,75.,p.y);
        cliff=mix(cliff,vec3(.37,.34,.40),scree*.42);
        float snow=smoothstep(66.,107.,p.y+13.*rock+7.*strata)*smoothstep(.36,.73,n.y);
        cliff=mix(cliff,vec3(.70,.73,.81),snow*.82);
        albedo=mix(sod,cliff,ledge)*(.85+.28*fleck);
    } else if(kind>5.5 && kind<6.5){
        albedo=mix(vec3(.043,.030,.032),vec3(.192,.109,.074),fleck);
    } else if(kind>6.5 && kind<7.5){
        albedo=mix(vec3(.041,.095,.052),vec3(.173,.246,.119),variant*.55+fleck*.45);
        sheen=vec3(.101,.135,.049)*translucency;
    } else if(kind>7.5){
        albedo=mix(vec3(.38,.113,.166),vec3(.96,.67,.65),.25+.65*fleck);
        sheen=vec3(.27,.12,.10)*translucency;
    } else {
        float fibre=pow(.5+.5*cos(uv.y*80.+uv.x*7.),11.);
        albedo*=.9+.15*fleck+.09*fibre;
        sheen=vec3(.094,.13,.028)*translucency*warm;
    }
    float glow=max(dot(n,halfway),0.);
    float fres=pow(max(1.-abs(dot(n,V)),0.),3.);
    vec3 spec=vec3(.34,.28,.16)*pow(glow,35.)*(.18+.50*fres);
    vec3 key=mix(vec3(.44,.56,.81),vec3(1.28,.74,.31),warm);
    float ray=opening(p);
    float sunlit=(.20+.80*ray)*(.30+1.44*warm);
    float shade=sunlight(p,n);
    sunlit*=mix(.19,1.,shade);
    float contact=.56+.44*smoothstep(0.,.33,uv.x);
    if(kind>4.5 && kind<5.5) contact=.83+.17*noise2(p.xz*2.35);
    vec3 ambient=mix(vec3(.15,.24,.43),vec3(.28,.34,.43),warm*.73)*contact;
    vec3 bounce=vec3(.12,.19,.092)*(.48+.72*max(-n.y,0.));
    vec3 direct=albedo*(ambient+bounce+key*diffuse*sunlit)+sheen*sunlit+spec*sunlit;
    direct=direct*level+albedo*meadowLight(p);
    if(reflected==0 && kind>4.5 && kind<5.5 && p.z > -190.){
        float shore=(noise2(p.xz*1.1)-.5)*.19+(noise2(p.xz*4.6)-.5)*.10;
        float bank=abs(p.x-creekCentre(p.z))/creekWidth(p.z)+shore;
        float fen=(1.-smoothstep(.87,1.21,bank))*smoothstep(-190.,-151.,p.z);
        if(fen>.001) direct=creekReflection(p,V,direct,fen);
    }
    float twilight=smoothstep(123.,144.,time);
    direct*=mix(vec3(1.),vec3(.64,.50,.77),twilight);
    vec3 colour=distanceFog(direct,p);
    colour=mix(colour,colour*vec3(.78,.66,.88)+vec3(.012,.009,.034),twilight*.81);
    if(any(isnan(colour))||any(isinf(colour))) discard;
    o=vec4(clamp(colour,0.,24.),max(dot(p-eye,fw),.05));
}
"""


BUBBLE_VERTEX = """#version 330
in vec3 pos,nrm;
in vec4 bubble;
in vec4 tint;
in vec2 seed;
uniform mat4 vp;
uniform float time;
out vec3 p,N;
flat out vec3 hue,centre;
flat out float alpha,phase,dewdrop,radius;
void main(){
    phase=seed.x; dewdrop=seed.y;
    float wobble=(1.-max(dewdrop,0.))*.054;
    float w=sin(time*1.24+phase)*wobble;
    float stretch=1.+w*sin(pos.y*2.9+pos.x*1.8+time*.8+phase);
    vec3 axis=vec3(1.-w*.7,1.+w-.19*max(dewdrop,0.),1.-w*.45);
    centre=bubble.xyz; radius=bubble.w;
    p=centre+pos*bubble.w*axis*stretch;
    N=(nrm-wobble*vec3(cos(pos.x*4.+phase+time),0.,sin(pos.z*3.1+time+phase)))/axis;
    alpha=tint.a; hue=tint.rgb;
    gl_Position=vp*vec4(p,1.);
}
"""


BUBBLE_FRAGMENT = """#version 330
in vec3 p,N;
flat in vec3 hue,centre;
flat in float alpha,phase,dewdrop,radius;
uniform sampler2D scenePlate;
uniform vec2 viewport;
uniform vec3 rt,up;
uniform float tanfov;
out vec4 o;
""" + AIR + """
void main(){
    vec3 n=surfaceNormal(N), V=normalize(eye-p);
    float cosine=clamp(dot(n,V),0.,1.);
    if(cosine<=0.) discard;
    vec3 r=reflect(-V,n);
    vec3 env=skyColour(r);
    vec2 dome=vec2(atan(r.x,-r.z),max(r.y,0.));
    float feathers=noise2(dome*vec2(5.,15.)+vec2(time*.013,2.))*.65
                   +noise2(dome*vec2(11.,36.))*.35;
    float cloud=smoothstep(.39,.64,feathers)*smoothstep(-.04,.15,r.y);
    env=mix(env,env*.51+vec3(.22,.33,.46)*level,cloud*.67);
    float meadow=noise2(r.xz*12.+centre.xz*.11);
    vec3 field=mix(vec3(.054,.105,.022),vec3(.24,.34,.10),meadow)*level;
    field+=vec3(.25,.20,.11)*pow(noise2(r.xz*91.+centre.xz),6.)*level;
    env=mix(field,env,smoothstep(-.09,.13,r.y));
    // Interference over a draining film. At glancing angles its reflected sky takes over.
    float flow=noise2(n.xy*2.6+vec2(phase*.59,time*.06));
    float lace=noise2(n.xy*vec2(7.,12.)+vec2(n.z*.87,time*.135));
    float roll=sin(n.y*18.+n.x*4.+3.*flow+time*.91+phase);
    float thickness=210.+218.*(1.-n.y)*.5+128.*flow+65.*lace+22.*roll;
    float path=2.72*thickness*sqrt(.45+.55*cosine*cosine);
    vec3 fringe=.5-.5*cos(6.283185*(path/vec3(652.,536.,459.)+.07));
    float droplet=max(dewdrop,0.);
    float gathering=max(-dewdrop,0.);
    fringe=mix(fringe,vec3(.91,.94,1.),droplet*.9);
    float fres=pow(1.-cosine,3.);
    float rim=exp(-sq((cosine-.185)/.177));
    float interior = exp(-sq((cosine-.56)/.085))*(.28+.72*lace);
    float sunGlint=pow(max(dot(r,sun),0.),85.)*.98+pow(max(dot(r,sun),0.),320.)*.77;
    float lower=pow(max(dot(r,normalize(vec3(-.38,.34,.65))),0.),21.)*.28;
    vec3 iridescence=mix(fringe,hue,.28+.24*prism);
    vec3 layer=mix(env*.52,env*.52+iridescence*(.24+.44*warm),1.-droplet*.55);
    vec3 spectral=mix(iridescence,hue,.45);
    layer+=spectral*(rim*(.80+.49*prism)+interior*.26)*level;
    layer+=hue*pow(max(dot(n,normalize(vec3(-.24,.75,.51))),0.),5.)*.24*level;
    layer=mix(layer, spectral*.63 + env*.24, rim*.48*prism);
    layer+=vec3(1.,.79,.48)*sunGlint*(.27+.92*warm)*level+vec3(.59,.76,1.)*lower*level;
    float a=clamp(.12+.47*fres+.39*rim+.15*sunGlint+.12*lower,0.,.92);
    float bend=radius/max(2.,length(centre-eye))/max(.12,tanfov);
    vec2 offset=vec2(dot(n,rt)*viewport.y/viewport.x,dot(n,up))*min(.038,bend*.123);
    offset*=mix(.38,1.6,droplet)*(.32+.68*rim);
    vec2 px=gl_FragCoord.xy/viewport;
    vec3 behind=texture(scenePlate,px+offset).rgb;
    vec3 refracted=vec3(texture(scenePlate,px+offset*1.19).r,behind.g,
                         texture(scenePlate,px+offset*.82).b);
    vec3 transmitted=mix(refracted,mix(layer,distanceFog(layer,p),.34),a);
    transmitted+=hue*interior*rim*opening(p)*.29;
    a=alpha*(.29+.71*a);
    // In the emblem, the aligned films take the ink of the logo while keeping a lit curved rim.
    transmitted=mix(transmitted,hue*(.57+.38*rim)+env*.15,gathering*.84);
    a=mix(a,alpha*(.68+.27*rim),gathering);
    if(any(isnan(transmitted))||any(isinf(transmitted))) discard;
    o=vec4(clamp(transmitted,0.,24.)*a,a);
}
"""


MOTES_VERTEX = """#version 330
in vec4 particle;
uniform mat4 vp;
uniform vec3 eye,fw;
uniform float screenH,tanfov;
out float gain;
out float rose;
void main(){
    vec3 p=particle.xyz;
    float d=max(dot(fw,p-eye),.1);
    gl_Position=vp*vec4(p,1.);
    bool heartNode=particle.w>3.;
    gain=heartNode ? particle.w-3. : abs(particle.w)*smoothstep(2.5,6.5,d);
    rose=step(particle.w,-.001);
    gl_PointSize=clamp(screenH/(2.*tanfov*d)*.028*(1.+gain*.85),1.15,screenH*.02);
}
"""

MOTES_FRAGMENT = """#version 330
in float gain;
in float rose;
uniform vec3 dustColour;
out vec4 o;
void main(){
    vec2 q=gl_PointCoord*2.-1.;
    float r=dot(q,q);
    float core=exp(-r*17.)*.87+exp(-r*5.)*.28;
    float diffraction=exp(-abs(q.x)*47.-abs(q.y)*4.)+exp(-abs(q.y)*47.-abs(q.x)*4.);
    float a=(core+.15*diffraction)*(1.-smoothstep(.47,.99,r))*gain;
    o=vec4(dustColour*mix(vec3(1.,1.,1.),vec3(1.10,.50,.86),rose)*a,0.);
}
"""


EXPRESSION_AIR = """#version 330
in vec2 uv;
out vec4 o;
uniform vec2 at;
uniform vec3 hue;
uniform float shade;
void main(){
    vec2 q=vec2(uv.x,1.-uv.y)-at;
    vec2 cone=vec2(q.x/.52,(q.y-.005+.025*q.x)/.205);
    float fog=shade*exp(-dot(cone,cone)*1.38);
    vec3 ink = mix(vec3(.018,.036,.057),vec3(.026,.033,.049)+hue*.022,.36);
    o=vec4(ink*fog,fog);
}
"""

HEART_VERTEX = """#version 330
in vec3 pos,nrm;
uniform mat4 vp;
uniform vec3 at, right, up, forward;
uniform float radius, tilt;
out vec3 p,n,local;
void main(){
    mat2 spin=mat2(cos(tilt),sin(tilt),-sin(tilt),cos(tilt));
    vec2 q=spin*pos.xz;
    vec2 d=spin*nrm.xz;
    p=at+radius*(q.x*right+pos.y*up+q.y*forward);
    n=d.x*right+nrm.y*up+d.y*forward;
    local=pos;
    gl_Position=vp*vec4(p,1.);
}
"""

HEART_FRAGMENT = """#version 330
in vec3 p,n,local;
out vec4 o;
uniform vec3 eye,sun;
uniform float amount;
void main(){
    vec3 N=dot(n,n)>1.e-10 ? normalize(n) : vec3(0.,1.,0.);
    vec3 V=normalize(eye-p);
    if(dot(N,V)<0.) N=-N;
    vec3 R=reflect(-V,N);
    float rim=pow(max(1.-dot(N,V),0.),2.4);
    float glint=pow(max(dot(R,normalize(sun+vec3(-.6,.7,.3))),0.),32.);
    float field=clamp(.48+.33*local.x+.16*local.y,0.,1.);
    vec3 enamel=mix(vec3(1.0,.37,.13),vec3(.95,.14,.36),field);
    vec3 glow=enamel*(.67+.36*rim)+vec3(1.6,1.08,.53)*glint;
    float alpha=amount*(.78+.17*rim);
    o=vec4(clamp(glow,0.,24.)*alpha,alpha);
}
"""


class Instanced:
    """A fixed geometry mesh with one writable stream of visible instances."""

    def __init__(self, ctx, program, mesh, capacity, form, names):
        vertices, faces = mesh
        base = ctx.buffer(np.ascontiguousarray(vertices, "f4").tobytes())
        self.stream = ctx.buffer(reserve=capacity*4*sum(int(x[0]) for x in form.split()), dynamic=True)
        self.vao = ctx.vertex_array(
            program, [(base, "3f 3f 2f 1f", "pos", "nrm", "st", "mat"),
                      (self.stream, form + "/i", *names)],
            index_buffer=ctx.buffer(np.ascontiguousarray(faces, "i4").tobytes()), skip_errors=True)

    def draw(self, instances):
        if len(instances):
            self.stream.write(np.ascontiguousarray(instances, "f4").tobytes())
            self.vao.render(instances=len(instances))


class Scene:
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.fps = stage.fps
        self.look = kit.Track(cfg["look"])
        self.cuts = cfg["cuts"]
        keys = cfg["camera"]
        self.shots = [kit.Track(keys[a:b]) for a,b in zip(self.cuts, self.cuts[1:]+[len(keys)])]
        self.starts = [keys[i]["t"] for i in self.cuts]
        self.sky = stage.screen(SKY)
        self.backdrop = stage.screen(BACKDROP)
        self.shafts = stage.screen(SHAFTS)
        self.title_air = stage.screen(TITLE_AIR)
        ctx = stage.ctx
        # Low and high cloud structure is sampled by the volume and its shadow.
        cloud = kit.fractal_noise((64,64,64),2.0,631)
        veins = kit.fractal_noise((64,64,64),1.45,107)
        grit = kit.fractal_noise((64,64,64),.88,53)
        voxels = np.stack([cloud,veins,grit],axis=-1).astype("f2")
        self.vapour = ctx.texture3d((64,64,64),3,voxels.tobytes(),dtype="f2")
        self.vapour.filter = (gl.LINEAR,gl.LINEAR)
        self.plants = ctx.program(vertex_shader=MEADOW_VERTEX, fragment_shader=MEADOW_FRAGMENT)
        self.shadows = ctx.program(vertex_shader=MEADOW_VERTEX, fragment_shader="#version 330\nvoid main(){}")
        self.shadow_tex = ctx.depth_texture((SHADOW_SIZE,SHADOW_SIZE))
        self.shadow_tex.repeat_x = self.shadow_tex.repeat_y = False
        self.shadow_tex.compare_func = "<="
        self.shadow_tex.filter = (gl.LINEAR,gl.LINEAR)
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)
        mesh = terrain()
        self.land = stage.mesh(self.plants,mesh)
        self.shadow_land = stage.mesh(self.shadows,mesh)
        self.film = ctx.program(vertex_shader=BUBBLE_VERTEX, fragment_shader=BUBBLE_FRAGMENT)
        self.palette = np.array([rgb(c) for c in NINE], "f4") * .88 + .12
        self.setup_field(ctx)
        self.people = MeadowPeople(ctx, ground, cfg.get("people", ()))
        self.mote_prog = ctx.program(vertex_shader=MOTES_VERTEX,fragment_shader=MOTES_FRAGMENT)
        self.mote_stream = ctx.buffer(reserve=(len(self.track_dust)+len(self.mote_base))*16,dynamic=True)
        self.mote_specks = ctx.vertex_array(self.mote_prog,[(self.mote_stream,"4f","particle")])
        self.title_cues = {block["id"]:block for block in cfg["words"]
                           if block["id"] in ("concert","title","card")}
        self.expression_air = stage.screen(EXPRESSION_AIR)
        self.reading_cues = (*cfg["expressions"], *cfg["passages"])
        self.heart_program = ctx.program(vertex_shader=HEART_VERTEX, fragment_shader=HEART_FRAGMENT)
        self.heart = stage.mesh(self.heart_program, glass_heart())
        greeting = cfg["greeting_camera"]
        self.greeting_camera = kit.Track([dict(t=t,sample=sample) for t,sample in greeting])
        self.greeting_bounds = (greeting[0][0],greeting[-1][0])
        self.horizon_pins={}
        for cue in self.reading_cues:
            ref=self.lens(cue["start"]+1,16/9,(0,0))
            x,y=cue["at"]
            distance=max(12.,ref.focus*1.7)
            metres=2*ref.tan*distance/1080.
            self.horizon_pins[cue["start"]]=ref.pos+ref.f*distance+metres*((x-960.)*ref.r+(540.-y)*ref.u)


        self.prepare_letters(stage)

    def setup_field(self, ctx):
        cfg = self.cfg["field"]
        rng = np.random.default_rng(cfg["seed"])

        def scatter(count, extent, scale):
            # Bias density toward the travel corridor. Leave more room between flowers on its floor.
            x = np.clip(rng.normal(0, extent/2.2, count), -extent, extent)
            z = rng.uniform(-166, 12, count)
            centre = 1.8*np.sin(z*.24)+.7*np.sin(z*.58)
            offset = x-centre
            corridor = np.abs(offset) < .84
            x[corridor] += np.sign(offset[corridor])*rng.uniform(.03,1.12,corridor.sum())
            y = ground(x, z)
            sizes = rng.uniform(*scale, count)
            channel, width = creek(z)
            bank = np.abs(x-channel)/width
            drift = .43*np.sin(x*.34+z*.15)+.28*np.cos(z*.35-x*.16)+.18*np.sin(x*.80+z*.47)
            cover = (.76+.25*drift) if scale[1]<1.6 else (.90+.10*drift)
            keep = (bank>1.28) & ((y<4.5) | (rng.random(count)<.30)) & (rng.random(count)<cover)
            return np.column_stack([x, y, z, sizes, rng.uniform(0, math.tau, count),
                                    rng.random(count)])[keep]

        flowers = scatter(cfg["flowers"], 64, (.48,1.35))
        # A nearer irregular strip of taller blooms gives the lens useful foreground parallax.
        edge = scatter(850, 15, (.61,1.58))
        near_blooms = np.array([
            (1.22,0,3.95,2.03,-.7,.81),(1.64,0,3.04,1.63,2.1,.72),
            (1.91,0,4.86,1.71,.19,.82),(2.20,0,4.0,1.28,2.4,.62),
            (-2.72,0,3.1,1.34,-.3,.42),(-2.51,0,2.6,1.10,1.9,.43),
            (1.8,0,-23.5,1.84,.5,.68),(2.4,0,-24.0,1.42,1.0,.72),
            (1.15,0,-25.2,1.29,-.2,.82),(.42,0,-24.8,.99,.4,.79),
        ])
        near_blooms[:,1] = ground(near_blooms[:,0],near_blooms[:,2])
        joined = np.concatenate((flowers, edge))
        # Keep the close lenses clear while preserving intentional edge blooms.
        way = np.concatenate([np.array([shot("pos",t) for t in np.linspace(start,start+span,38)])
                              for shot,start,span in zip(self.shots,self.starts,[14,15,10,8,14,9,1])])
        gap = joined[:, None, [0, 2]] - way[None, :, [0, 2]]
        close = (gap[:, :, 0]/1.48)**2 + (gap[:, :, 1]/2.22)**2
        tops = (joined[:, 1] + joined[:, 3]*.93)[:, None]
        bad = ((close < 1.) & (tops > way[None, :, 1]-.60)).any(axis=1)
        self.flowers = np.concatenate((joined[~bad], near_blooms))
        # Reduce blossom height on the paths into the performers. The orchard is
        # also a source of foreground parallax, shadows and broken reflections.
        for scene in self.cfg["people"]:
            xx,zz=np.mean(np.asarray(scene["marks"])[:,:2],axis=0)
            ellipse=((self.flowers[:,0]-xx)/2.9)**2+((self.flowers[:,2]-zz-.6)/3.8)**2
            self.flowers[:,3]*=.34+.66*kit.smooth(.15,2.1,ellipse)
        self.grasses = scatter(cfg["grasses"], 61, (.55,1.86))
        rows=[]
        for z in np.arange(-143.,4.,3.7):
            centre,width=creek(z)
            for sign in (-1,1):
                x=centre+sign*rng.uniform(8.4,23.)
                zz=z+rng.uniform(-2.,2.)
                rows.append((x,ground(x,zz),zz,rng.uniform(.87,2.65),rng.uniform(0,math.tau),rng.uniform(.20,.82)))
        self.orchard=np.asarray(rows,dtype="f4")
        crown=orchard_tree()
        self.trees=Instanced(ctx,self.plants,crown,len(rows),"4f 2f",("root","seed"))
        self.shadow_trees=Instanced(ctx,self.shadows,crown,len(rows),"4f 2f",("root","seed"))
        detailed_mesh, distant_mesh = daisy(True), daisy(False)
        self.flower_hi = Instanced(ctx, self.plants, detailed_mesh, 220, "4f 2f", ("root", "seed"))
        self.flower_lo = Instanced(ctx, self.plants, distant_mesh, len(self.flowers), "4f 2f", ("root", "seed"))
        self.shadow_flowers = Instanced(ctx,self.shadows,distant_mesh,len(self.flowers),"4f 2f",("root","seed"))
        self.blades = Instanced(ctx, self.plants, grass(), len(self.grasses), "4f 2f", ("root", "seed"))
        self.heroes = np.asarray(self.cfg["heroes"])
        self.hero_phase = rng.uniform(0, math.tau, len(self.heroes))

        count = cfg["bubbles"]
        z = rng.uniform(-136, -8, count)
        base_x = rng.uniform(-34, 37, count)
        x = base_x + np.where(z > -67, 9., 1.5)
        y = rng.uniform(.25, 12.8, count)
        radius = .092 + 1.22 * rng.random(count)**2.5
        self.flock = np.column_stack((x,y,z,radius))
        self.flock_phase = rng.uniform(0, math.tau, count)
        self.flock_order = rng.random(count)
        self.flock_hue = rng.integers(0, 9, count)

        dew = self.grasses[rng.choice(len(self.grasses), cfg["dew"], replace=False)].copy()
        dew[:, 1] += dew[:, 3]*rng.uniform(.26,.39,len(dew))
        fine = np.column_stack((dew[:, :3], rng.uniform(.012,.045,len(dew)),
                               np.tile([.78,.89,1.,.62],(len(dew),1)), dew[:, 4], np.ones(len(dew))))
        close_dew = np.repeat(near_blooms,9,axis=0)
        a = rng.uniform(0,math.tau,len(close_dew))
        r = close_dew[:,3]*rng.uniform(.16,.30,len(close_dew))
        close_dew[:,0] += np.cos(a)*r
        close_dew[:,2] += np.sin(a)*r
        close_dew[:,1] += close_dew[:,3]*rng.uniform(.814,.841,len(close_dew))
        beads = np.column_stack((close_dew[:, :3], rng.uniform(.010,.031,len(close_dew)),
                                np.tile([.86,.94,.99,.95],(len(close_dew),1)),a,np.ones(len(close_dew))))
        macro = near_blooms[6,:3].copy()
        macro += [.19,near_blooms[6,3]*.826+.038,.28]
        source = [[*macro,.053,.84,.95,1.,1.0,2.1,1.]]
        self.dew = np.concatenate((fine,beads,source))

        sh = self.cfg["shapes"]
        # Pair nearby meadow bubbles with nearby pieces of the two hearts and globe.
        n = sh["count"]
        pts = brand.logo_points(n=8000, seed=7)
        pick = rng.choice(len(pts["x"]), n, replace=False, p=pts["weight"]/pts["weight"].sum())
        target = np.column_stack((pts["x"][pick],pts["y"][pick],rng.normal(0,.012,n))) * sh["height"]
        # Match points to the nearest ordering in the unfolding crown so the same bubbles settle into the mark.
        raw = rng.random((n,5))
        raw = raw[np.argsort(self.crown(raw,sh["gather_at"])[:,0])]
        pairs = np.argsort(target[:,0])
        col = np.asarray(pts["rgb"], float)[pick][pairs]
        if col.max() > 1.5:
            col /= 255
        self.mark_to = target[pairs] + sh["centre"]
        self.mark_col = col**2.2
        self.mark_seed = raw
        self.track_dust = rng.random((2250,5))
        self.mote_base = np.column_stack((rng.triangular(-39,0,43,1550),
                                         rng.uniform(.8,7.4,1550),rng.uniform(-143,10,1550),
                                         rng.random(1550),rng.random(1550)))
        capacity = count + n + len(self.heroes) + len(self.dew) + 12
        self.bubbles = Instanced(ctx, self.film, sphere(15, 28), capacity, "4f 4f 2f", ("bubble", "tint", "seed"))

    def expression_state(self, lens, t):
        active = next((cue for cue in self.reading_cues if cue["start"]<=t<cue["end"]),None)
        if active is None:
            return None
        cue = active
        amounts=[float(kit.smooth(part["start"],part["start"]+part["arrive"],t))*
                 (1.-float(kit.smooth(part["fade"],part["fade"]+part["leave"],t)))
                 for part in cue["parts"]]
        amount=max(amounts)
        if amount<.001:
            return None
        depth = max(4.1,lens.focus*.91)
        metres = 2*lens.tan*depth/1080.
        x,y=cue["at"]
        px,py,_,_=self.screen_position(lens,self.horizon_pins[cue["start"]])
        # Optical compensation keeps the distant scenic lettering onstage when
        # the dolly leaves the valley floor. The pin follows the same lens as the cast.
        x+=36*math.tanh((px-x)/210.)
        y+=14*math.tanh((py-y)/155.)
        at = lens.pos+lens.f*depth+metres*((x-lens.aspect*540.)*lens.r+(540.-y)*lens.u)
        return active,amount,metres,x,y,at,self.palette[cue["colour"]]

    def scatter_word_light(self, stage, lens, state):
        _,amount,_,x,y,_,hue = state
        ctx = stage.ctx
        ctx.disable(gl.DEPTH_TEST)
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        story = "hero" not in state[0]
        stage.run(self.expression_air,stage.ms,at=(x/(1080.*lens.aspect),y/1080.),
                  hue=tuple(hue),shade=amount*(.60 if story else .65))
        ctx.disable(gl.BLEND)
        ctx.enable(gl.DEPTH_TEST)

    def values(self, t, lens):
        L = self.look
        warmth = L("warm", t)
        az, el = L("sun_az",t), L("sun_el",t)
        sun = (math.sin(az)*math.cos(el), math.sin(el), -math.cos(az)*math.cos(el))
        return dict(kit.lens_values(lens), time=t, level=L("level",t), warm=warmth, sun=sun,
                    mist=L("mist",t), pastel=L("pastel",t), prism=L("prism",t),
                    palette=self.palette, skyDist=lens.focus+min(180.,lens.focus*9.),
                    vapour=5, gates=L("gates",t),
                    prismOrigin=(2.4, float(np.interp(t,[40,51,72,110,120,139,146],
                                                        [-10,-20,-33,-44,-53,-62,-73]))))

    forced_shot = None

    def shot_index(self, t):
        if self.forced_shot is not None:
            return self.forced_shot
        return max(0,bisect_right(self.starts,t)-1)

    def shot(self, t):
        return self.shots[self.shot_index(t)]

    def lens(self, t, aspect, jitter):
        # Use the same shot on both shutter samples that straddle an edit frame.
        frame = round(t*self.fps)/self.fps
        index = self.shot_index(frame)
        track = self.shots[index]
        cut = self.starts[index]
        # Ease both sides of a downbeat edit so the close petals do not jump a second time.
        ease = .85
        end = self.starts[index+1] if index+1 < len(self.starts) else math.inf
        if index and t < cut+ease:
            u = max(0.,(t-cut)/ease)
            t = cut + ease*u**3*(3.-2.*u)
        elif t > end-ease:
            u = max(0.,(end-t)/ease)
            t = end - ease*u**3*(3.-2.*u)
        if self.greeting_bounds[0]<t<self.greeting_bounds[1]:
            t = self.greeting_camera("sample",t)
        eye = np.array(track("pos",t))
        aim = np.array(track("look",t))
        fov, focus, blur = (track(key,t) for key in ("fov","focus","blur"))
        # In each dialogue leave the left two fifths quiet for the inscriptions.
        # An off-axis dolly takes us from the open field into the performers' eyeline.
        timing = {"greeting":(13.92,19.1,28.6,33.92), "blessing":(43.92,47.2,63.8,71.6),
                  "offer":(74.2,78.5,91.5,99.7), "praise":(104.5,112.05,119.8,123.92)}
        for scene in self.cfg["people"]:
            a,b,c,d=timing[scene["kind"]]
            if not a<frame<d:
                continue
            weight=kit.smooth(a,b,frame)*(1-kit.smooth(c,d,frame))
            m0,m1=np.asarray(scene["marks"])[:,:2]
            x,z=(m0+m1)/2
            y=max(self.people.ground(*m0),self.people.ground(*m1))
            swing=np.clip((frame-b)/(c-b),0.,1.)-.5
            distance=4.18 if scene["kind"]=="offer" else 4.06
            close_eye=np.array((x-.42+swing*.55,y+1.20+swing*.052,z+distance))
            # A human-height camera looks across their shoulders to the quiet horizon.
            # The sculpted heads fall below the writing, with room for both gestures.
            close_look=np.array((x-.14+swing*.07,y+1.66,z))
            eye=eye*(1-weight)+close_eye*weight
            aim=aim*(1-weight)+close_look*weight
            focus=focus*(1-weight)+distance*weight
            fov=fov*(1-weight)+39.5*weight
            blur=blur*(1-weight)+2.2*weight
            break
        return kit.Lens(eye,aim,fov,focus,blur,aspect,roll=track("roll",t),near=.06,far=1600.)


    def answer(self, t):
        spec = self.heroes
        born, end = spec[:,0],spec[:,1]
        age = np.maximum(t-born,0)
        phase = self.hero_phase
        centre = spec[:,2:5].copy()
        centre[:,0] += .49*np.sin(age*.27+phase) + .033*age
        clearance, release, settled = self.cfg["title_clearance"]
        centre[0,0] += clearance*(1-kit.smooth(release,settled,t))
        centre[:,1] += .263*age + .05*np.sin(age*1.12+phase)
        centre[:,2] -= .145*age
        fade = kit.smooth(0,2.5,age)*(1-kit.smooth(0,3.3,t-end+3.3))
        # One bubble brightens in answer to the next one's first movement, without a flash.
        reply_age = age - np.r_[born[1:]-born[:-1],10]
        wave = np.exp(-((reply_age - .98)/2.55)**2)
        hue = self.palette[spec[:,6].astype(int)]*(1+.21*wave[:,None])
        size = spec[:,5]*(.72+.28*kit.smooth(0,2.6,age))
        return np.column_stack([centre, size, hue, fade, phase, np.zeros(len(phase))])

    def crown(self, seeds, t):
        """Two winding arcs ascend from opposite banks into a single luminous crown."""
        arm = np.where(seeds[:,2]<.5,-1.,1.)
        height = seeds[:,0]
        turn = math.tau*(.27+height*.98)+arm*.18+(t-139.)*.18
        width = (4.9+18*np.sin(height*np.pi*.68))*(.78+.31*seeds[:,1])
        angle = turn + arm*np.pi*.93 + (seeds[:,3]-.5)*.51
        x = np.cos(angle)*width
        z = np.sin(angle)*width*.77 + (seeds[:,4]-.5)*4.2
        y = -14.4+27.8*height + 3.0*np.sin(angle*.8)+(seeds[:,1]-.5)*4.6
        return np.column_stack((x,y,z)) + self.cfg["shapes"]["centre"]

    def draw_motes(self, stage, lens, t):
        base = self.mote_base
        phase = base[:,3]*math.tau
        pos = base[:,:3].copy()
        pos[:,0] += .65*np.sin(t*.39+phase)
        pos[:,1] += .67*np.sin(t*.53+phase*1.3)
        pos[:,2] += .5*np.cos(t*.31+phase)
        d = (pos-lens.pos) @ lens.f
        alive = .23+.77*np.sin(t*.51+phase)**6
        level = self.look("level",t)
        spread = self.look("prism",t)
        gain = alive*(.14+.73*spread)*(1-kit.smooth(32,95,d))
        gain *= kit.smooth(1.8,5,d)
        field = np.column_stack((pos,gain))
        if 134.3 < t < 148.7:
            start = self.track_dust
            sparks = self.crown(start,t-.23)
            gather = kit.smooth(143.5,148.5,t)
            beat = .64+.36*np.sin(start[:,4]*13+t*.6)**2
            crest = kit.smooth(134.3,140.2,t)*(1-gather)
            hue = np.where(start[:,2]<.5,-1.,1.)
            field = np.concatenate((field,np.column_stack((sparks,beat*crest*1.38*hue))))
        # Loose motes follow both skinned hands across the space between them.
        # They have depth, a tapered distribution and the same occlusion as the cast.
        cast=self.people.at(t)
        if cast:
            scene=next(s for s in self.cfg["people"] if s["at"][0]<=t<s["at"][1])
            start,formed,finish,clear=scene["gesture"]
            a,b,c,d=scene["response"]
            light=kit.smooth(start,formed,t)*(1-kit.smooth(c,d,t))
            if light>.001:
                s=np.linspace(0.,1.,78)
                sender,receiver=cast[0][4],cast[1][4]
                wave=np.sin(np.pi*s)
                for strand in range(3):
                    fil=s[:,None]*(receiver-sender)+sender
                    angle=s*8.1+strand*math.tau/3.+t*.57
                    fil[:,1]+=wave*(.16+.033*np.sin(angle))
                    fil[:,2]+=.050*wave*np.cos(angle)
                    head=kit.smooth(formed,b,t)
                    trail=.10+.90*np.exp(-((s-head)/.15)**2)
                    gains=trail*wave*light*(1.25 if strand==0 else .65)
                    field=np.concatenate((field,np.column_stack((fil,gains))))
                if scene["kind"]=="offer":
                    # The single brilliant node leaves the first palm as the daisy
                    # changes hands, then settles into the receiver's fingers.
                    passAt=kit.smooth(*self.cfg["gift"]["pass"],t)
                    node=sender*(1-passAt)+receiver*passAt
                    node+=np.array((0.,.040+.10*math.sin(math.pi*passAt),.035))
                    field=np.vstack((field,[*node,3.+4.0*light]))
        warm = self.look("warm",t)
        kit.put(self.mote_prog, **kit.lens_values(lens), screenH=float(stage.H),
                dustColour=(level*(.80+.80*warm),level*(.87+.28*warm),level*(1.0-.43*warm)))
        ctx = stage.ctx
        self.mote_stream.write(np.ascontiguousarray(field,"f4").tobytes())
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = (gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
        stage.ms.depth_mask=False
        self.mote_specks.render(gl.POINTS,vertices=len(field))
        stage.ms.depth_mask=True
        ctx.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def draw_heart_reply(self,stage,lens,t,sun):
        start,end,first,second = self.cfg["heart_reply"]
        if not start<t<end:
            return
        heroes = self.answer(t)
        a,b = heroes[first],heroes[second]
        phase = (t-start)/(end-start)
        move = float(kit.smooth(0.,1.,phase))
        origin = a[:3]-.48*a[3]*lens.u
        target = b[:3]+.54*b[3]*lens.u
        path = lambda p: (1-p)*origin+p*target+.59*math.sin(math.pi*p)*lens.r
        amount = kit.smooth(0.,.16,phase)*(1-kit.smooth(.80,1.,phase))
        ctx = stage.ctx
        stage.ms.depth_mask = False
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        kit.put(self.heart_program, vp=lens.vp, at=tuple(path(move)),right=tuple(lens.r),
                up=tuple(lens.u),forward=tuple(-lens.f),eye=tuple(lens.pos),sun=sun,
                radius=.36,tilt=.35*math.sin(phase*math.tau),amount=float(amount))
        self.heart.render()
        tail = np.linspace(0.,.23,17)
        samples = np.array([path(max(0.,move-offset)) for offset in tail])
        gain = amount*(1-tail/.249)**2*.77
        stream = np.column_stack((samples,gain)).astype("f4")
        self.mote_stream.write(stream.tobytes())
        kit.put(self.mote_prog,**kit.lens_values(lens),screenH=float(stage.H),
                dustColour=(1.54,.63,.30))
        ctx.enable(gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = (gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
        self.mote_specks.render(gl.POINTS,vertices=len(stream))
        ctx.disable(gl.PROGRAM_POINT_SIZE|gl.BLEND)
        stage.ms.depth_mask = True

    def bubble_gesture(self,lens,t,cue,hero):
        """Echo the site gestures in the motion of liquid, with no figures in the scene."""
        phase = (t-cue["start"]-.22)/2.7
        if phase<=0. or phase>=1.:
            return np.empty((0,10))
        step = np.arange(12,dtype=float)/12
        side = np.where(np.arange(12)<6,-1.,1.)
        local = np.mod(step*2.,1.)
        ease = float(kit.smooth(0.,1.,phase))
        color = cue["colour"]
        if color==0:                         # a wave, carried from left to right
            x = -.77+step*1.60+.19*math.sin(ease*math.tau)
            y = .67+.23*np.sin(step*5.2+ease*3.5)
        elif color==6:                       # two hands brought together, answered by two rising films
            x = side*(.92-.66*ease)+.11*np.cos(local*math.tau)
            y = .17+.75*local+.32*ease
        elif color==7:                       # a heart cradled between two rising arcs
            a = step*math.tau
            x = .63*np.sin(a)**3
            y = .71+.041*(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a))
            scale = .65+.35*ease
            x *= scale
            y = (y-.65)*scale+.65
        else:                               # a meeting and a small burst of blue praise
            a = step*math.tau
            spread = .19+.65*kit.smooth(.29,.83,phase)
            x = np.cos(a)*spread
            y = .84+np.sin(a)*spread*.70
        radius = hero[3]
        centres = hero[:3]+radius*(x[:,None]*lens.r+y[:,None]*lens.u)
        alpha = float(kit.smooth(0.,.18,phase)*(1.-kit.smooth(.60,1.,phase)))
        tint = .26 + self.palette[color]*.93
        return np.column_stack((centres,radius*(.027+.032*local),
                                np.tile(tint,(12,1)),alpha*(.48+.41*local),
                                step*math.tau,np.zeros(12)))

    def bubble_field(self,lens,t,expression=None,cast=()):
        crowd = self.look("crowd", t)
        sh = self.cfg["shapes"]
        phase = self.flock_phase
        field = self.flock.copy()
        # Staggered rises run front to back in waves. Deep bubbles travel more slowly.
        lift = kit.smooth(0., 1., np.clip((crowd-self.flock_order)*2.4, 0, 1))
        field[:,0] += (.36+lift*.35)*np.sin(phase+t*.39)
        field[:,1] += 1.34*np.sin(phase+t*.18) + 6.7*lift
        field[:,2] -= 2.1*lift + .55*np.sin(phase+t*.21)
        field[:,1] = np.maximum(field[:,1], ground(field[:,0],field[:,2])+.24)
        depth = (field[:,:3]-lens.pos) @ lens.f
        hide_near = kit.smooth(5,11,depth)
        dissolve = 1-kit.smooth(sh["gather_at"],sh["gather_at"]+sh["gather_takes"]-1,t)
        alpha = (dissolve*.83 + (1-dissolve)*.32)*lift*hide_near
        if expression:
            _,strength,_,x,y,_,_ = expression
            rel = field[:,:3]-lens.pos
            px = lens.aspect*540.+(rel@lens.r)*540./(np.maximum(depth,1.)*lens.tan)
            py = 540.-(rel@lens.u)*540./(np.maximum(depth,1.)*lens.tan)
            inside = np.exp(-((px-x)/395.)**2-((py-y-15.)/243.)**2)
            alpha *= 1.-.87*strength*inside
        count = len(field)
        heroes = self.answer(t)
        parts = [np.column_stack((field,self.palette[self.flock_hue],alpha,phase,np.zeros(count))),heroes]
        if expression:
            cue = expression[0]
            if "hero" in cue:
                parts.append(self.bubble_gesture(lens,t,cue,heroes[cue["hero"]]))
        if t >= sh["gather_at"]-6.5:
            phase = self.mark_seed[:,0]
            elapsed = t - sh["gather_at"] - self.mark_seed[:,4]*1.8
            form = kit.smooth(0,sh["gather_takes"]-1.8,elapsed)
            starts = self.crown(self.mark_seed,t)
            pos = starts+(self.mark_to-starts)*form[:,None]
            pos[:,1] += np.sin(form*np.pi)*self.mark_seed[:,2]*1.9
            r = (.079+.66*self.mark_seed[:,1]**2.6)*(1-form)+(.074+.096*self.mark_seed[:,1])*form
            rise = kit.smooth(-6.5,-1.,elapsed)
            lift = kit.smooth(.02,.24,phase+elapsed*.10)
            show = rise*lift*(1-kit.smooth(sh["mark_at"]+.6,sh["mark_at"]+sh["mark_takes"]+.75,t))
            stream = np.where(self.mark_seed[:,2,None]<.5,[1.0,.27,.52],[1.0,.65,.23])
            hue = .53*stream+.47*self.palette[np.arange(len(r))%9]
            col = (1-form[:,None])*hue+form[:,None]*self.mark_col
            parts.append(np.column_stack((pos,r,col,show,phase*math.tau,-form)))
        parts.append(self.dew)
        data = np.concatenate(parts)
        rel = data[:,:3]-lens.pos
        d = rel @ lens.f
        if expression or cast:
            screen_scale = 540./(np.maximum(d, .1)*lens.tan)
            px = 540.*lens.aspect+screen_scale*(rel@lens.r)
            py = 540.-screen_scale*(rel@lens.u)
            radius = screen_scale*data[:,3]
            if expression:
                cue,strength,_,x,y,_,_ = expression
                # Keep every moving film, including the hero silhouettes, off the readable face.
                visible=[p for p in cue["parts"] if p["start"]<=t<p["fade"]+p["leave"]]
                halfwidth=max((len(line)*p["size"]*.25 for p in visible for line in p["lines"]),default=0)
                safe_width=max(450.,min(860.,halfwidth+55.))
                reserve = np.exp(-((px-x)/(safe_width+radius*.8))**6
                                 -((py-y-26.)/(286.+radius*.7))**6)
                data[:,7] *= 1.-.97*strength*reserve
            for _,_,_,body,_ in cast:
                x,y,size,z = self.screen_position(lens,body)
                cover = np.exp(-((px-x)/(size*.39+radius*.71+2.))**4
                               -((py-y)/(size*.81+radius*.70+2.))**4)
                data[:,7] *= 1.-.94*cover*kit.smooth(-1.5,1.5,z-d+radius*.1)
        mask = ((data[:,7] > .002) & (d > 2.5)
                & (np.abs(rel @ lens.r) < d*lens.tan*lens.aspect + data[:,3]*1.2)
                & (np.abs(rel @ lens.u) < d*lens.tan + data[:,3]*1.2))
        return data[mask][np.argsort(-d[mask])]

    def plants_in_view(self, plants, lens, reach):
        rel = plants[:,:3]-lens.pos
        depth = rel @ lens.f
        width = lens.tan*lens.aspect*np.maximum(depth,0)
        mask = (depth>-1.7)&(depth<reach)&(np.abs(rel @ lens.r)<width+3.2)
        return plants[mask], depth[mask]

    def shadow_view(self, lens, sun):
        forward = -np.array(sun)
        across = kit.unit(np.cross(forward,[0,1,0]))
        up = np.cross(across,forward)
        centre = lens.pos + lens.f*11
        centre[1] = 1.8
        half = 19.
        step = 2*half/SHADOW_SIZE
        for axis in (across,up):
            coordinate = centre @ axis
            centre += (round(coordinate/step)*step-coordinate)*axis
        eye = centre-forward*62.
        view = np.array([[*across,-across@eye],[*up,-up@eye],
                         [*-forward,forward@eye],[0,0,0,1]],dtype=float)
        projection = np.diag([1/half,1/half,-1/76,1.])
        projection[2,3] = -1.
        return (projection@view).T.astype("f4").tobytes()

    def render_shadow(self, stage, lens, t, sun, cast, values):
        matrix = self.shadow_view(lens,sun)
        delta = self.flowers[:,:3]-lens.pos
        plants = self.flowers[(np.abs(delta[:,0])<25)&(delta[:,2]>-43)&(delta[:,2]<20)]
        self.shadow_fbo.use()
        self.shadow_fbo.clear(depth=1.)
        stage.ctx.enable(gl.DEPTH_TEST)
        kit.put(self.shadows,vp=matrix,time=t,terrainPass=1,reflected=0)
        self.shadow_land.render()
        kit.put(self.shadows,terrainPass=0)
        self.shadow_flowers.draw(plants)
        self.shadow_trees.draw(self.orchard[np.abs(self.orchard[:,2]-lens.pos[2])<35.])
        self.people.draw(cast, values, shadow=matrix)
        self.shadow_tex.use(7)
        return matrix

    def draw_sky(self, stage, target, values):
        ctx = stage.ctx
        ctx.disable(gl.DEPTH_TEST)
        self.vapour.use(5)
        stage.run(self.sky,stage.scratch_fbo,**values)
        stage.scratch.use(0)
        stage.run(self.backdrop,target,cloud=0)
        ctx.enable(gl.DEPTH_TEST)

    def draw_reflection(self, stage, values, flowers, cast):
        # Mirror the sky's viewing rays and the geometry across the same level.
        reflected = values.copy()
        for key in ("eye","fw","rt","up"):
            x,y,z = reflected[key]
            reflected[key] = x,-y+(2*WATERLINE if key=="eye" else 0.),z
        stage.mirror.use()
        stage.mirror.clear(0,0,0,1e4,depth=1.)
        self.draw_sky(stage,stage.mirror,reflected)
        stage.scratch.use(6)
        kit.put(self.plants,**reflected,terrainPass=1,reflected=1)
        self.land.render()
        kit.put(self.plants,terrainPass=0)
        self.flower_lo.draw(flowers)
        self.trees.draw(self.orchard)
        self.people.draw(cast, reflected, reflection=True)
        stage.mirror_tex.use(6)

    def draw(self, stage, lens, t, mirror):
        ctx = stage.ctx
        values = self.values(t,lens)
        expression = self.expression_state(lens,t)
        if expression:
            _,amount,_,_,_,anchor,hue = expression
            values.update(letterGround=(anchor[0],anchor[2]),letterHue=tuple(hue),
                          letterLight=(.22 if "hero" not in expression[0] else .61)*amount)
        else:
            values.update(letterLight=0.)
        flowers, depth = self.plants_in_view(self.flowers,lens,147)
        # This low corridor stays in the same place even when the camera looks away.
        pass_x = -.65-.34*flowers[:,2]
        path = np.exp(-((flowers[:,0]-pass_x)/1.75)**4-((flowers[:,2]+1.9)/4.2)**4)
        flowers[:,3] *= 1.-.74*path
        cast = self.people.at(t)
        values["waterline"] = WATERLINE
        light = self.render_shadow(stage,lens,t,values["sun"],cast,values)
        values.update(lightVP=light,shad=7,reflectionPlate=6,waterline=WATERLINE,
                      viewport=(stage.W,stage.H))
        self.draw_reflection(stage,values,flowers[depth<76],cast)
        self.draw_sky(stage,stage.ms,values)
        kit.put(self.plants,**values,terrainPass=1,reflected=0)
        self.land.render()
        kit.put(self.plants,terrainPass=0)
        near = np.flatnonzero(depth < 15)
        near = near[np.argsort(depth[near])[:220]]
        detailed = np.zeros(len(flowers),dtype=bool)
        detailed[near] = True
        self.trees.draw(self.plants_in_view(self.orchard,lens,154)[0])
        self.flower_lo.draw(flowers[~detailed])
        self.flower_hi.draw(flowers[detailed])
        self.blades.draw(self.plants_in_view(self.grasses,lens,82)[0])

        if cast:
            ctx.copy_framebuffer(stage.hdr_fbo,stage.ms)
            stage.ms.use()
            stage.hdr.use(10)
            self.people.draw(cast, values)
            self.people.draw_stars(stage,cast,lens,t)
        gift = self.cfg["gift"]
        if cast and gift["show"][0] <= t < gift["show"][1]:
            first, second = cast[0][4], cast[1][4]
            k = kit.smooth(*gift["pass"],t)
            stem = (1-k)*first+k*second
            stem = stem + np.array((0.,-.14+.10*math.sin(k*math.pi),-.012))
            self.flower_hi.draw(np.array([[*stem, .24, .59, .68]],dtype="f4"))
        if expression:
            self.scatter_word_light(stage,lens,expression)
        bubbles = self.bubble_field(lens,t,expression,cast)
        if len(bubbles):
            # The resolved opaque plate is sampled through the curved moving films.
            ctx.copy_framebuffer(stage.hdr_fbo,stage.ms)
            stage.ms.use()
            stage.hdr.use(4)
            kit.put(self.film,**values,scenePlate=4)
            ctx.enable(gl.BLEND)
            ctx.blend_func = (gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
            stage.ms.depth_mask = False
            self.bubbles.draw(bubbles)
            stage.ms.depth_mask = True
            ctx.disable(gl.BLEND)
        self.draw_heart_reply(stage,lens,t,values["sun"])
        self.draw_motes(stage,lens,t)


    def air(self, stage, lens, t):
        values = self.values(t,lens)
        if values["gates"] > .001:
            stage.hdr.use(0)
            stage.run(self.shafts,stage.scratch_fbo,**values,terrainDepth=0)
            stage.add_scratch()

        opening = self.title_cues["concert"]["enter"]
        title_exit = self.title_cues["title"]["exit"]
        closing = self.title_cues["card"]["enter"]
        bookend = kit.smooth(opening["t"],opening["t"]+opening["takes"],t)
        # The sky keeps the outgoing title's light for one breath after its ink has cleared.
        release,length=self.cfg.get("opening_light_release",[title_exit["t"],title_exit["takes"]])
        bookend *= 1-kit.smooth(release,release+length,t)
        card = kit.smooth(closing["t"],closing["t"]+closing["takes"],t)
        if bookend > .001 or card > .001:
            ctx = stage.ctx
            ctx.enable(gl.BLEND)
            ctx.blend_func = (gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
            stage.run(self.title_air,stage.hdr_fbo,opening=bookend,closing=card,warmth=values["warm"])
            ctx.disable(gl.BLEND)

    @staticmethod
    def screen_position(lens, centre):
        rel = np.asarray(centre)-lens.pos
        z = rel @ lens.f
        unit = 540/(max(.1,z)*lens.tan)
        return (540*lens.aspect+unit*(rel @ lens.r), 540-unit*(rel @ lens.u), unit, z)

    def prepare_letters(self,stage):
        import lettering
        from p3d import brand
        from petal_letters import Bracts
        self.bracts=Bracts(stage,self,PAGES)
        self.letters=lettering.Lettering(stage)
        colours={"cream":(1.,.93,.80),"gold":(1.,.76,.36),"white":(1.,.98,.94),"ink":(.02,.04,.12)}
        logo=brand.logo_rgba(height=int(520*self.letters.k))
        self.end_emblem=self.letters.picture(logo,1.)
        self.blocks={spec["id"]:lettering.Block(self.letters,spec,colours,{"emblem":logo}) for spec in self.cfg["words"]}

    def over(self,stage,t):
        closing=self.title_cues["card"]["enter"]
        alpha=kit.smooth(closing["t"],closing["t"]+closing["takes"],t)
        if alpha>0:
            height=146.
            width=height*self.end_emblem["w"]
            self.letters.put(self.end_emblem,960-width*.5,338-height,alpha=alpha,w=width,h=height)
        for block in self.blocks.values():
            block.draw(t,self.blocks)

    def grade(self, t):
        return {"exposure": self.shot(t)("exposure",t)}


class MeadowFlight(directed(Scene, ROUTES, PALETTE, 5, HOLDS)):
    reading_transition = None

    def draw(self, stage, lens, t, mirror):
        super().draw(stage, lens, t, mirror)
        if self.reading_transition:
            # Both garden views see the same traveling leaf. Its lettering has
            # one resolved outline throughout the optical transition.
            index, weight = self.reading_transition
            shot = self.forced_shot
            try:
                self.forced_shot = index-1
                before = self.lens(t, lens.aspect, (0,0))
                self.forced_shot = index
                after = self.lens(t, lens.aspect, (0,0))
            finally:
                self.forced_shot = shot
            pos = before.pos*(1-weight) + after.pos*weight
            forward = kit.unit(before.f*(1-weight) + after.f*weight)
            right = before.r*(1-weight) + after.r*weight
            level = kit.unit(np.cross(forward, (0,1,0)))
            roll = math.degrees(math.atan2(right @ np.cross(level, forward), right @ level))
            fov = before.fov*(1-weight) + after.fov*weight
            lens = kit.Lens(pos, pos+forward, fov, lens.focus, lens.blur, lens.aspect,
                            roll=roll, near=lens.near, far=lens.far)
        self.bracts.draw(stage, lens, t, mirror)

    def lens(self, t, aspect, jitter):
        lens = super().lens(t, aspect, jitter)
        for index,(start,end,_,_,meaning,_,_) in enumerate(PAGES):
            if start-.28 < t < end+.28:
                opening = kit.smooth(start-.28,start+.35,t)
                closing = 1-kit.smooth(end-.25,end+.28,t)
                pull = opening*closing
                leaf_depth = 1.12 if index in TRAVELING else (2.7 if meaning else 2.)
                lens.focus += (leaf_depth-lens.focus)*pull
                lens.blur += (.28-lens.blur)*pull
                break
        return lens


class MeadowStage(kit.Stage):
    """Let the garden carry the viewer across cuts and the final two petal releases."""

    def frame(self, scene, track, t, frame_index=0):
        render = super().frame
        # Start the first transition earlier to settle on the receiving figures
        # as the musical accent lands. Later shots trade places symmetrically.
        for index, lead, tail in ((1, .23, .07), (2, .15, .15), (3, .15, .15)):
            cut = scene.starts[index]
            if cut-lead < t < cut+tail:
                weight = kit.smooth(cut-lead, cut+tail, t)
                try:
                    if index > 1:
                        scene.reading_transition = (index, weight)
                    scene.forced_shot = index-1
                    outgoing = render(scene, track, t, frame_index)
                    scene.forced_shot = index
                    incoming = render(scene, track, t, frame_index)
                finally:
                    scene.forced_shot = None
                    scene.reading_transition = None
                return self.dissolve(outgoing, incoming, weight)

        # These bracts leave against the bright ridge. Dissolve the lit leaf
        # into its own clean, moving background, so its depth never snaps from
        # the fine letter strokes to the distant trees before the ink is gone.
        for index in (19, 20):
            end = PAGES[index][1]
            if end-.29 < t < end:
                try:
                    scene.bracts.release = "hold"
                    leaf = render(scene, track, t, frame_index)
                    scene.bracts.release = "clear"
                    garden = render(scene, track, t, frame_index)
                finally:
                    scene.bracts.release = None
                return self.dissolve(leaf, garden, kit.smooth(end-.29, end, t))
        return render(scene, track, t, frame_index)

    def dissolve(self, outgoing, incoming, weight):
        size = (self.W, self.H)
        return Image.blend(Image.frombytes("RGB", size, outgoing),
                           Image.frombytes("RGB", size, incoming), float(weight)).tobytes()


if __name__ == "__main__":
    kit.render("s05", MeadowFlight, MeadowStage)
