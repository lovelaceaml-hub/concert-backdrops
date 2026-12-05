"""Song 11: a blue-and-gold journey from the water below Zion to the Earth above it."""

import math
from os import environ
from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

import kit
import lettering
from s11_companions import Companions, seed_jewels, traveller

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand  # noqa: E402

sys.path.insert(0, str(ROOT))
from tools.s11_full2.models.wmscog_churches import BUILDINGS  # noqa: E402


SKY = """#version 330
"""

SKY_LIGHT = """
uniform sampler2D domeMap;
vec3 domeLight(vec3 ray,float lod) {
    vec2 d=vec2(atan(ray.x,-ray.z)/6.283185+.66,acos(clamp(ray.y,-1.,1.))/3.141593);
    return exp2(textureLod(domeMap,d,lod).rgb*4.)-1.;
}
vec3 skyColour(vec3 ray, vec3 sunrise, float t, float level, float dawn, float pastel) {
    float h = ray.y;
    float sun = max(0., dot(ray, sunrise));
    float horizon = exp(-abs(h-.025)*6.);
    vec3 indigo = mix(vec3(.0038,.0078,.026),vec3(.020,.043,.092),horizon);
    indigo *= .46+.80*level;
    vec2 cloudUV=vec2(atan(ray.x,-ray.z)*1.13,h*3.18);
    vec2 q=cloudUV*vec2(6.0,7.7)+vec2(t*.009,1.43);
    float broad=fbm2(q);
    float folded=fbm2(q*.91+vec2(1.2,0.27));
    float cloud=smoothstep(.37,.67,broad);
    float edge=max(0.,cloud-smoothstep(.41,.63,folded));
    float blueHour=.28+.72*smoothstep(-.08,.25,h);
    vec3 night=indigo+cloud*vec3(.024,.047,.094)*blueHour*(.25+.63*level);
    float halo=pow(sun,15.)*horizon;
    float rim=pow(sun,75.);
    night+=dawn*(vec3(.28,.109,.048)*halo+vec3(.43,.225,.105)*rim);
    night+=dawn*edge*vec3(.45,.225,.096)*(pow(sun,6.)+.06);
    night+=dawn*cloud*vec3(.093,.071,.118)*(.54+.46*horizon);
    vec3 day=mix(vec3(.35,.43,.67),vec3(.92,.69,.51),horizon);
    day=mix(day,vec3(.14,.43,.53),1.-smoothstep(-.46,-.04,h));
    day+=vec3(.19,.20,.245)*pow(broad,2.);
    day+=vec3(.31,.15,.06)*pow(sun,8.);
    // The same dusk hemisphere contributes to the sky, the glass and polished stone.
    vec3 dome=domeLight(ray,0.);
    float density=dot(dome,vec3(.23,.63,.14));
    float shelf=exp(-pow((h-.086)*4.8,2.));
    float edgeLight=smoothstep(.44,1.65,density)*shelf;
    vec3 indigoAir=vec3(.006,.008,.035)+vec3(.019,.016,.075)*dome.b;
    vec3 violetAir=vec3(.15,.077,.213)*edgeLight;
    vec3 silver=vec3(.24,.119,.079)*pow(max(0.,dot(ray,sunrise)),6.2)*edgeLight;
    night=.43*night+indigoAir*(.45+.51*level)
            +(violetAir+silver)*(.19+.72*dawn+.28*level);
    day+=.068*dome*vec3(.75,.67,.85);
    vec3 softDawn=mix(vec3(.105,.195,.33),vec3(.44,.275,.235),horizon);
    night+=softDawn*(.60+.37*dawn)+cloud*vec3(.115,.090,.075)*(.44+.53*dawn);
    night+=vec3(.21,.13,.068)*pow(dawn,2.)*(.41+.59*horizon);
    night+=vec3(.35,.17,.065)*pow(sun,3.8)*(.19+.48*dawn);
    return mix(night,day,pastel);
}
"""

SKY += (
    """
in vec2 uv;
out vec4 pixel;
uniform vec3 fw, rt, up, sunrise;
uniform float tanfov, aspect, t, level, dawn, pastel, skyDist;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec2 screen = uv * 2. - 1.;
    vec3 ray = normalize(fw + tanfov * (rt * aspect * screen.x + up * screen.y));
    pixel = vec4(skyColour(ray,sunrise,t,level,dawn,pastel),skyDist);
}
"""
)

SURFACE_VERTEX = """#version 330
in vec3 pos, nrm;
in vec2 st;
in float mat;
uniform mat4 vp;
uniform vec3 eye, fw;
uniform float mirror;
out vec3 p, n;
out vec2 uv;
out float depth;
flat out int material;
void main() {
    p = pos;
    n = nrm;
    uv = st;
    material = int(mat + .5);
    vec3 q = vec3(pos.x, pos.y*mirror, pos.z);
    gl_Position = vp * vec4(q, 1.);
    depth = max(.05, dot(q - vec3(eye.x, eye.y*mirror, eye.z), fw));
}
"""

STONE = (
    """#version 330
in vec3 p, n;
in vec2 uv;
in float depth;
flat in int material;
out vec4 pixel;
uniform vec3 eye, sunrise, sanctuary, beacon, firstFoot, secondFoot;
uniform float companions;
uniform float level, dawn, t, arrival, pulse, pastel;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec3 norm = n*inversesqrt(max(dot(n,n),1e-10));
    vec3 view = normalize(eye - p);
    vec3 key = normalize(sanctuary - p);
    vec3 leader = beacon - p;
    float keyAtten = 1. / (1. + dot(sanctuary-p,sanctuary-p)*.032);
    float falloff = 1. / (1. + dot(leader,leader)*.24);
    float warm = .20 + level * (.55*keyAtten*(.36+.64*max(0.,dot(norm,key))) +
                  .22*dawn*max(0., dot(norm,sunrise)));
    warm += .56*arrival*falloff;
    float blue = (.27+.14*level) * (.65+.35*dot(norm,normalize(vec3(-.5,1.,.8))));
    vec3 tint = vec3(.094,.145,.222);
    float rough = .65;
    if (material == 1) { tint = vec3(.35,.27,.192); rough = .48; }
    if (material == 2) { tint = vec3(.62,.36,.13); rough = .23; }
    if (material == 3) { tint = vec3(.083,.16,.29); rough = .32; }
    float textureGrain = .83 + .24*noise3(p*8.) + .12*noise3(p*1.7);
    vec2 stoneUV = vec2(p.x + .34*p.z, p.y + .13*p.z);
    vec2 block = abs(fract(vec2(stoneUV.x*1.15 + .5*floor(stoneUV.y*2.8),
                                stoneUV.y*2.8))-.5);
    float seams = 1. - .18*smoothstep(.465,.496,max(block.x,block.y));
    if (material < 2) textureGrain *= seams;
    float glint = pow(max(dot(norm,normalize(key+view)),0.),mix(85.,11.,rough));
    vec3 colour = tint * textureGrain * (blue*vec3(.46,.70,1.15)+warm*vec3(1.,.65,.34));
    colour += vec3(1.,.64,.24) * glint * keyAtten * (1.-rough) * (.12+.6*level);
    if (material == 4) {
        float ribs = .64+.36*pow(abs(sin(uv.x*89.)),4.);
        colour = vec3(.87,.40,.12) * (.23+.68*level+.24*pulse)*ribs;
    }
    if (material == 5) {
        float lead = pow(abs(sin((uv.x+uv.y)*28.)*sin((uv.x-uv.y)*32.)),.4);
        colour = vec3(.15,.42,.91) * (level+.15*pulse) * (.32+.68*lead);
    }
    if(material<4 || material==18 || material==19) {
        vec3 reflected=reflect(-view,norm);
        float grazing=pow(1.-abs(dot(norm,view)),3.);
        vec3 illumination=domeLight(reflected,2.5+2.5*rough);
        float veins=abs(noise3(p*vec3(.73,1.8,.66))-.49);
        float inlay=(1.-smoothstep(.012,.034,veins))*(.42+.58*noise3(p*6.5));
        vec3 swirls=vec3(.059,.049,.077)*inlay;
        colour+=swirls*(material<2 ? .51 : .12)*(.41+.59*level);
        colour+=illumination*vec3(.037,.027,.073)*(grazing+.08)*(.24+.55*level);
        if(material==18) colour=vec3(.11,.052,.018)*(.28+.75*warm)
                    +illumination*vec3(.13,.073,.031)*(.21+.78*grazing);
        if(material==19) colour=vec3(.042,.04,.075)*(.21+.76*warm)
                    +illumination*vec3(.024,.027,.040)*(.12+.60*grazing);
    }
    if(material==15) {
        vec3 refl=reflect(-view,norm);
        float bevel=pow(1.-max(dot(view,norm),0.),4.);
        vec3 sky=skyColour(refl,sunrise,t,level,dawn,0.);
        float floorY=(p.y-2.26)*.82;
        float sill=smoothstep(.02,.17,fract(floorY+view.y*.19))*(1.-smoothstep(.82,1.,fract(floorY)));
        float bayLight=.5+.5*cos(p.x*.80+.92*floor(floorY));
        float welcome=1.-smoothstep(2.8,7.9,p.y);
        float inset=.5+.5*cos(p.x*2.08+12.*refl.x+p.y*.16);
        float gallery=.23+.42*bayLight+.35*inset*inset;
        float interior=sill*gallery*(.082+welcome*.54);
        vec3 glass=vec3(.005,.014,.027)+sky*(.29+.47*bevel)
                    +domeLight(refl,.9)*vec3(.029,.036,.068)*(.32+.50*bevel);
        colour=glass*(.44+.65*level)+interior*vec3(.83,.34,.082)*(.28+.67*level);
    } else if(material==16 || material==17) {
        vec3 pearl=material==16 ? vec3(.37,.43,.48) : vec3(.28,.31,.34);
        colour=pearl*(.19*blue+2.3*warm*vec3(1.,.76,.54)+vec3(.072,.116,.18)*(.25+.64*level));
    } else if(material==11) {
        colour=vec3(.40,.19,.067)*(.21+level*.68)+glint*vec3(1.1,.74,.32);
    }
    if(material==20) {
        float grooves=.67+.33*cos(p.y*14.+p.x*.35);
        colour=vec3(.64,.265,.076)*grooves*(.17+.57*level)+.035;
    }
    if(companions>0. && material<3 && norm.y>.45) {
        vec2 feet[2]=vec2[2](firstFoot.xz,secondFoot.xz);
        vec3 dyes[2]=vec3[2](vec3(.12,.046,.013),vec3(.016,.051,.112));
        for(int i=0;i<2;i++) {
            vec2 d=p.xz-feet[i];
            float contact=exp(-dot(d*vec2(2.8,4.9),d*vec2(2.8,4.9)));
            vec2 projected=(d-vec2(.24,.42))*vec2(2.9,1.24);
            float penumbra=exp(-dot(projected,projected));
            float pool=exp(-dot(d,d)*1.55);
            colour*=1.-companions*(.25*contact+.28*penumbra);
            colour+=companions*pool*(1.-contact)*dyes[i];
        }
    }
    float haze = 1.-exp(-depth*(.004+.004*dawn));
    colour = mix(colour, vec3(.029,.050,.087)*(.22+.60*level), haze);
    if(pastel>0.) {
        vec3 air = skyColour(-view,sunrise,t,level,dawn,pastel);
        colour = mix(colour,air,pastel);
    }
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));      // a surface seen edge-on can give one sample a wild value: keep it in range
}
"""
)

WATER = (
    """#version 330
in vec3 p;
in float depth;
out vec4 pixel;
uniform sampler2D reflected;
uniform vec2 size;
uniform vec3 eye, sunrise, sanctuary;
uniform float t, level, dawn, pastel, reflections;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec2 q = p.xz;
    float fade = exp(-depth*.011);
    float a = sin(q.y*1.46 + q.x*.37 - t*.72);
    float b = sin(q.x*2.08 + q.y*.85 + t*.83);
    float c = sin(q.y*3.02 - q.x*.55 - t*1.2);
    vec3 ripple = normalize(vec3(.023*(a+b),1.,.032*(a+b+c)*fade));
    vec3 v = normalize(eye-p);
    float fresnel = pow(clamp(1.-dot(ripple,v),0.,1.),3.);
    vec2 at = gl_FragCoord.xy / size + vec2(b+a*.5,c+b*.35)*.008*fade;
    vec3 reflection = vec3(0.);
    if(reflections>0.) reflection = textureLod(reflected,clamp(at,vec2(.003),vec2(.997)),1.+1.5*(1.-fade)).rgb;
    vec3 light = normalize(vec3(sanctuary.x,7.,sanctuary.z)-p);
    float shine = pow(max(dot(ripple, normalize(light+v)),0.),23.);
    float dawnLight = pow(max(dot(reflect(-v,ripple),sunrise),0.),12.);
    vec3 colour = vec3(.025,.071,.127)*(.70+.46*level);
    colour+=skyColour(reflect(-v,ripple),sunrise,t,level,dawn,pastel)*(.11+.22*fresnel);
    colour += fresnel*(reflection*reflections*vec3(.70,.87,1.)*.50
                       + vec3(.015,.036,.062)*(.25+.7*level));
    colour += shine*vec3(.17,.09,.034)*level + dawnLight*dawn*fresnel*vec3(.35,.19,.09);
    colour+=domeLight(reflect(-v,ripple),3.)*vec3(.011,.012,.034)*fresnel;
    colour += vec3(.011,.019,.023)*(.5+.5*a*b)*fade*level;
    float mist = max(smoothstep(62.,131.,depth),.96*pastel);
    if(mist>0.) colour = mix(colour,skyColour(-v,sunrise,t,level,dawn,pastel),mist);
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));      // a surface seen edge-on can give one sample a wild value: keep it in range
}
"""
)

EARTH_VERTEX = """#version 330
in vec3 pos;
in vec2 st;
uniform mat4 vp;
uniform vec3 centre, eye, fw;
uniform vec2 spin;
uniform float radius, mirror;
out vec3 surface, world;
out vec2 uv;
out float depth;
vec3 rotate(vec3 p) {
    return vec3(spin.x*p.x+spin.y*p.z,p.y,spin.x*p.z-spin.y*p.x);
}
void main() {
    uv = st;
    surface = rotate(pos);
    world = centre + radius*surface;
    vec3 q = world * vec3(1.,mirror,1.);
    gl_Position = vp*vec4(q,1.);
    depth = dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw);
}
"""

EARTH_LIGHT = (
    """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 surface, world;
in vec2 uv;
in float depth;
out vec4 pixel;
uniform sampler2D dayMap, nightMap, landMap, weatherMap;
uniform vec3 eye, sun, sunrise;
uniform float level, day, t, dawn, arrival, coda, pastel, vanish;
uniform int atmosphere;
"""
    + (ROOT / "tools/mgl/data/s10/uhd/phase.glsl").read_text()
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec3 n = safeUnit(surface);
    vec3 view = safeUnit(eye-world);
    float facing = dot(n,view);
    if(facing<=0.) discard;
    float mu = dot(n,sun);
    float rim = pow(max(1.-facing,0.),3.4);

    if(atmosphere==1) {
        float edge=pow(max(1.-facing,0.),9.);
        float illuminated=smoothstep(-.15,.51,mu);
        vec3 c=mix(vec3(.032,.24,.91),vec3(1.37,.57,.15),illuminated*dawn);
        float nu=clamp(dot(sun,-view),-1.,1.);
        c*=.46+4.6*rayleighPhase(nu)+.23*miePhase(.68,nu);
        pixel=vec4(clamp(c*edge*(.22+.40*level)*(1.-coda)*(1.-vanish),0.,24.),max(depth,.05));
        return;
    }
    vec3 source=texture(dayMap,uv).rgb;
    vec3 city=texture(nightMap,uv).rgb;
    float land=texture(landMap,uv).r;
    // East and north tangent vectors convert the optical slant into UV displacements.
    vec3 east = safeUnit(vec3(-n.z, 0., n.x));
    vec3 north = safeUnit(cross(east, n));
    vec2 tangentLight = vec2(dot(sun,east), -dot(sun,north));
    vec2 slip = vec2(t*.000012, 0.);
    vec2 upper = uv + slip;
    float density = texture(weatherMap,upper).r;
    float coverage = smoothstep(.095,.84,density);
    float litCloud = density*density;
    float cloudShadow = smoothstep(.12,.74,texture(weatherMap,
                      upper+tangentLight*.0038/max(mu,.28)).r);
    vec3 ocean = mix(vec3(.003,.014,.045),pow(source,vec3(1.64))*.88+.012, .74);
    vec3 ground = pow(source,vec3(1.64))*vec3(.97,.95,.94);
    vec3 colour = mix(ocean,ground,land);
    float illuminated=smoothstep(-.23,.68,mu);
    colour*=(.08+.13*day)+(.18+.81*day)*illuminated;
    colour*=1.-.47*cloudShadow*illuminated;
    float oceanGlint=pow(max(0.,dot(n,safeUnit(sun+view))),31.)*(1.-land);
    colour+=vec3(.71,.40,.17)*oceanGlint*day*.29*(1.-coverage);
    vec3 cloudTint=mix(vec3(.025,.053,.093),vec3(.54,.59,.65),illuminated*(.83*day+.16));
    colour=mix(colour,cloudTint,coverage*.42);
    colour+=cloudTint*litCloud*.065*illuminated*day;
    float night=1.-smoothstep(-.14,.37,mu+.12*day);
    colour+=vec3(1.11,.59,.23)*pow(max(city.r,city.g),1.42)*(night*.76+.10)*arrival;
    colour+=rim*(vec3(.031,.20,.53)*(.36+.28*level)
                  +vec3(.75,.30,.057)*dawn*illuminated*.65);
    vec3 globeInk = vec3(.72,.23,.13)*(1.-.18*rim);
    colour = mix(colour, globeInk, coda);
    if(vanish>0.) colour=mix(colour,skyColour(-view,sunrise,t,level,dawn,pastel),vanish);
    if(any(isnan(colour))||any(isinf(colour))) discard;
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));
}
"""
)

POINT_FRAGMENT = """#version 330
in vec3 tone;
in float strength;
out vec4 pixel;
void main() {
    vec2 q = gl_PointCoord*2.-1.;
    float r = dot(q,q);
    float body = exp(-r*3.8)*(1.-smoothstep(.48,1.,r));
    pixel = vec4(tone*strength*body,0.);
}
"""

EARTH_POINTS = """#version 330
in vec3 fromDir, toDir;
in vec4 info;
uniform mat4 vp;
uniform vec3 centre, eye, fw;
uniform vec2 spin;
uniform float radius, t, arrival, day, level, dawn, pastel, px, vanish;
out vec3 tone;
out float strength;
void main() {
    bool river = info.w > .5;
    float index = fract(info.x + t*(.050+info.z*.020));
    float angle = acos(clamp(dot(fromDir,toDir),-.9999,.9999));
    vec3 direction = fromDir;
    if(river) {
        direction = (sin((1.-index)*angle)*fromDir + sin(index*angle)*toDir) / sin(angle);
    }
    vec3 p = vec3(spin.x*direction.x+spin.y*direction.z,direction.y,
                  spin.x*direction.z-spin.y*direction.x);
    float lifted = river ? .015+.092*sin(index*3.141593) : .0015;
    vec3 q = centre + radius*(1.+lifted)*p;
    float z = dot(q-eye,fw);
    gl_Position = vp*vec4(q,1.);
    float star = .74+.26*sin(t*(1.+2.*info.y)+info.y*88.);
    float edge = smoothstep(0.,.10,dot(p,normalize(eye-q)));
    float wake = smoothstep(info.y*.52, .15+info.y*.61, arrival);
    float fade = river ? smoothstep(0.,.10,index)*(1.-smoothstep(.88,1.,index)) : 1.;
    fade *= edge*(1.-pastel)*(1.-vanish);
    tone = mix(vec3(.29,.47,.89),vec3(1.,.60,.24),river ? .39+.40*info.y : .64+.36*info.y);
    strength = wake*fade*star*(river ? .11+.39*dawn : .055+.17*level)
               *info.z*(1.-.36*day);
    gl_PointSize = clamp(1.65 + px/max(z,1.)*(river ? .065 : .039)*info.z, 1.65, 5.0);
}
"""

ZION_POINTS = """#version 330
in vec3 local, anchor, surfaceN;
in vec4 info;
uniform mat4 vp;
uniform vec3 eye, fw, leader;
uniform float t, level, pulse, mirror, walkers, arrival, px, pointScale, pastel, choir, travel;
out vec3 tone;
out float strength;
out vec3 coatNormal, coatView;
out float coatShow, coatDistance;
void main() {
    float kind=info.w;
    vec3 p=local+anchor;
    float gait = t*2.6 + anchor.z*.77 + info.y;
    float show=1.;
    float intensity=.50;
    if (kind<.5) {
        p.y += .012*sin(gait+local.y);
        p.x += .021*sin(gait*.7+local.y*1.5)*local.y;
        show = choir*(.40+.60*smoothstep(.20,.83,level));
    } else if (kind<1.5) {
        float u = fract(info.x+travel*.030);
        float path = sin(u*2.95);
        p.x = 5. + anchor.x*pow(1.-u,.83) + 2.1*path + local.x;
        p.z = mix(12.,-23.,u) + local.z + anchor.z*.37;
        p.y = .10+local.y + 2.1*smoothstep(.61,.94,u) + .040*sin(gait);
        p.z += .09*sin(gait+local.x*11.)*(1.-smoothstep(.30,.70,local.y));
        show = walkers*smoothstep(.10,.27,u)*(1.-smoothstep(.92,1.,u));
        float humanBeat=smoothstep(108.,114.,t)*(1.-smoothstep(129.,141.,t));
        float apron=(1.-smoothstep(4.,8.,abs(p.x)))*(1.-smoothstep(4.,7.,abs(p.z+12.)));
        show*=1.-.93*apron*humanBeat;
        intensity=.64;
    } else if(kind<2.5) {
        p += vec3(.21*sin(t*.48+info.x*33.),.13*sin(t*.62+info.y*35.),.25*cos(t*.44+info.x*23.));
        show = .11+.31*level;
        intensity=.31;
    } else if(kind<3.5) {
        p=leader+local*(.74+.45*arrival);
        p.y+=.065*sin(t*.86+local.y);
        p.x+=.038*sin(t*.71+local.y*2.);
        show=arrival;
        intensity=.72;
    } else {
        // Conductor, centered ahead of the first row. The arms and baton share the same cue.
        float breath = sin(t*2.05)*.34 + pulse*.33;
        float lift = smoothstep(.18,.78,abs(local.x));
        p.y += lift*(.21+breath)*(local.x>0. ? 1.0 : .68);
        p.z += lift*.14*cos(t*2.05);
        show=choir;
        intensity=.70;
    }
    vec3 q=p*vec3(1.,mirror,1.);
    float z=dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw);
    gl_Position=vp*vec4(q,1.);
    coatNormal=surfaceN;
    coatView=eye-p;
    coatDistance=length(coatView);
    coatShow=show*(1.-pastel)*smoothstep(.9,3.5,z);
    float shimmer=.74+.26*sin(t*(.8+info.y*2.)+info.y*172.);
    float hue=info.z;
    tone=mix(vec3(.070,.32,.92),vec3(1.10,.58,.18),smoothstep(.15,.78,hue));
    strength=show*shimmer*intensity*(.15+.60*level+.24*pulse)*(1.-pastel)
             *smoothstep(.9,3.5,z);
    if(kind<1.5 || kind>3.5) {
        vec3 v=normalize(eye-p);
        float facing=dot(surfaceN,v);
        float silhouette=(1.-smoothstep(.11,.62,abs(facing)))*smoothstep(-.14,.04,facing);
        float accent=smoothstep(.82,.99,hue)*.35;
        tone=mix(vec3(.95,.46,.16),vec3(1.69,1.33,.87),.50+.43*hue);
        strength*=.013+.91*silhouette+.11*accent;
    }
    if (kind>2.5 && kind<3.5) strength*=1.4;
    float size = (kind>1.5 && kind<2.5) ? .022 : .018;
    float floorSize = kind<1.5 || kind>3.5 ? .98*pointScale : 1.50;
    gl_PointSize=clamp(floorSize + px/max(1.,z)*size,floorSize,7.0);
}
"""

ASSEMBLY = """#version 330
in vec3 orbit, destination;
in vec3 colour;
in vec2 info;
uniform mat4 vp;
uniform vec3 centre, right, up, toward, fw, eye;
uniform float t, px, fade, scale;
out vec3 tone;
out float strength;
void main() {
    float k=smoothstep(.12+info.x*.86,1.95+info.x*.69,t);
    vec3 local=mix(orbit,destination,k);
    float swell=sin(3.141593*k)*.12;
    local.xy += vec2(-orbit.y,orbit.x)*swell;
    vec3 p=centre+scale*(local.x*right+local.y*up+local.z*toward);
    gl_Position=vp*vec4(p,1.);
    float z=dot(p-eye,fw);
    tone=mix(vec3(1.,.67,.29),colour,k);
    strength=info.y*fade*smoothstep(0.,.42+info.x*.63,t)*(.74-.20*k);
    gl_PointSize=clamp(2.0+px/max(z,1.)*.050,2.,5.6);
}
"""


def earth_mesh():
    lon, lat = np.meshgrid(
        np.linspace(-np.pi, np.pi, 145), np.linspace(np.pi / 2, -np.pi / 2, 73)
    )
    xyz = directions(lon, lat)
    uv = np.stack((lon / (2 * np.pi) + 0.5, 0.5 - lat / np.pi), axis=-1)
    return kit._grid(xyz, uv, 0, wrap=True)


def directions(longitude, latitude):
    return np.stack(
        (
            np.sin(longitude) * np.cos(latitude),
            np.sin(latitude),
            np.cos(longitude) * np.cos(latitude),
        ),
        axis=-1,
    )


def moulding(x, y, z, height, radius, material):
    """An Ionic silhouette with a deep foot, fluted shaft and gilded capital."""
    profile = [
        (1.21, 0),
        (1.21, 0.035),
        (1.0, 0.06),
        (0.95, 0.095),
        (0.80, 0.12),
        (0.73, 0.82),
        (0.94, 0.875),
        (1.06, 0.90),
        (1.14, 0.94),
        (1.14, 1.0),
    ]
    shaft = kit.lathe(
        [[(r * radius, h * height) for r, h in profile]],
        around=28,
        mat=material,
        bump=lambda a, h, r: (
            r * (1 + 0.071 * np.cos(a * 14.0) * np.sin(np.pi * h / height) ** 2)
        ),
    )
    return kit.move(shaft, (x, y, z))


def sanctuary(x, z):
    """The New Jerusalem Pangyo Temple profile from s11_full2/s11_church.py."""
    b = kit.box
    base, top = 2.26, 11.44
    face, half, sag = z + 3.75, 8.68, 1.27
    glass, trim, plinth = 15, 16, 17
    left = x - 1.73
    portal_half, portal_top = 1.67, base + 2.65
    rad = (half * half + sag * sag) / (2.0 * sag)

    def front(dx):
        return face - rad + np.sqrt(rad * rad - dx * dx)

    def facade(y0, y1, material, a=-half, d=half, offset=0.0):
        across = np.linspace(a, d, max(4, round((d - a) * 4)))
        levels = np.array([y0, y1])
        points = np.stack(
            np.broadcast_arrays(
                x + across[None, :],
                levels[:, None],
                front(across)[None, :] + offset,
            ),
            axis=-1,
        )
        return kit.sheet(points, material, facing=(x, 6, z + 15))

    pieces = [
        b((x, 1.94, z - 0.7), (20.2, 0.68, 9.12), plinth),
        b((x, (base + top) / 2, z - 1.23), (17.37, top - base, 6.9), glass),
        facade(base, top, glass),
        facade(base, base + 1.29, glass, offset=0.023),
        facade(top + 0.51, top + 0.68, trim, offset=0.33),
        b((x, top + 0.62, z - 0.64), (17.8, 0.23, 8.94), plinth),
        b(
            (x + half + 0.05, (base + top) / 2, face - sag),
            (0.22, top - base + 0.29, 0.31),
            trim,
        ),
    ]
    for k in range(16):
        y = base + k * (top - base) / 15
        pieces.append(
            facade(y, y + (0.060 if k in (0, 15) else 0.037), trim, offset=0.035)
        )
        for side in (-1, 1):
            pieces.append(
                b((x + side * (half + 0.01), y, z - 0.89), (0.056, 0.042, 6.82), trim)
            )
    for dx in np.linspace(-half + 0.05, half - 0.05, 31):
        pieces.append(
            b(
                (x + dx, (base + top) / 2, front(dx) + 0.025),
                (0.021, top - base, 0.044),
                trim,
            )
        )
    for dx in np.linspace(-half + 0.27, half - 0.27, 22):
        pieces.append(b((x + dx, top + 0.54, z - 0.76), (0.046, 0.10, 8.37), trim))
    for dx in np.linspace(-half + 0.3, half - 0.3, 8):
        pieces.append(
            b((x + dx, top + 0.28, front(dx) + 0.09), (0.10, 0.58, 0.18), trim)
        )

    # The open ladder blade and displaced rectangular entrance identify the building.
    a, d = x - half - 1.84, x - half - 0.41
    z_blade = face - sag + 0.12
    for xx, high in ((a, top + 2.50), (d, top + 0.94)):
        pieces.append(
            b((xx, (base + high) / 2, z_blade), (0.12, high - base, 0.41), trim)
        )
    pieces.append(
        kit.tube([(a, top + 2.50, z_blade), (d, top + 0.94, z_blade)], 0.073, 8, trim)
    )
    for y in np.arange(base + 0.75, top + 0.94, 1.03):
        pieces.append(b(((a + d) / 2, y, z_blade), (d - a, 0.10, 0.33), trim))
    portal_z = float(front(left - x)) + 0.28
    for xx in (left - portal_half, left + portal_half):
        pieces.append(
            b(
                (xx, (base + portal_top) / 2, portal_z),
                (0.31, portal_top - base, 0.52),
                plinth,
            )
        )
    pieces.append(b((left, portal_top, portal_z), (3.64, 0.28, 0.54), plinth))
    pieces.append(b((left, base + 0.68, portal_z - 0.08), (2.96, 1.32, 0.19), 4))
    pieces.append(b((left, base + 1.43, portal_z + 0.40), (3.17, 0.13, 1.22), trim))
    for xx in np.linspace(left - 1.42, left + 1.42, 8):
        pieces.append(
            b((xx, base + 0.68, portal_z + 0.032), (0.028, 1.32, 0.033), trim)
        )
    # Side galleries keep Pangyo's curved blue front and the distinctive ladder
    # visible. A series of recessed arch bays makes the warm interior legible.
    for side in (-1,1):
        gallery_x=x+side*(half+2.81)
        for k in range(4):
            zz=face-.36-k*1.68
            width=1.76
            for post in (-1,1):
                xx=gallery_x+post*width
                pieces.append(moulding(xx,base-.16,zz,2.72,.16,17))
                pieces.append(b((xx,base+2.51,zz),(.54,.22,.50),18))
            theta=np.linspace(0,np.pi,37)
            arch=[(gallery_x+width*np.cos(a),base+2.56+1.05*np.sin(a),zz)
                  for a in theta]
            pieces.append(kit.tube(arch,.112,11,17))
            lip=[(xx,yy-.063,zz+.10) for xx,yy,zz in arch]
            pieces.append(kit.tube(lip,.028,8,18))
            if k==3:
                pieces.append(b((gallery_x,base+1.61,zz-.13),(3.46,3.42,.20),19))
                for j in (-1,0,1):
                    pieces.append(b((gallery_x+j*.85,base+1.63,zz+.008),(.65,1.74,.12),20))
        # The canopy and recessed ceiling have different reflectance, as do
        # the stone and the polished brass facing on each stair.
        pieces.append(b((gallery_x,base+3.78,face-2.65),(4.08,.36,6.51),17))
        pieces.append(b((gallery_x,base+3.54,face-2.62),(3.70,.135,6.24),18))
        for j in range(4):
            pieces.append(b((gallery_x,base-.13-j*.14,face+.14+j*.34),
                            (4.16+j*.19,.20,.45),19))
    # A deep canopy with a ribbed soffit and pendant lamps frames the doors.
    pieces.append(b((left,base+2.04,portal_z+.72),(4.16,.16,1.87),18))
    for j in range(13):
        pieces.append(b((left-1.85+j*.304,base+1.91,portal_z+.72),(.076,.105,1.79),17))
    for dx in (-1.30,0,1.30):
        pieces.append(b((left+dx,base+1.78,portal_z+1.21),(.13,.31,.13),20))
    return pieces


def lantern(x, y, z, scale=1.0):
    lens = kit.lathe(
        [[(0.072, 0), (0.155, 0.042), (0.151, 0.245), (0.09, 0.302)]], around=24, mat=4
    )
    brass = kit.lathe(
        [
            [(0.188, -0.045), (0.218, -0.013), (0.17, 0.031), (0.16, 0.052)],
            [
                (0.149, 0.246),
                (0.191, 0.256),
                (0.162, 0.276),
                (0.09, 0.334),
                (0.032, 0.391),
            ],
        ],
        around=24,
        mat=11,
    )
    strands = []
    a = np.linspace(0, 2 * np.pi, 7)[:-1]
    for theta in a:
        c, s = np.cos(theta), np.sin(theta)
        strands.append(
            kit.tube(
                [
                    (0.151 * c, 0.042, 0.151 * s),
                    (0.158 * c, 0.190, 0.158 * s),
                    (0.111 * c, 0.275, 0.111 * s),
                ],
                0.012,
                6,
                11,
            )
        )
    return kit.move(kit.join([lens, brass, *strands]), (x, y, z), scale=scale)


def near_shore():
    """Foreground rock and hand-cut metal to set the scale of the water reveal."""
    b = kit.box
    pieces = []
    for i, (x, z, r) in enumerate(
        [
            (-5.7, 11.4, 1.65),
            (-5.2, 9.64, 1.38),
            (-5.9, 8.3, 1.33),
            (-6.2, 7.8, 1.71),
            (-16.7, 3.4, 2.67),
            (-18.3, 6.0, 2.46),
        ]
    ):
        rock = [
            (0.01, 0.012),
            (0.84 * r, 0.012),
            (r, 0.18 * r),
            (0.89 * r, 0.25 * r),
            (0.615 * r, 0.40 * r),
            (0.34 * r, 0.46 * r),
            (0.01, 0.47 * r),
        ]
        shape = kit.lathe(
            [rock],
            around=21,
            mat=0,
            bump=lambda a, h, r: (
                r * (1.0 + 0.10 * np.cos(a * 6.0) + 0.13 * np.sin(a * 4.0))
            ),
        )
        pieces.append(kit.move(shape, (x, 0, z), turn=i * 0.71))
    # A graduated pair of shoreline lights, held over the near edge of the lake.
    for x, z, y in [(-5.32, 11.45, 0.60), (-15.5, 4.45, 0.32), (-10.3, -2.7, 0.08)]:
        pieces.extend(
            [
                b((x, y - 0.09, z), (0.77, 0.24, 0.69), 0),
                moulding(x, y, z, 0.80, 0.19, 1),
                lantern(x, y + 0.78, z, 1.25),
            ]
        )
    return pieces


def distant_zion(x):
    """Use the existing Church of God catalogue for the far terraces."""
    sites = [
        ("kr_banghwa_seoul", -17, -50, 1.9, 0.28),
        ("kr_gwangsan_gwangju", 17, -50, 1.2, -0.22),
        ("kr_hyangnam_hwaseong", -28, -59, 2.5, 0.30),
        ("kr_seryu_suwon", 27, -59, 2.7, -0.28),
        ("kr_namyang_hwaseong", -24, -76, 4.6, -0.12),
        ("kr_yullyang_cheongju", 28, -78, 4.5, 0.21),
        ("kr_dangjin", -37, -69, 3.6, 0.22),
        ("kr_jeju", 38, -70, 2.2, -0.36),
        ("kr_sangdaewon_seongnam", 12, -74, 3.1, -0.06),
        ("kr_seongnam_jungang", -11, -67, 3.4, 0.21),
        ("kr_yulha_gimhae", 49, -85, 3.8, -0.25),
        ("kr_jiphyeon_sejong", -47, -84, 3.7, 0.19),
    ]
    catalogue = {site["id"]: site for site in BUILDINGS}
    pieces = []
    for name, px, pz, elevation, rotation in sites:
        model = []
        for part in catalogue[name]["parts"]:
            kind = part["kind"]
            xx, yy, zz = part["x"], part["y0"], -part["z"]
            w, h, d = part["w"], part["h"], part["d"]
            col = part["col"]
            mat = {"white": 17, "pearl": 17, "glass": 15, "teal": 15, "warm": 4}.get(
                col, 0
            )
            if kind in ("box", "canopy"):
                # Only windows emit. A catalogue's warm limestone roof is solid.
                if mat == 4:
                    mat = 1
                block = kit.box((0, h / 2, 0), (w, h, d), mat)
                model.append(
                    kit.move(block, (xx, yy, zz), turn=part.get("rot", 0))
                )
            elif kind in ("windows", "glass_band"):
                face = part["face"]
                normal_z = {"front": 1, "back": -1}.get(face, 0)
                normal_x = {"left": -1, "right": 1}.get(face, 0)
                across_x = face in ("front", "back")
                cols, rows = part.get("n", 1), part.get("rows", 1)
                cell_w, cell_h = w / cols, h / rows
                for col_index in range(cols):
                    across = (col_index + 0.5) * cell_w - w / 2
                    for row in range(rows):
                        sy = yy + (row + 0.5) * cell_h
                        tint = 15 if (col_index + 2 * row) % 4 else 4
                        width = cell_w * (0.67 if kind == "windows" else 0.998)
                        height = cell_h * (0.68 if kind == "windows" else 0.995)
                        center = (
                            xx + across * across_x + 0.10 * normal_x,
                            sy,
                            zz + across * (not across_x) + 0.10 * normal_z,
                        )
                        dims = (
                            (width, height, 0.18) if across_x else (0.18, height, width)
                        )
                        model.append(kit.box(center, dims, tint))
        # Distant churches sit on planted hillside plinths that meet the lake.
        profile = [(6.45,0.),(6.15,elevation*.23),(5.1,elevation*.73),
                   (4.95,elevation-.08),(4.45,elevation+.025),(.01,elevation+.025)]
        foot = kit.lathe([profile], around=19, mat=0,
                         bump=lambda a,h,r: r*(1.+.10*np.cos(3*a)+.055*np.sin(7*a)))
        pieces.append(kit.move(foot, (x+px, 0, pz)))
        pieces.append(
            kit.move(
                kit.join(model), (x + px, elevation, pz), scale=0.25, turn=math.degrees(rotation)
            )
        )
    return pieces


def architecture(zion, rng):
    x, z = zion["centre_x"], zion["church_z"]
    b = kit.box
    pieces = sanctuary(x, z)
    # Layered blue stone promenades with a separate, processional stair up the axis.
    for i in range(9):
        y = 0.12 + i * 0.225
        front = -7.6 - i * 2.27
        width = 29.5 - i * 0.84
        pieces.append(b((x, y * 0.5, front - 0.98), (width, y, 2.38), 0))
        pieces.append(
            b((x, 0.5 * y + 0.031, front + 0.19), (width + 0.12, y + 0.065, 0.23), 1)
        )
        for j in (-1, 1):
            rx = x + j * (width * 0.5 - 0.40)
            pieces.append(b((rx, y + 0.18, front - 0.39), (0.47, 0.36, 0.45), 0))
            pieces.append(moulding(rx, y + 0.26, front - 0.39, 0.76, 0.16, 2))
            cap = kit.lathe(
                [
                    [
                        (0.17, 0),
                        (0.188, 0.065),
                        (0.14, 0.12),
                        (0.115, 0.30),
                        (0.153, 0.34),
                    ],
                    [(0.157, 0.34), (0.119, 0.43), (0.013, 0.49)],
                ],
                around=16,
                mat=2,
            )
            glass = kit.lathe([[(0.106, 0.12), (0.108, 0.32)]], around=16, mat=4)
            pieces.extend(
                [
                    kit.move(cap, (rx, y + 0.91, front - 0.39)),
                    kit.move(glass, (rx, y + 0.91, front - 0.39)),
                ]
            )
            if i > 1:
                pieces.append(
                    b((rx - j * 2.9, y + 0.26, front - 0.79), (5.94, 0.17, 0.16), 2)
                )
        for offset in (-9.0, -6.0, -3.0, 3.0, 6.0, 9.0):
            pieces.append(
                b((x + offset, y + 0.026, front + 0.25), (0.10, 0.051, 0.28), 4)
            )
    pieces.append(b((x, 1.06, -28.2), (26.1, 2.12, 8.6), 0))
    for row in range(3):
        y = 2.05 + 0.39 * row
        zz = zion["choir_z"] - row * 1.41
        pieces.append(b((x, y - 0.18, zz), (22.8, 0.39, 1.62), 0))
        pieces.append(b((x, y + 0.019, zz + 0.78), (22.9, 0.075, 0.115), 2))
    # Reflecting platforms of the lower approach. Lamplight sits inside apertures.
    for side in (-1, 1):
        for i in range(12):
            xx = x + side * (15.4 + i * 1.05)
            zz = -21.5 - i * 4.14
            y = 1.4 + i * 0.32
            pieces.extend(
                [
                    b((xx, y * 0.5, zz), (6.8, y, 6.6), 0),
                    b((xx, y + 0.08, zz), (6.94, 0.16, 6.77), 1),
                ]
            )
            for k in (-1, 1):
                pieces.append(
                    moulding(
                        xx + k * 1.65, y + 0.13, zz + 0.2, 2.1 + (i % 2) * 0.35, 0.25, 1
                    )
                )
                pieces.append(
                    b((xx + k * 1.65, y + 2.08, zz + 0.20), (0.164, 0.21, 0.164), 4)
                )
    podium = kit.lathe(
        [
            [(1.63, 0), (1.63, 0.064), (1.49, 0.13), (1.46, 0.25)],
            [(1.46, 0.25), (0.003, 0.25)],
        ],
        around=56,
        mat=3,
    )
    podium_rim = kit.lathe(
        [[(1.61, 0.056), (1.63, 0.09), (1.54, 0.151)]], around=56, mat=2
    )
    pieces.extend(
        [kit.move(podium, (x, 1.38, -18.65)), kit.move(podium_rim, (x, 1.38, -18.65))]
    )
    # Irregular silhouettes behind Zion and the occasional dark, near-water islet.
    for i, side in enumerate((-1, 1, -1, 1)):
        zz = -43.0 - i * 9.0
        xs = np.linspace(-14, 47, 76) + side * 12
        ridge = 1.0 + 6.2 * np.sin(np.linspace(0, np.pi, len(xs))) ** 1.6
        ridge *= 0.72 + 0.28 * np.sin(xs * 0.41 + i) ** 2
        ridge += rng.uniform(-0.43, 0.38, len(xs))
        depth = np.array([0.0, -4.0, -9.0, -17.0])
        points = np.stack(
            np.broadcast_arrays(
                xs[None, :],
                ridge[None, :] * np.array([0.0, 0.69, 1.0, 0.58])[:, None],
                zz + depth[:, None] + xs[None, :] * 0.10 * side,
            ),
            axis=-1,
        )
        pieces.append(kit.sheet(points, 0, facing=(0, 1, 0)))
    for xx, zz, r in [
        (-18, 4, 1.15),
        (14, 3, 0.55),
        (-9, -4, 1.3),
        (27, -9, 2.4),
        (-18, -14, 2.7),
    ]:
        flank = [
            (0.62 * r, 0.008),
            (0.93 * r, 0.10 * r),
            (r, 0.24 * r),
            (0.71 * r, 0.42 * r),
            (0.28 * r, 0.55 * r),
            (0.015, 0.59 * r),
        ]
        pieces.append(
            kit.move(
                kit.lathe(
                    [flank],
                    around=20,
                    mat=0,
                    bump=lambda a, h, rr: (
                        rr
                        * (1.0 + 0.11 * np.sin(a * 3.0 + 2.0) + 0.08 * np.cos(a * 7.0))
                    ),
                ),
                (xx, 0, zz),
            )
        )
    pieces.extend(near_shore())
    for side in (-1, 1):
        px = x + side * (14.8 if side > 0 else 16.5)
        pz = -10.7 if side > 0 else -7.8
        pieces.append(b((px, 0.32, pz), (2.05, 0.64, 2.38), 0))
        pieces.append(moulding(px, 0.57, pz, 3.36, 0.48, 1))
        pieces.append(b((px, 4.06, pz), (1.28, 0.36, 1.26), 2))
        pieces.append(lantern(px, 4.25, pz, 2.44))
    pieces.extend(distant_zion(x))
    return kit.join(pieces)


def random_ellipse(rng, n, center, radii):
    normal = rng.normal(size=(n, 3))
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    radius = rng.uniform(0.53, 1.0, (n, 1))
    return np.asarray(center) + normal * radius * np.asarray(radii)


def limb(rng, count, a, b, width):
    f = rng.random((count, 1))
    return (
        (1 - f) * np.asarray(a) + f * np.asarray(b) + rng.normal(0, width, (count, 3))
    )


def person(rng, count, role):
    """Seeded samples of a tailored torso, collar, head and articulated limbs."""
    head = random_ellipse(rng, count // 8, (0, 1.45, 0), (0.128, 0.163, 0.125))
    data = [(head, 0.57)]
    for side in (-1, 1):
        data.append(
            (
                limb(
                    rng,
                    count // 10,
                    (side * 0.105, 0.75, 0),
                    (side * 0.143, 0.065, 0),
                    0.050,
                ),
                0.12,
            )
        )
        if role == "conductor":
            elbow = (side * 0.46, 1.07, 0.13)
            hand = (side * 0.79, 1.23, 0.18)
        elif role == "brass":
            elbow = (side * 0.235, 0.96, 0.19)
            hand = (side * 0.08, 1.13, 0.30)
        else:
            elbow = (side * 0.257, 0.91, 0.041)
            hand = (side * 0.14, 0.90, 0.20)
        data.extend(
            [
                (limb(rng, count // 18, (side * 0.195, 1.20, 0), elbow, 0.040), 0.11),
                (limb(rng, count // 19, elbow, hand, 0.033), 0.22),
                (random_ellipse(rng, count // 22, hand, (0.048, 0.063, 0.042)), 0.70),
            ]
        )
    if role == "conductor":
        data.append((limb(rng, 95, (0.77, 1.24, 0.18), (0.99, 1.69, 0.23), 0.013), 1.0))
    return data


ZION_COATS = """#version 330
in vec3 coatNormal, coatView;
in float coatShow, coatDistance;
uniform float level;
out vec4 pixel;
void main() {
    if (coatShow < .075) discard;
    vec3 n=normalize(coatNormal), v=normalize(coatView);
    float fill=.53+.47*abs(dot(n,normalize(vec3(-.46,.76,.48))));
    float edge=pow(1.-abs(dot(n,v)),3.);
    vec3 linen=vec3(.15,.20,.28)*fill*(.53+.16*level)
               +vec3(.34,.21,.13)*pow(fill,4.)*.42
               +mix(vec3(.47,.48,.69),vec3(1.29,.77,.43),fill)*edge*.32;
    pixel=vec4(linen*(.42+.58*smoothstep(.07,.45,coatShow)),coatDistance);
}
"""

def zion_points(cfg, rng):
    data, coats = [], []
    model=traveller(True)
    cloth=seed_jewels(model,24000,481)
    def shell(profile, offset=(0,0,0)):
        angle=np.linspace(0,2*np.pi,17)
        rings=np.asarray([[rx*np.cos(angle), h+angle*0, rz*np.sin(angle)] for h,rx,rz in profile])
        return kit.sheet(rings.transpose(0,2,1)+offset)

    def cast_silhouette(scale, seated=False):
        # Complete low-detail silhouettes reach from the hem through the head and sleeves.
        # Their poses share the same body placement as the particles and the reflection.
        if seated:
            tunic=[(.52,.25,.157),(.88,.241,.155),(1.16,.245,.154),(1.25,.24,.146),(1.31,.09,.076)]
            head=shell([(1.30,.054,.053),(1.40,.113,.106),(1.52,.111,.112),(1.61,.016,.016)])
            shoulder,elbow,hand=(.20,1.20,0),(.28,.96,.16),(.11,1.08,.28)
        else:
            tunic=[(.69,.277,.174),(.99,.265,.168),(1.29,.258,.165),(1.46,.270,.161),
                   (1.52,.224,.135),(1.57,.098,.084)]
            head=shell([(1.57,.069,.068),(1.68,.108,.125),(1.80,.139,.142),
                        (1.913,.111,.128),(1.975,.012,.015)])
            shoulder,elbow,hand=(.246,1.441,.018),(.316,1.173,.084),(.265,.99,.23)
        elements=[shell(tunic),head]
        for side in (-1,1):
            arm=np.asarray([shoulder,elbow,hand])*[side,1,1]
            elements.append(kit.tube(arm,.050,9,0))
            if not seated:
                elements.append(shell([(.095,.053,.063),(.37,.071,.078),(.69,.093,.106),(.81,.086,.095)],
                                      (side*.128,0,0)))
                elements.append(shell([(.018,.069,.117),(.068,.065,.121),(.108,.053,.080)],
                                      (side*.128,0,.04)))
        vertices,triangles=kit.join(elements)
        flat=vertices[triangles.reshape(-1)]
        return np.column_stack((flat[:,:3]*scale,flat[:,3:6]))
    cloth_faces=cast_silhouette(.83)
    orchestra_coats=cast_silhouette(1.,seated=True)

    def garment(count):
        sites=cloth[rng.choice(len(cloth),count,replace=False)]
        return [(np.column_stack((sites[:,:3]*.83,sites[:,3:6])),.68)]

    def add(samples, anchor, phase, variation, kind, garment_mesh=None):
        if garment_mesh is not None:
            p, n = garment_mesh[:,:3], garment_mesh[:,3:]
            info = np.broadcast_to([phase, variation, .72, kind], (len(p),4))
            coats.append(np.column_stack((p,np.broadcast_to(anchor,p.shape),info,n)))
        for points, hue in samples:
            repeats = np.broadcast_to(
                [phase, variation, hue, kind], (len(points), 4)
            ).copy()
            repeats[:, 1] = (variation + 0.21 * rng.random(len(points))) % 1.0
            repeats[:, 2] = np.clip(hue + 0.20 * rng.random(len(points)), 0, 1)
            pos=points[:,:3]
            if points.shape[1]==6:
                normal=points[:,3:]
            else:
                centre=pos.mean(axis=0)
                normal=(pos-centre)*[1.0,.52,1.4]
            normal=normal/np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-7)
            data.append(np.column_stack((pos,np.broadcast_to(anchor,pos.shape),repeats,normal)))

    x = cfg["centre_x"]
    for row, number in enumerate(cfg["choir_count"]):
        for i in range(number):
            xx = x + (i - (number - 1) / 2) * 1.13
            arc = 0.009 * (xx - x) ** 2
            anchor = (xx, 2.11 + row * 0.39, cfg["choir_z"] - row * 1.41 + arc)
            add(
                garment(cfg["choir_sparks"]),
                anchor,
                rng.random(),
                rng.random(),
                0,
                cloth_faces,
            )
    for side in (-1, 1):
        for i in range(7):
            anchor = (
                x + side * (1.4 + (i % 4) * 1.37),
                1.57 + (i // 4) * 0.23,
                -21.5 - (i // 4) * 1.4,
            )
            add(
                person(rng, cfg["brass_sparks"], "brass"),
                anchor,
                rng.random(),
                rng.random(),
                0,
                orchestra_coats,
            )
    add(person(rng, 960, "conductor"), (x, 1.59, -18.65), 0, 0.42, 4, orchestra_coats)
    for i in range(cfg["walkers"]):
        anchor = (rng.uniform(-14.0, 14.0), 0, rng.uniform(-3.6, 3.6))
        add(
            garment(cfg["walker_sparks"]),
            anchor,
            rng.random(),
            rng.random(),
            1,
            cloth_faces,
        )
    points = rng.uniform([-22, 0.18, -53], [33, 15, 6], (3600, 3))
    add([(points, 0.32)], (0, 0, 0), 0, 0.1, 2)
    # Each drifting point carries an independent phase.
    data[-1][:, 6] = rng.random(len(points))
    data[-1][:, 7] = rng.random(len(points))
    # A single flame ahead of the pilgrims. Braided arcs taper to one tip.
    u = np.linspace(0., 1., 135)
    threads = []
    for i in range(8):
        angle = i * np.pi / 4 + 5.7 * u
        width = (0.035 + 0.37 * np.sin(np.pi * u) ** 0.8) * (1.1 - 0.40 * u)
        threads.append(np.column_stack((np.cos(angle) * width + .21*u*u,
                                        2.1*u - .82, np.sin(angle)*width)))
    points = np.vstack(threads)
    add([(points, 0.91)], (0, 0, 0), 0, 0.49, 3)
    data[-1][:, 6] = rng.random(len(points))
    return np.vstack(data),np.vstack(coats)


def orchestra(cfg):
    """Three-dimensional bells, tubing, valves and handrails among the sapphire players."""
    items = []
    x0 = cfg["centre_x"]
    for side in (-1, 1):
        for i in range(7):
            x = x0 + side * (1.4 + (i % 4) * 1.37)
            y = 1.57 + (i // 4) * 0.23 + 1.05
            z = -21.5 - (i // 4) * 1.4 + 0.20
            reach = 0.48 + 0.10 * (i % 3)
            bell = kit.lathe(
                [
                    [
                        (0.032, 0),
                        (0.038, 0.20),
                        (0.064, 0.33),
                        (0.125, 0.44),
                        (0.161, 0.495),
                        (0.162, 0.516),
                    ],
                    [(0.161, 0.516), (0.150, 0.515), (0.115, 0.443), (0.078, 0.376)],
                ],
                around=18,
                mat=2,
            )
            vertices, faces = bell
            vertices[:, [1, 2]] = vertices[:, [2, 1]]
            vertices[:, [4, 5]] = vertices[:, [5, 4]]
            vertices[:, :3] += [x, y, z + 0.12]
            items.append((vertices, faces))
            curve = kit.curve(
                [
                    (x, y, z + 0.18),
                    (x - 0.12, y - 0.17, z + 0.16),
                    (x - 0.13, y - 0.17, z + reach * 0.46),
                    (x, y - 0.05, z + reach * 0.54),
                ],
                24,
            )
            items.append(kit.tube(curve, 0.021, 8, 2))
            for j in range(3):
                items.append(
                    kit.box(
                        (x - 0.09 + j * 0.09, y + 0.073, z + 0.18),
                        (0.053, 0.105, 0.07),
                        2,
                    )
                )
    return kit.join(items)


def global_points(cfg, cities, rng):
    count = cfg["city_count"]
    weights = np.sqrt(cities[:, 2])
    hubs = cities[rng.choice(len(cities), count, p=weights / weights.sum())]
    radius = 0.35 + 0.75 * (hubs[:, 2] / 1e6) ** 0.32
    lat = np.radians(hubs[:, 1] + rng.normal(0, 1, count) * radius)
    lon = np.radians(
        hubs[:, 0] + rng.normal(0, 1, count) * radius / np.maximum(0.25, np.cos(lat))
    )
    source = directions(lon, lat)
    size = np.clip(rng.lognormal(-0.41, 0.44, count), 0.24, 2.2)
    result = [
        np.column_stack((source, source, rng.random((count, 2)), size, np.zeros(count)))
    ]
    # Choose well-spaced metropolitan origins so the converging paths form readable bands.
    destination = directions(np.radians(126.98), np.radians(37.56))
    network = []
    march = np.argsort(-cities[:, 2])
    for i in march:
        lon, lat = np.radians(cities[i, :2])
        origin = directions(lon, lat)
        if -0.96 < origin @ destination < 0.92 and all(
            origin @ n < 0.965 for n in network
        ):
            network.append(origin)
        if len(network) == cfg["river_count"]:
            break
    count = cfg["river_points"]
    for origin in network:
        jitter = rng.normal(0, 0.024, (count, 3))
        source = origin + jitter
        source /= np.linalg.norm(source, axis=1, keepdims=True)
        endpoint = np.broadcast_to(destination, (count, 3))
        result.append(
            np.column_stack(
                (
                    source,
                    endpoint,
                    rng.random((count, 2)),
                    rng.uniform(0.55, 1.38, count),
                    np.ones(count),
                )
            )
        )
    return np.vstack(result)


def assembly_points(cfg, rng):
    art = brand.logo_points(n=cfg["actors"], seed=7)
    keep = (art["part"] != brand.PARTS.index("globe")) & (
        art["covered"].max(axis=1) < 0.52
    )
    x, y, z = (art[a][keep] for a in ("x", "y", "z"))
    cx = brand.GC[0] / brand.A_H
    cy = brand.GC[1] / brand.A_H - 0.5
    radius = brand.RD / brand.A_H
    end = np.column_stack(((x - cx) / radius, (y - cy) / radius, z / radius))
    heading = np.arctan2(end[:, 1], end[:, 0]) + rng.normal(0, 0.19, len(end))
    r = rng.uniform(1.15, 3.20, len(end))
    start = np.column_stack(
        (r * np.cos(heading), r * np.sin(heading), rng.uniform(-0.92, 0.18, len(end)))
    )
    info = np.column_stack((art["order"][keep], art["weight"][keep]))
    return np.column_stack((start, end, art["rgb"][keep] ** 2.2, info))


class Scene:
    mirrored = True
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.track = kit.Track(cfg["camera"])
        self.look = kit.Track(cfg["look"])
        self.earth = cfg["earth"]
        self.zion = cfg["zion"]
        self.coda = cfg["coda"]
        self.centre = np.array(self.earth["centre"])
        self.rng = np.random.default_rng(cfg["seed"])
        self.sky = stage.screen(SKY)
        context = stage.ctx
        store = ROOT / "assets" / "earth"
        with Image.open(ROOT/"tools/mgl/data/s11/qwantani-dusk-log.png") as probe:
            self.dome=context.texture(probe.size,3,probe.convert("RGB").tobytes())
            self.dome.build_mipmaps()
            self.dome.repeat_y=False
        textures = []
        weather = ROOT / "tools/mgl/data/s10/uhd"
        # Source credits and transformation details are next to the shared planet maps.
        for path, mode in ((weather/"bmng-december.jpg", "RGB"),
                           (store/"night_4096.jpg", "RGB"),
                           (store/"land_4096.png", "L"), (weather/"weather.jpg", "L")):
            with Image.open(path) as source:
                tex_image = source.convert(mode)
                tex = context.texture(
                    tex_image.size, len(tex_image.getbands()), tex_image.tobytes()
                )
                tex.build_mipmaps()
                tex.repeat_y = False
                textures.append(tex)
        self.maps = textures
        self.sphere_p = context.program(
            vertex_shader=EARTH_VERTEX, fragment_shader=EARTH_LIGHT
        )
        self.sphere = stage.mesh(self.sphere_p, earth_mesh())
        self.stone_p = context.program(
            vertex_shader=SURFACE_VERTEX, fragment_shader=STONE
        )
        self.terraces = stage.mesh(self.stone_p, architecture(self.zion, self.rng))
        self.brass = stage.mesh(self.stone_p, orchestra(self.zion))
        self.water_p = context.program(
            vertex_shader=SURFACE_VERTEX, fragment_shader=WATER
        )
        self.water = stage.mesh(
            self.water_p,
            kit.quad(
                (-145, 0, 42),
                (155, 0, 42),
                (155, 0, -173),
                (-145, 0, -173),
                facing=(0, 1, 0),
            ),
        )
        self.world_p, self.world_sparks = self.points(
            context,
            EARTH_POINTS,
            global_points(self.earth, np.load(store / "cities.npy"), self.rng),
            "3f 3f 4f",
            ("fromDir", "toDir", "info"),
        )
        particles, coats = zion_points(self.zion, self.rng)
        self.coat_p = context.program(vertex_shader=ZION_POINTS, fragment_shader=ZION_COATS)
        coat_buffer=context.buffer(np.ascontiguousarray(coats,"f4").tobytes())
        self.coats=context.vertex_array(self.coat_p,[(coat_buffer,"3f 3f 4f 3f","local","anchor","info","surfaceN")])
        self.zion_p, self.zion_sparks = self.points(
            context,
            ZION_POINTS,
            particles,
            "3f 3f 4f 3f",
            ("local", "anchor", "info", "surfaceN"),
        )
        self.assembly_p, self.assembly = self.points(
            context,
            ASSEMBLY,
            assembly_points(self.coda, self.rng),
            "3f 3f 3f 2f",
            ("orbit", "destination", "colour", "info"),
        )
        theta = self.rng.uniform(0, 2 * np.pi, 2250)
        phi = self.rng.uniform(0.04, 1.27, len(theta))
        far = directions(theta, phi) * 126.0
        far += [5, 0, -16]
        # Roofline stars are set in deep space and shimmer slowly.
        stars = np.column_stack(
            (
                far,
                np.zeros_like(far),
                self.rng.random((len(far), 3)),
                np.full(len(far), 2.0),
            )
        )
        stars[:, 8] *= 0.36
        self.star_p, self.stars = self.points(
            context, ZION_POINTS, np.column_stack((stars,np.zeros_like(far))), "3f 3f 4f 3f", ("local", "anchor", "info", "surfaceN")
        )
        self.companions = Companions(stage)
        self.setup_words(stage)

    @staticmethod
    def points(context, shader, points, layout, names):
        program = context.program(vertex_shader=shader, fragment_shader=POINT_FRAGMENT)
        buf = context.buffer(np.ascontiguousarray(points, "f4").tobytes())
        return program, context.vertex_array(program, [(buf, layout, *names)])

    def setup_words(self, stage):
        self.letters = L = lettering.Lettering(stage)
        colours = {
            "cream": (1.0, 0.93, 0.80),
            "white": (1.0, 0.98, 0.94),
            "gold": (1.0, 0.76, 0.36),
            "ink": (0.014, 0.029, 0.076),
            "rose": (0.29, 0.013, 0.049),
            "navy": (0.009, 0.036, 0.105),
        }
        full = brand.logo_rgba(height=max(152, int(490 * L.k)), ss=3)
        disk = brand.logo_rgba(
            height=max(152, int(490 * L.k)), parts=("ring", "globe", "grid"), ss=3
        )
        self.full_logo = L.picture(full, 1.0)
        self.disk_logo = L.picture(disk, 1.0)
        self.blocks = {}
        for spec in ([] if environ.get("S11_REMOTION_TYPE") == "1" else self.cfg["words"]):
            block = lettering.Block(L, spec, colours, {"emblem": full})
            if "glint" in spec:
                block.spec["_glint"] = colours[spec["glint"]]
            self.blocks[spec["id"]] = block

    def lens(self, t, aspect, jitter):
        tr = self.track
        return kit.Lens(
            tr("pos", t),
            tr("look", t),
            tr("fov", t),
            tr("focus", t),
            tr("blur", t),
            aspect,
            roll=tr("roll", t),
            far=330.0,
            jitter=(0.0, 0.0),
        )

    def lighting(self, t):
        look = self.look
        level, day, dawn, walkers, arrival = (
            look(name, t) for name in ("level", "day", "dawn", "walkers", "arrival")
        )
        chord = self.coda["chord"]
        pastel = kit.smooth(chord, self.coda["day_full"], t)
        day += (.18+.32*kit.smooth(24.,205.,t))*(1.-day)*(1.-pastel)
        dawn += .34*(1.-dawn)*(1.-pastel)
        pulse = sum(
            0.48 * math.exp(-(((t - cue - 0.14) / 0.84) ** 2))
            for cue in self.zion["climax_cues"]
        )
        pulse += 0.36 * math.exp(-(((t - chord - 0.14) / 0.72) ** 2))
        sunrise = kit.unit([0.70, 0.11 + 0.29 * dawn, -0.88])
        return dict(
            t=t,
            level=level,
            day=day,
            dawn=dawn,
            walkers=walkers,
            arrival=arrival,
            pastel=pastel,
            pulse=pulse,
            sunrise=tuple(sunrise),
        )

    def leader(self, t):
        # One guide at a time, ahead of the procession. It returns to the same sanctuary.
        cue = max(
            (k for k in self.zion["leader_cues"] if k <= t + 7.5),
            default=self.zion["leader_cues"][0],
        )
        u = kit.smooth(cue - 7.5, cue + 11.0, t)
        light = kit.smooth(cue - 7.5, cue - 4.0, t) * (
            1.0 - kit.smooth(cue + 6.0, cue + 11.2, t)
        )
        migration = (
            self.zion["centre_x"] + 4.3 * math.sin(math.pi * u),
            2.5 + u * 3.1 + 1.2 * math.sin(math.pi * u),
            -8.5 - u * 19.0,
        )
        apparition = kit.smooth(
            self.zion["procession"], self.zion["procession"] + 2.4, t
        )
        apparition *= 1.0 - kit.smooth(
            self.zion["procession"] + 7, self.zion["procession"] + 11, t
        )
        if apparition > light:
            return (self.zion["centre_x"], 8.0 - 3.0 * apparition, -15.0), apparition
        return migration, light

    def draw(self, stage, lens, t, mirror):
        context = stage.ctx
        values = self.lighting(t)
        base = kit.lens_values(lens, mirror)
        base.update(values,domeMap=6)
        self.dome.use(6)
        pastel = values["pastel"]
        coda = self.coda
        reflection = (1.0 - kit.smooth(10.0, 14.5, lens.pos[1])) * (
            1.0 - kit.smooth(0.88, 0.998, pastel)
        )
        if mirror < 0 and reflection <= 0.0:
            return
        people, welcome = self.companions.cast(t)
        leader, guide = self.leader(t)
        key = (self.zion["centre_x"], 6.1, self.zion["church_z"] + 4.0)
        base.update(sanctuary=key, beacon=leader, leader=leader)
        choir = kit.smooth(
            self.zion["first_choir"] - 1.0, self.zion["first_choir"] + 3.0, t
        )
        travel = max(0.0, t - self.zion["walk_start"]) + 0.3 * max(
            0.0, t - self.zion["procession"]
        )

        if mirror > 0:
            context.disable(gl.DEPTH_TEST)
            stage.run(self.sky, stage.ms, **base, skyDist=lens.focus)
            context.enable(gl.DEPTH_TEST)

        angle = (
            self.earth["turn"]
            + min(t, self.earth["motion_stop"]) * self.earth["turn_rate"]
        )
        rim = kit.smooth(self.earth["rim_start"], self.earth["rim_peak"], t)
        sun = tuple(kit.unit([1.0 - 0.23 * rim, 0.27, 0.37 + 0.55 * rim]))
        planet = dict(
            base,
            centre=tuple(self.centre),
            spin=(math.cos(angle), math.sin(angle)),
            radius=self.earth["radius"],
            sun=sun,
            dayMap=2,
            nightMap=3,
            landMap=4,
            weatherMap=5,
            coda=kit.smooth(coda["chord"], coda["ink_full"], t),
            vanish=kit.smooth(coda["ink_full"] - 0.70, coda["ink_full"], t),
            arrival=kit.smooth(
                self.earth["arrival"] - 16, self.earth["arrival"] + 16, t
            )
            * (0.35 + 0.65 * values["level"]),
        )
        if t < coda["ink_full"] and (mirror > 0 or lens.pos[1] < 6.5):
            for i, tex in enumerate(self.maps, 2):
                tex.use(i)
            kit.put(self.sphere_p, **planet, atmosphere=0)
            self.sphere.render()
        if pastel < 0.999:
            kit.put(self.stone_p, **base, companions=welcome,
                    firstFoot=people[0][0] if people else (0, 0, 0),
                    secondFoot=people[1][0] if people else (0, 0, 0))
            self.terraces.render()
            if choir > 0.01:
                self.brass.render()
        pixels=(stage.H if mirror>0 else stage.H/2)/(2*lens.tan)
        self.companions.draw(base, t, people, welcome, pixels)
        if pastel < .97:
            kit.put(self.coat_p, **dict(base, arrival=guide, choir=choir, travel=travel))
            self.coats.render(gl.TRIANGLES)
        if mirror > 0:
            if reflection > 0.0:
                stage.mirror_tex.use(1)
            kit.put(
                self.water_p,
                **base,
                reflected=1,
                size=(stage.W, stage.H),
                reflections=reflection,
            )
            self.water.render()

        context.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        context.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = context.fbo
        target.depth_mask = False
        height = stage.H if mirror > 0 else stage.H / 2
        px = height / (2 * lens.tan)
        point_scale = (height / 270.0) ** 0.5
        if mirror > 0 and t < coda["ink_full"]:
            shell = dict(planet, radius=self.earth["radius"] * 1.021)
            kit.put(self.sphere_p, **shell, atmosphere=1)
            self.sphere.render()
            kit.put(self.world_p, **planet, px=px)
            self.world_sparks.render(gl.POINTS)
            if pastel < 0.97:
                kit.put(self.star_p, **base, px=px, pointScale=point_scale)
                self.stars.render(gl.POINTS)
        if pastel < 0.97:
            people = dict(
                base,
                arrival=guide,
                choir=choir,
                travel=travel,
                px=px,
                pointScale=point_scale,
            )
            kit.put(self.zion_p, **people)
            self.zion_sparks.render(gl.POINTS)
        if mirror > 0 and coda["chord"] < t < coda["ink_full"]:
            # Match the Earth silhouette at the camera tangent so the ring assembles in place.
            plane, radius, depth = self.logo_plane(lens)
            plane -= lens.f * 0.075
            fade = 1.0 - kit.smooth(coda["ink_start"] + 0.7, coda["ink_full"], t)
            assemble = dict(
                base,
                centre=tuple(plane),
                right=tuple(lens.r),
                toward=tuple(-lens.f),
                scale=radius,
                px=px,
                fade=fade,
                t=t - coda["chord"],
            )
            kit.put(self.assembly_p, **assemble)
            self.assembly.render(gl.POINTS)
        target.depth_mask = True
        context.disable(gl.BLEND)

    def logo_plane(self, lens):
        depth = (self.centre - lens.pos) @ lens.f
        radius = self.earth["radius"]
        offset = radius**2 / depth
        return (
            self.centre - lens.f * offset,
            radius * math.sqrt(1.0 - (radius / depth) ** 2),
            depth - offset,
        )

    def over(self, stage, t):
        L = self.letters
        L.exposure = self.track("exposure", t)
        c = self.coda
        if t > c["ink_start"]:
            lens = self.lens(t, L.aspect, (0, 0))
            plane, radius, depth = self.logo_plane(lens)
            display_radius = 540 * radius / (lens.tan * depth)
            off = plane - lens.pos
            scale = display_radius / radius
            raw_height = display_radius * (brand.A_H / brand.RD) * 1.12
            shift = kit.smooth(c["rise_at"], c["settle"], t)
            box_x = (
                540 * L.aspect
                + (off @ lens.r) * scale
                - brand.GC[0] * display_radius / brand.RD
            )
            box_y = (
                540
                - (off @ lens.u) * scale
                + (brand.GC[1] - brand.A_YC) * display_radius / brand.RD
            )
            end_x, end_y, end_h = c["card_emblem"]
            x = box_x + (end_x - box_x) * shift
            y = box_y + (end_y - box_y) * shift
            h = raw_height + (end_h - raw_height) * shift
            w = h * self.full_logo["w"]
            ink = kit.smooth(c["ink_start"], c["ink_full"], t)
            solid = kit.smooth(c["ink_start"] + 0.90, c["ink_full"], t)
            L.put(self.disk_logo, x - w / 2, y - h / 2, alpha=float(ink), w=w, h=h)
            L.put(self.full_logo, x - w / 2, y - h / 2, alpha=float(solid), w=w, h=h)
        for block in self.blocks.values():
            block.draw(t, self.blocks)

    def grade(self, t):
        x = kit.smooth(self.coda["chord"], self.coda["day_full"], t)
        return {
            "exposure": self.track("exposure", t),
            "vignette": 0.20 - 0.16 * x,
            "peak": (1.0, 0.95 + 0.035 * x, 0.89 + 0.075 * x),
            "glowAmount": 0.072 - 0.038 * x,
        }


if __name__ == "__main__":
    kit.render("s11", Scene)
