"""Song 11: a blue-and-gold journey from the water below Zion to the Earth above it."""

from bisect import bisect_right
import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

import kit
import lettering

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand  # noqa: E402


SKY_LIGHT = """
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
    night+=dawn*(vec3(.42,.145,.061)*halo+vec3(.43,.225,.105)*rim);
    night+=dawn*edge*vec3(1.12,.56,.205)*(pow(sun,6.)+.13);
    night+=dawn*cloud*vec3(.093,.071,.118)*(.54+.46*horizon);
    vec3 day=mix(vec3(.54,.61,.89),vec3(1.02,.77,.62),horizon);
    day=mix(day,vec3(.24,.57,.66),1.-smoothstep(-.46,-.04,h));
    day+=vec3(.19,.20,.245)*pow(broad,2.);
    day+=vec3(.31,.15,.06)*pow(sun,8.);
    return mix(night,day,pastel);
}
"""

SKY = (
    """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec2 uv;
out vec4 pixel;
uniform vec3 fw, rt, up, sunrise;
uniform float tanfov, aspect, t, level, dawn, pastel, skyDist, space, moon;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec2 xy=uv*2.-1.;
    vec3 ray=safeUnit(fw+tanfov*(rt*aspect*xy.x+up*xy.y));
    vec3 colour=skyColour(ray,sunrise,t,level,dawn,pastel);
    if(space>.1) {
        vec3 gal=safeUnit(vec3(-.17,.77,.64));
        float plane=abs(dot(ray,gal));
        vec2 q=vec2(atan(ray.x,-ray.z),ray.y);
        float cloud=pow(fbm2(q*vec2(15.,29.)+2.4),2.);
        vec3 deep=vec3(.002,.0035,.010)+exp(-plane*7.5)*cloud*vec3(.035,.037,.077);
        deep+=vec3(.025,.043,.126)*cloud*pow(max(0.,dot(ray,safeUnit(vec3(.71,.23,-.47)))),4.);
        colour=mix(colour,deep,space*(1.-pastel));
    }
    if(moon>.0) {
        vec3 m=safeUnit(vec3(.18,.232,-.94));
        float d=length(ray-m);
        colour+=moon*(vec3(.051,.09,.18)*exp(-d*36.)
                       + vec3(.70,.78,.94)*(1.-smoothstep(.011,.013,d)));
    }
    pixel=vec4(colour,skyDist);
}
"""
)

AIR = (
    """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec2 uv;
out vec4 pixel;
uniform sampler2D sceneColor;
uniform vec3 eye, fw, rt, up, sunrise, sanctuary, beacon;
uniform float tanfov, aspect, t, level, dawn, pulse, pastel, shaft, guide, mist, skyDist, heavens, column, titleLight;
uniform vec3 wordOrigin, wordRight, wordUp, wordTint;
uniform float wordAir, wordGesture;
uniform vec3 heartOrigin;
uniform float heartLight;
"""
    + kit.NOISE
    + """
float cone(vec3 p,vec3 origin,vec3 axis,float width) {
    vec3 d=p-origin;
    float l=dot(d,axis);
    float r=length(d-l*axis);
    float w=.17+max(0.,l)*width;
    return exp(-r*r/(w*w))*smoothstep(-.4,.7,l)*exp(-max(0.,l)*.031);
}
void main() {
    vec2 screen=uv*2.-1.;
    vec3 ray=safeUnit(fw+tanfov*(rt*aspect*screen.x+up*screen.y));
    float z=texture(sceneColor,uv).a;
    if(abs(z-skyDist)<.055) z=95.;
    float maxD=min(z/max(dot(ray,fw),.35),96.);
    float stride=maxD/16.;
    vec3 result=vec3(0.);
    float trans=1.;
    vec3 portal=sanctuary+vec3(0.,-1.8,1.2);
    for(int i=0;i<16;i++) {
        float u=(float(i)+.55)/16.;
        float d=maxD*u*u;
        vec3 p=eye+ray*d;
        vec2 ripple=p.xz*.086+vec2(t*.015,t*.004);
        float fog=noise2(ripple)*.63+.37*noise2(ripple*2.5+3.1);
        float layer=exp(-abs(p.y-.75)*.82);
        float bank=exp(-abs(p.y-5.6)*.23)*smoothstep(.48,.81,fog);
        float ocean=exp(-abs(p.y-3.7)*.38)*smoothstep(.49,.76,fog);
        float outer=smoothstep(11.,29.,abs(p.x-5.)) + smoothstep(41.,69.,-p.z);
        float density=mist*(.019*layer*(.37+fog)+.014*bank+.0021)
                     +.068*outer*ocean*(.36+.64*heavens);
        float across=cone(p,portal,safeUnit(vec3(-.48,.37,.74)),.09)
                     +cone(p,portal+vec3(2.2,1.4,0.),safeUnit(vec3(.42,.62,.49)),.072)
                     +.55*cone(p,portal+vec3(-2.8,-.4,0.),safeUnit(vec3(-.17,.80,.33)),.056);
        float leader=guide*cone(p,beacon,safeUnit(vec3(-.08,.96,-.13)),.15);
        vec3 key=vec3(.037,.075,.150)*(.56+.50*level);
        vec3 lightSample=p+sunrise*max(0.,(15.-p.y)/max(sunrise.y,.18));
        float opening=noise2(lightSample.xz*vec2(.064,.11)+vec2(8.1,2.7));
        float alley=lightSample.x*.21+lightSample.z*.10;
        float channel=.53+.28*cos(alley+.58)+.19*cos(alley*2.21-1.22);
        float lightColumns=smoothstep(.43,.73,opening*.63+channel*.37);
        float towards=pow(max(dot(ray,sunrise),0.),3.);
        key+=dawn*vec3(.22,.11,.049)*towards;
        key+=heavens*vec3(2.25,1.14,.49)*lightColumns*towards;
        key+=(shaft+.48*pulse)*across*vec3(1.90,1.02,.42);
        key+=leader*vec3(1.25,.64,.22);
        vec3 residue=(p-vec3(-13.1,1.3,-10.5))*vec3(.16,.79,.063);
        key+=titleLight*exp(-dot(residue,residue))*vec3(.082,.038,.015);
        float stepSize=stride*max(.1,2.*u);
        float absorbed=1.-exp(-stepSize*density);
        result+=trans*absorbed*key;
        trans*=1.-absorbed;
    }
    if(column>0.) {
        vec2 origin=vec2(sanctuary.x,sanctuary.z-4.55);
        vec2 rayXZ=ray.xz;
        float nearest=max(0.,dot(origin-eye.xz,rayXZ)/max(.012,dot(rayXZ,rayXZ)));
        vec3 line=eye+nearest*ray;
        float rise=smoothstep(11.8,15.,line.y)*(1.-smoothstep(25.,41.,line.y));
        float occ=(1.-smoothstep(maxD-.18,maxD+.80,nearest));
        float r=length(line.xz-origin)/(.73+.08*max(0.,line.y-12.));
        float core=.62*exp(-8.*r*r)+.35*exp(-1.6*r*r)+.15*exp(-.38*r*r);
        result+=column*core*rise*occ*vec3(2.1,1.02,.39);
    }
    if(wordAir>0.) {
        float distance=dot(wordOrigin-eye,fw)/dot(ray,fw);
        vec3 delta=eye+ray*distance-wordOrigin;
        float x=dot(delta,wordRight), y=dot(delta,wordUp);
        float visible=smoothstep(distance-.5,distance+.7,maxD);
        float softFog=exp(-x*x*.020-y*y*.15)*wordAir*visible;
        // The bow dips through the haze; the other cue's two edges meet in the middle.
        float bow=y+4.7-.048*x*x;
        float joined=y+5.0-.20*sqrt(x*x+.30);
        float ribbon=mix(bow,joined,wordGesture);
        float light=exp(-ribbon*ribbon*1.1-x*x*.040)*softFog;
        result=result*(1.-.28*softFog)+wordTint*(.007*softFog+.060*light);
        trans*=1.-.32*softFog;
    }
    if(heartLight>0.) {
        vec3 offset=heartOrigin-eye;
        float nearHeart=dot(ray,offset);
        vec3 miss=offset-ray*nearHeart;
        float visible=1.-smoothstep(maxD-.2,maxD+.5,nearHeart);
        result+=exp(-dot(miss,miss)*5.2)*visible*heartLight*vec3(.18,.045,.034);
    }
    if(any(isnan(result))||any(isinf(result))) discard;
    pixel=vec4(clamp(result*(1.-pastel),0.,24.),min(.82,1.-trans)*(1.-pastel));
}
"""
)

SURFACE_VERTEX = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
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
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 p, n;
in vec2 uv;
in float depth;
flat in int material;
out vec4 pixel;
uniform vec3 eye, sunrise, sanctuary, beacon;
uniform float level, dawn, t, arrival, pulse, pastel, performance, shadowStrength, crescendo;
uniform sampler2DShadow shadowMap;
uniform mat4 shadowVP;
uniform vec3 shadowRay;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
const float PI=3.14159265;
vec3 light(vec3 albedo, float metal, float rough, vec3 n, vec3 v, vec3 l, vec3 e) {
    vec3 h=safeUnit(v+l);
    float nv=max(.05,dot(n,v));
    float nl=max(0.,dot(n,l));
    float nh=max(0.,dot(n,h));
    float vh=max(0.,dot(v,h));
    float a=pow(rough,4.);
    float d=a/max(PI*pow(nh*nh*(a-1.)+1.,2.),.001);
    float k=pow(rough+1.,2.)*.125;
    float visibility=1./((nv*(1.-k)+k)*(nl*(1.-k)+k));
    vec3 f0=mix(vec3(.044),albedo,metal);
    vec3 f=f0+(1.-f0)*pow(1.-vh,5.);
    return (albedo*(1.-metal)*(1.-f)/PI+.25*d*visibility*f)*nl*e;
}
float visibilityAt(vec3 location,vec3 normal) {
    if(shadowStrength<=0.) return 1.;
    vec3 q=(shadowVP*vec4(location,1.)).xyz*.5+.5;
    if(any(lessThan(q,vec3(.003))) || any(greaterThan(q,vec3(.997)))) return 1.;
    float bias=.00053+.00065*(1.-max(0.,dot(normal,shadowRay)));
    float z=clamp(q.z-bias,0.,1.);
    vec2 size=vec2(textureSize(shadowMap,0));
    float w=(1.90+1.35*(1.-performance));
    float c=texture(shadowMap,vec3(q.xy,z))*.23;
    c+=texture(shadowMap,vec3(q.xy+w*vec2(-.63,-.38)/size,z))*.18;
    c+=texture(shadowMap,vec3(q.xy+w*vec2(.36,-.68)/size,z))*.17;
    c+=texture(shadowMap,vec3(q.xy+w*vec2(-.60,.65)/size,z))*.17;
    c+=texture(shadowMap,vec3(q.xy+w*vec2(.71,.46)/size,z))*.15;
    c+=texture(shadowMap,vec3(q.xy+w*vec2(.13,.83)/size,z))*.10;
    return 1.-shadowStrength*(1.-c);
}
void main() {
    vec3 v=safeUnit(eye-p);
    vec3 norm=safeUnit(n);
    vec3 base=vec3(.087,.130,.172);
    float metal=0.;
    float rough=.72;
    if(material==1) {base=vec3(.69,.55,.36);rough=.52;}
    if(material==2) {base=vec3(.92,.54,.17);metal=.86;rough=.27;}
    if(material==3) {base=vec3(.057,.125,.202);rough=.28;metal=.51;}
    if(material==6) {base=vec3(.030,.085,.22);rough=.44;}
    if(material==7) {base=vec3(.13,.26,.52);rough=.36;metal=.26;}
    if(material==8) {base=vec3(.56,.29,.079);rough=.48;metal=.63;}
    if(material==9) {base=vec3(.56,.65,.81);rough=.57;}
    if(material==10) {base=vec3(.021,.049,.123);rough=.55;}
    if(material==11) {base=vec3(.83,.62,.28);rough=.27;metal=.88;}
    if(material==13) {
        float burl=pow(.5+.5*sin(p.y*148.+5.1*noise3(p*4.)),3.);
        base=mix(vec3(.285,.084,.026),vec3(.75,.287,.070),burl);
        rough=.34;
    }
    if(material==14) {base=vec3(.090,.033,.018);rough=.26;}
    if(material<2) {
        vec2 tile=(abs(norm.y)>.57 ? p.xz : vec2(p.x+.47*p.z,p.y))*vec2(.91,1.8);
        tile.x+=.5*floor(tile.y);
        vec2 seam=abs(fract(tile)-.5);
        float grout=smoothstep(.456,.495,max(seam.x,seam.y));
        float grain=noise3(p*18.);
        float veining=pow(abs(sin(15.*p.y+3.4*p.x+8.8*noise3(p*1.22))),8.);
        float marble=.74+.26*noise3(p*.89)+.12*grain+.15*veining;
        base*=marble*(1.-grout*.62);
        base*=.78+.26*hash2(floor(tile));
        norm=safeUnit(norm+.053*(grain-.5)*vec3(.3,.45,.21));
        rough+=.10*grain;
    }
    if(material==6 || material==10) {
        float weave=.79+.21*sin(uv.x*130.)*sin(uv.y*241.);
        float seam=exp(-pow((fract(uv.x*4.+.5)-.5)*36.,2.));
        float brocade=pow(max(0.,sin(uv.x*84.+3.4*sin(uv.y*35.))*sin(uv.y*93.)),4.);
        base*=weave*(1.+.33*brocade);
        base+=vec3(.044,.064,.12)*seam;
        rough+=.08*brocade;
    }
    float castLight=visibilityAt(p,norm);
    float nv=clamp(dot(norm,v),0.,1.);
    vec3 refle=reflect(-v,norm);
    float rim=pow(1.-nv,3.1);
    vec3 amber=vec3(1.0,.53,.21);
    vec3 sapphire=vec3(.26,.55,1.);
    vec3 keyPoint=sanctuary+vec3(-1.9,.52,4.95);
    vec3 keyVec=keyPoint-p;
    vec3 sidePoint=vec3(13.8,8.6,-17.5)-p;
    vec3 fillPoint=vec3(1.4,5.5,-18.1)-p;
    vec3 beaconVec=beacon-p;
    float keyGain=(12.+21.*level)/(3.5+dot(keyVec,keyVec));
    float sideGain=(11.+25.*level)/(4.5+dot(sidePoint,sidePoint));
    float fillGain=(2.+9.*performance)/(2.5+dot(fillPoint,fillPoint));
    float guideGain=12.*arrival/(2.5+dot(beaconVec,beaconVec));
    vec3 colour=base*(1.-metal*.72)*(vec3(.038,.063,.115)*(.45+.60*level)
                  +vec3(.07,.035,.021)*dawn);
    colour+=light(base,metal,rough,norm,v,safeUnit(keyVec),amber*keyGain*mix(.57,1.,castLight));
    colour+=light(base,metal,rough,norm,v,safeUnit(sidePoint),sapphire*sideGain*mix(.42,1.,castLight));
    colour+=light(base,metal,rough,norm,v,safeUnit(fillPoint),amber*fillGain*mix(.24,1.,castLight));
    colour+=light(base,metal,rough,norm,v,safeUnit(beaconVec),amber*guideGain);
    colour+=light(base,metal,rough,norm,v,sunrise,vec3(1.9,.88,.39)*dawn*.62*castLight);
    vec3 environment=mix(vec3(.031,.053,.101),vec3(.16,.23,.39),smoothstep(-.12,.62,refle.y));
    environment+=vec3(.34,.19,.095)*pow(max(0.,dot(refle,safeUnit(keyVec))),7.);
    environment+=vec3(1.40,.69,.23)*dawn*pow(max(0.,dot(refle,sunrise)),16.);
    float studio=pow(max(0.,dot(refle,safeUnit(fillPoint))),23.);
    environment+=vec3(1.6,.93,.52)*studio*(.27+.91*performance);
    colour+=environment*(metal*(.55*base+vec3(.14))+.12*rim);
    colour*=.78+.22*castLight;
    if(material==4) {
        float panes=.68+.24*sin(uv.x*43.)*sin(uv.y*18.);
        float edge=pow(clamp(uv.y,0.,1.),2.);
        colour=mix(vec3(.39,.13,.032),vec3(1.65,.83,.28),panes)
               *(.37+.91*level+.52*pulse)*(1.-.37*edge);
    }
    if(material==12) {
        float wave=exp(-pow((p.z-beacon.z)*.31,2.));
        float ribs=.67+.33*sin(uv.x*52.)*sin(uv.y*17.);
        float response=exp(-pow((p.z+29.-crescendo*1.71)*.24,2.))*smoothstep(.0,.5,crescendo);
        colour=vec3(1.04,.47,.115)*ribs*(.11+.41*level+.66*arrival*wave+.88*response);
    }
    if(material==5) {
        float lead=pow(abs(sin((uv.x+uv.y)*26.)*sin((uv.x-uv.y)*30.)),.33);
        vec3 stained=mix(vec3(.018,.13,.36),vec3(.052,.35,.62),.43+.43*sin(uv.y*14.));
        colour=stained*(.34+1.19*level)*(.21+.81*lead);
    }
    if(material==6 || material==10) colour+=rim*vec3(.028,.088,.276)*(.35+.82*level);
    if(material==7) {
        float sparks=pow(noise3(p*73.+vec3(0,t*.24,0)),6.);
        colour+=vec3(.105,.26,.69)*(.080+rim*.39)*(.5+level)
              + sparks*vec3(.19,.38,.88)*(.63+level);
    }
    float haze=1.-exp(-depth*(.006+.004*max(dawn,.15)));
    colour=mix(colour,vec3(.024,.043,.083)*(.37+.62*level),haze*.81);
    if(pastel>0.) colour=mix(colour,skyColour(-v,sunrise,t,level,dawn,pastel),.90*pastel);
    if(any(isnan(colour))||any(isinf(colour))) discard;
    pixel=vec4(clamp(colour,0.,24.),max(depth,.05));
}
"""
)

FIGURE_VERTEX = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 pos, nrm;
in vec2 st;
in float mat;
in vec4 figure;
uniform mat4 vp;
uniform vec3 eye, fw;
uniform float mirror,t,pulse,travel,walkers;
out vec3 p,n;
out vec2 uv;
out float depth;
flat out int material;
void main(){
    vec3 q=pos;
    n=nrm;
    float role=figure.w;
    material=int(mat+.5);
    if(role>1.5 && role<2.5 && material>=20){
        material-=20;
        float breath=sin(t*2.05)*.34+pulse*.33;
        float lift=smoothstep(.17,.76,abs(pos.x));
        q.y+=lift*(.24+breath)*(pos.x>0.?1.:.67);
        q.z+=lift*.14*cos(t*2.05);
    } else if(role>3.5 && material>=40){
        bool bow=material>=49;
        material-=40;
        float stroke=sin(t*(2.7+.13*sin(figure.x))+.20*figure.x)*(.12+.10*pulse);
        float wrist=bow?1.:smoothstep(.055,.24,pos.z);
        q+=wrist*vec3(-.46,.84,-.12)*stroke;
    } else if(role<.5){
        q.x+=.023*sin(t*.91+figure.x*.23)*q.y*q.y;
        q.y+=.018*sin(t*1.1+figure.z*.81);
    }
    if(role<1.5 || role>3.5){
        float variance=.5+.5*sin(figure.x*15.78+figure.z*1.93);
        q.x*=mix(.89,1.075,variance);
        q.y*=mix(.94,1.06,.5+.5*cos(figure.x*32.1+figure.z*2.17));
        if(pos.y<.70 && role<.5) q.x+=.015*sin(t*.73+pos.y*4.0+figure.x);
    }
    if(role>1.5 && role<2.5){
        q.xz *= -1.;
        n.xz *= -1.;
    }
    if(role>2.5 && role<3.5){
        float u=fract(figure.y+travel*(.051+figure.z*.013));
        float fade=smoothstep(.15,.28,u)*(1.-smoothstep(.82,.98,u));
        float activity=smoothstep(.07,.55,walkers);
        q*=mix(.025,1.,activity*fade);
        float yaw=.36*sin(q.y*2.7+figure.y*4.4+t*2.);
        q.x+=yaw*.062;
        q.z+=.027*sin(t*3.+figure.y*61.);
        p=q+vec3(5.+figure.x*pow(1.-u,.72)+2.0*sin(u*3.14),
                 .10+1.87*smoothstep(.57,.98,u)+.036*sin(t*3.9+figure.y*43.),
                 mix(7.5,-21.3,u)+figure.z*1.8);
    }else{
        p=q+figure.xyz;
    }
    uv=st;
    q=p*vec3(1.,mirror,1.);
    gl_Position=vp*vec4(q,1.);
    depth=max(.05,dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw));
}
"""


WATER = (
    """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 p;
in float depth;
out vec4 pixel;
uniform sampler2D reflected;
uniform vec2 size;
uniform vec3 eye, sunrise, sanctuary;
uniform float t, level, dawn, pastel, reflections, titleLight;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec2 q=p.xz;
    vec3 v=safeUnit(eye-p);
    float fade=exp(-depth*.017);
    float a=sin(dot(q,vec2(.54,1.35))+t*.57);
    float b=sin(dot(q,vec2(1.33,.46))-t*.79);
    float c=sin(dot(q,vec2(-.69,3.18))+t*.98);
    float d=sin(dot(q,vec2(4.22,4.69))-t*1.21);
    float e=sin(dot(q,vec2(7.30,-1.37))+t*1.87);
    vec3 ripple=safeUnit(vec3(.018*a+.027*b-.018*c+.014*d+.012*e,1.,
                               (.041*a+.014*b+.031*c+.021*d-.008*e)*fade));
    vec3 reflectedRay=reflect(-v,ripple);
    float fresnel=.045+.955*pow(clamp(1.-dot(ripple,v),0.,1.),4.);
    vec2 offset=vec2(ripple.x,ripple.z)*.14*fade;
    vec2 at=gl_FragCoord.xy/size+offset;
    vec3 reflection=vec3(0.);
    if(reflections>0.) reflection=textureLod(reflected,clamp(at,vec2(.003),vec2(.997)),
                                               .38+1.40*(1.-fade)).rgb;
    vec3 reflectedSky=skyColour(reflectedRay,sunrise,t,level,dawn,pastel);
    vec3 lamp=vec3(sanctuary.x,6.6,sanctuary.z+3.58)-p;
    vec3 light=safeUnit(lamp);
    float shine=pow(max(dot(ripple,safeUnit(light+v)),0.),36.);
    float flare=pow(max(dot(reflectedRay,sunrise),0.),45.);
    float glass=pow(max(dot(reflectedRay,safeUnit(vec3(.18,.232,-.94))),0.),95.);
    vec3 colour=vec3(.006,.021,.029)*(.44+.61*level);
    colour+=fresnel*(reflection*reflections*vec3(.69,.83,.96)*.68+reflectedSky*.58);
    colour+=shine*vec3(.32,.15,.062)*level + flare*dawn*fresnel*vec3(.53,.24,.084);
    colour+=glass*(1.-min(.92,dawn))*vec3(.16,.22,.36)*.42;
    colour+=vec3(.010,.023,.036)*(.5+.5*a*b)*fade*level;
    vec2 warmPath=vec2((p.x+13.1)*.175,(p.z+11.0)*.052);
    float amberWater=exp(-dot(warmPath,warmPath))*(.52+.48*pow(max(0.,a*.55+c*.45),2.));
    colour+=titleLight*amberWater*fresnel*vec3(.056,.025,.009);
    float mist = max(smoothstep(62.,131.,depth),.96*pastel);
    if(mist>0.) colour = mix(colour,skyColour(-v,sunrise,t,level,dawn,pastel),mist);
    if(any(isnan(colour))||any(isinf(colour))) discard;
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));
}
"""
)

EARTH_VERTEX = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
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
uniform sampler2D dayMap, nightMap, landMap;
uniform vec3 eye, sun, sunrise;
uniform float level, day, t, dawn, arrival, coda, pastel, vanish;
uniform int atmosphere;
"""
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
    vec3 marine=vec3(.009,.056,.136);
    if(atmosphere==1) {
        float edge=pow(max(1.-facing,0.),9.);
        float illuminated=smoothstep(-.15,.51,mu);
        vec3 c=mix(vec3(.032,.24,.91),vec3(1.37,.57,.15),illuminated*dawn);
        pixel=vec4(clamp(c*edge*(.22+.40*level)*(1.-coda)*(1.-vanish),0.,24.),max(depth,.05));
        return;
    }
    vec3 source=texture(dayMap,uv).rgb;
    vec3 city=texture(nightMap,uv).rgb;
    float land=texture(landMap,uv).r;
    vec3 wx=vec3(cos(uv.x*6.283)*sin(uv.y*3.1416),cos(uv.y*3.1416),
                 sin(uv.x*6.283)*sin(uv.y*3.1416));
    float fronts=fbm3(wx*vec3(12.,12.,13.)+vec3(t*.017,wx.y*.63,2.41));
    float stream=fbm3(wx*vec3(31.,34.,29.)+vec3(t*.025,2.2,3.3));
    float coverage=smoothstep(.46,.74,fronts+stream*.14);
    float litCloud=smoothstep(.39,.73,fronts+stream*.20);
    vec3 ocean=marine*(.45+.80*source.b);
    vec3 ground=mix(vec3(.021,.112,.068),vec3(.182,.115,.060),smoothstep(.11,.67,source.r));
    ground+=source*vec3(.052,.122,.061);
    vec3 colour=mix(ocean,ground,land);
    float illuminated=smoothstep(-.23,.68,mu);
    colour*=(.08+.13*day)+(.18+.81*day)*illuminated;
    colour*=1.-.31*coverage;
    float oceanGlint=pow(max(0.,dot(n,safeUnit(sun+view))),31.)*(1.-land);
    colour+=vec3(.71,.40,.17)*oceanGlint*day*.29*(1.-coverage);
    vec3 cloudTint=mix(vec3(.029,.090,.165),vec3(.47,.59,.76),illuminated*(.83*day+.16));
    colour=mix(colour,cloudTint,coverage*.36);
    colour+=cloudTint*litCloud*.15*illuminated*day;
    float night=1.-smoothstep(-.14,.37,mu+.12*day);
    colour+=vec3(1.11,.59,.23)*pow(max(city.r,city.g),1.42)*(night*.76+.10)*arrival;
    colour+=rim*(vec3(.031,.20,.53)*(.51+.42*level)
                  +vec3(.75,.30,.057)*dawn*illuminated*.65);
    vec3 globeInk = vec3(.72,.23,.13)*(1.-.18*rim);
    colour = mix(colour, globeInk, coda);
    if(vanish>0.) colour=mix(colour,skyColour(-view,sunrise,t,level,dawn,pastel),vanish);
    if(any(isnan(colour))||any(isinf(colour))) discard;
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));
}
"""
)

GUIDE_VERTEX = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
uniform mat4 vp;
uniform vec3 eye, fw, leader;
uniform float guide, px, mirror;
out float gain;
void main(){
    vec3 p=leader*vec3(1.,mirror,1.);
    float z=dot(p-vec3(eye.x,eye.y*mirror,eye.z),fw);
    gl_Position=vp*vec4(p,1.);
    gl_PointSize=clamp(px*.83/max(2.,z),4.,164.);
    gain=guide*smoothstep(1.5,3.5,z);
}
"""

GUIDE_PIXEL = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in float gain;
out vec4 pixel;
void main(){
    vec2 q=(gl_PointCoord-.5)*2.;
    float r=dot(q,q);
    float centre=exp(-r*66.);
    float halo=exp(-r*10.5)*(1.-smoothstep(.78,1.,r));
    pixel=vec4(gain*(vec3(3.4,2.05,.82)*centre+vec3(.59,.23,.068)*halo),0.);
}
"""

HEART_VERTEX = """#version 330
in vec3 pos, nrm;
uniform mat4 vp;
uniform vec3 eye, fw, heartOrigin;
uniform float mirror, size, turn;
out vec3 p, n;
out float depth;
void main(){
    float c=cos(turn), s=sin(turn);
    mat3 turnY=mat3(c,0.,-s, 0.,1.,0., s,0.,c);
    p=heartOrigin+turnY*pos*size;
    n=turnY*nrm;
    vec3 q=vec3(p.x,p.y*mirror,p.z);
    gl_Position=vp*vec4(q,1.);
    depth=max(.05,dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw));
}
"""

HEART_PIXEL = """#version 330
in vec3 p,n;
in float depth;
out vec4 pixel;
uniform vec3 eye;
void main(){
    vec3 N=normalize(n), V=normalize(eye-p);
    float softLight=.32+.68*max(0.,dot(N,normalize(vec3(.42,.72,.55))));
    float rim=pow(1.-max(dot(N,V),0.),2.1);
    float enamel=pow(max(dot(N,normalize(V+vec3(-.45,.68,.40))),0.),18.);
    vec3 light=softLight*vec3(1.45,.20,.30)+rim*vec3(1.02,.45,.17)+enamel*vec3(.56,.51,.41);
    pixel=vec4(light,depth);
}
"""

POINT_FRAGMENT = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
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
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 fromDir, toDir;
in vec4 info;
uniform mat4 vp;
uniform vec3 centre, eye, fw, sun;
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
    float lifted = river ? .011+.075*sin(index*3.141593) : .00125;
    vec3 q = centre + radius*(1.+lifted)*p;
    float z = dot(q-eye,fw);
    gl_Position = vp*vec4(q,1.);
    float star = .74+.26*sin(t*(1.+2.*info.y)+info.y*88.);
    float edge = smoothstep(0.,.10,dot(p,safeUnit(eye-q)));
    float wake = smoothstep(info.y*.52, .15+info.y*.61, arrival);
    float fade = river ? smoothstep(0.,.10,index)*(1.-smoothstep(.88,1.,index)) : 1.;
    fade *= edge*(1.-pastel)*(1.-vanish);
    tone = mix(vec3(.29,.47,.89),vec3(1.,.60,.24),river ? .39+.40*info.y : .64+.36*info.y);
    float shadow=1.-smoothstep(-.12,.72,dot(p,sun));
    float travelPeak=pow(.5+.5*sin((index*3.1-t*.12)*6.283+info.y*.7),5.);
    float intensity=river ? (.27+.88*dawn)*(.34+.75*travelPeak)
                          : (.17+.36*level)*(.15+.85*shadow);
    strength=wake*fade*star*intensity*info.z*(1.-.36*day);
    gl_PointSize = clamp(1.65 + px/max(z,1.)*(river ? .065 : .039)*info.z, 1.65, 5.0);
}
"""

ZION_POINTS = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 local, anchor;
in vec4 info;
uniform mat4 vp;
uniform vec3 eye, fw, leader;
uniform float t, level, pulse, mirror, walkers, arrival, px, pointScale, pastel, choir, travel;
out vec3 tone;
out float strength;
void main() {
    float kind=info.w;
    vec3 p=local+anchor;
    float gait = t*2.6 + anchor.z*.77 + info.y;
    float show=1.;
    float intensity=.27;
    if (kind<.5) {
        p.y += .012*sin(gait+local.y);
        p.x += .021*sin(gait*.7+local.y*1.5)*local.y;
        show = choir*(.40+.60*smoothstep(.20,.83,level));
    } else if (kind<1.5) {
        float u = fract(info.x+travel*(.049+info.y*.010));
        float path = sin(u*2.95);
        p.x = 5. + anchor.x*pow(1.-u,.70) + 1.8*path + local.x;
        p.z = mix(12.,-23.,u) + local.z + anchor.z*.37;
        p.y = .10+local.y + 2.1*smoothstep(.61,.94,u) + .040*sin(gait);
        p.z += .09*sin(gait+local.x*11.)*(1.-smoothstep(.30,.70,local.y));
        show = walkers*smoothstep(.10,.27,u)*(1.-smoothstep(.92,1.,u));
        intensity=.42;
    } else if(kind<2.5) {
        p += vec3(.21*sin(t*.48+info.x*33.),.13*sin(t*.62+info.y*35.),.25*cos(t*.44+info.x*23.));
        show = .11+.31*level;
        intensity=.31;
    } else if(kind<3.5) {
        p=leader+local*(.58+.48*arrival);
        p.y+=.17*sin(t*1.6+info.x*23.);
        p.x+=.15*sin(t*1.2+info.y*28.);
        show=arrival;
        intensity=.72;
    } else {
        // Conductor, centered ahead of the first row. The arms and baton share the same cue.
        float breath = sin(t*2.05)*.34 + pulse*.33;
        float lift = smoothstep(.18,.78,abs(local.x));
        p.y += lift*(.21+breath)*(local.x>0. ? 1.0 : .68);
        p.z += lift*.14*cos(t*2.05);
        p.xz=anchor.xz-(p.xz-anchor.xz);
        show=choir;
        intensity=.37;
    }
    vec3 q=p*vec3(1.,mirror,1.);
    float z=dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw);
    gl_Position=vp*vec4(q,1.);
    float shimmer=.74+.26*sin(t*(.8+info.y*2.)+info.y*172.);
    float hue=info.z;
    tone=mix(vec3(.115,.36,1.),vec3(1.,.47,.105),hue);
    strength=show*shimmer*intensity*(.15+.60*level+.24*pulse)*(1.-pastel)
             *smoothstep(.9,3.5,z);
    if (kind>2.5 && kind<3.5) strength*=1.4;
    float size = (kind>1.5 && kind<2.5) ? .022 : .018;
    float floorSize = kind<1.5 || kind>3.5 ? 1.50*pointScale : 1.50;
    gl_PointSize=clamp(floorSize + px/max(1.,z)*size,floorSize,7.0);
}
"""

ASSEMBLY = """#version 330
vec3 safeUnit(vec3 v){ return v*inversesqrt(max(dot(v,v),1e-12)); }
in vec3 orbit, destination;
in vec3 colour;
in vec2 info;
uniform mat4 vp;
uniform vec3 centre, right, up, toward, fw, eye;
uniform float t, px, fade, scale;
out vec3 tone;
out float strength;
void main() {
    float k=smoothstep(.055+info.x*.60,1.87+info.x*.72,t);
    vec3 ridge=mix(orbit,destination,.48);
    ridge.xy += vec2(-orbit.y,orbit.x)*.26;
    ridge.z += .18;
    vec3 local=mix(mix(orbit,ridge,k),mix(ridge,destination,k),k);
    vec3 p=centre+scale*(local.x*right+local.y*up+local.z*toward);
    gl_Position=vp*vec4(p,1.);
    float z=dot(p-eye,fw);
    tone=mix(mix(vec3(1.,.65,.24),vec3(1.,.43,.48),smoothstep(-.20,.81,destination.x)),colour,k);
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


def cupola(x, y, z, radius, height):
    """Ribbed dome on a windowed drum, with individually constructed ornaments."""
    parts = []
    a = np.linspace(0, np.pi * 0.495, 27)
    profile = np.column_stack((radius * np.cos(a), height * np.sin(a)))
    parts.append(kit.move(kit.lathe([profile], around=96, mat=3), (x, y, z)))
    for theta in np.linspace(0, 2 * np.pi, 37)[:-1]:
        r = profile[:, 0] + 0.018
        path = np.column_stack(
            (x + r * np.cos(theta), y + profile[:, 1], z + r * np.sin(theta))
        )
        parts.append(kit.tube(path, 0.027 if round(theta * 100) % 3 else 0.042, 6, 2))
    q = np.linspace(0, 2 * np.pi, 96)
    for dy, f, thick in (
        (-0.02, 1.02, 0.073),
        (-0.12, 1.03, 0.031),
        (-0.53, 1.01, 0.055),
    ):
        path = np.column_stack(
            (
                x + radius * f * np.cos(q),
                np.full(len(q), y + dy),
                z + radius * f * np.sin(q),
            )
        )
        parts.append(kit.tube(path, thick, 6, 2))
    for theta in np.linspace(0, 2 * np.pi, 25)[:-1]:
        dx, dz = np.cos(theta), np.sin(theta)
        base = (x + dx * radius * 0.965, z + dz * radius * 0.965)
        parts.append(moulding(*[base[0], y - 0.83, base[1]], 0.75, 0.115, 1))
        w = 0.15
        shift = np.array([-dz, 0, dx]) * w
        lo = np.array([x + dx * radius * 0.935, y - 0.69, z + dz * radius * 0.935])
        hi = lo + [0, 0.57, 0]
        parts.append(
            kit.quad(
                lo - shift,
                lo + shift,
                hi + shift,
                hi - shift,
                5,
                facing=lo + [dx, 0, dz],
            )
        )
    spire = [
        [
            (0.27, 0),
            (0.3, 0.10),
            (0.21, 0.22),
            (0.16, 0.52),
            (0.20, 0.57),
            (0.11, 0.68),
            (0.032, 0.98),
        ]
    ]
    parts.append(
        kit.move(kit.lathe(spire, around=24, mat=2), (x, y + height - 0.035, z))
    )
    return parts


def arched_frame(x, y, z, width, height, depth, inside=5):
    """A built archivolt, recessed window, metal tracery and panel reveal."""
    size = width / 2.0
    th = np.linspace(0, np.pi, 37)
    yy = y + height - size
    face = np.column_stack(
        (x + size * np.cos(th), yy + size * np.sin(th), np.full(len(th), z))
    )
    edge = np.vstack(([x + size, y, z], face, [x - size, y, z]))
    pieces = []
    for dz, radius, mat in ((0, 0.09, 1), (0.06, 0.035, 2), (-0.07, 0.112, 0)):
        pieces.append(kit.tube(edge + (0, 0, dz), radius, 7, mat))
    window = edge.copy()
    window[:, 0] = x + (window[:, 0] - x) * 0.83
    window[:, 1] = y + 0.11 + (window[:, 1] - y) * 0.89
    window[:, 2] -= depth
    center = np.array([[x, y + height * 0.47, z - depth]])
    all_pts = np.vstack((center, window))
    uv = np.column_stack(
        ((all_pts[:, 0] - x) / width + 0.5, (all_pts[:, 1] - y) / height)
    )
    vertices = np.column_stack(
        (
            all_pts,
            np.tile([0, 0, 1], (len(all_pts), 1)),
            uv,
            np.full(len(all_pts), inside),
        )
    )
    order = np.arange(1, len(all_pts))
    pieces.append((vertices, np.stack((order * 0, order, np.roll(order, -1)), axis=1)))
    for dx in (-0.20, 0.0, 0.20):
        pos = x + width * dx
        stop = yy + math.sqrt(max(0.0, size**2 - (dx * width) ** 2)) - 0.11
        pieces.append(
            kit.tube(
                [(pos, y + 0.10, z - depth * 0.74), (pos, stop, z - depth * 0.74)],
                0.014,
                5,
                2,
            )
        )
    for sy in (0.27, 0.57):
        pieces.append(
            kit.tube(
                [
                    (x - size * 0.84, y + height * sy, z - depth * 0.74),
                    (x + size * 0.84, y + height * sy, z - depth * 0.74),
                ],
                0.015,
                5,
                2,
            )
        )
    return pieces


def sanctuary(x, z):
    """Zion's pearl and lapis prayer hall, with wing galleries and a gilded dome."""
    b = kit.box
    pieces = [
        b((x, 2.7, z), (15.8, 1.1, 9.3), 0),
        b((x, 6.0, z - 0.48), (13.2, 5.9, 8.3), 0),
        b((x, 8.92, z - 0.37), (13.6, 0.36, 8.8), 1),
        b((x, 9.20, z - 0.35), (14.03, 0.18, 9.0), 2),
        b((x, 5.95, z + 3.62), (6.49, 5.8, 0.78), 1),
        b((x, 8.86, z + 3.8), (7.28, 0.30, 1.18), 1),
        b((x, 9.08, z + 3.81), (7.39, 0.11, 1.25), 2),
        b((x, 9.38, z - 0.55), (9.45, 0.54, 8.65), 3),
        kit.move(
            kit.lathe([[(3.72, 0.0), (3.72, 0.82), (3.56, 0.94)]], around=96, mat=1),
            (x, 9.42, z - 0.55),
        ),
    ]
    pieces.extend(cupola(x, 10.35, z - 0.55, 3.61, 2.62))
    face = z + 4.14
    pieces.extend(arched_frame(x, 3.0, face, 3.15, 5.26, 0.12, 4))
    for dx in (-2.6, 2.6):
        pieces.append(moulding(x + dx, 3.0, face + 0.19, 5.53, 0.295, 1))
        pieces.append(b((x + dx, 8.59, face + 0.17), (0.82, 0.20, 0.91), 2))
    for dx in (-5.25, -4.03, 4.03, 5.25):
        pieces.extend(arched_frame(x + dx, 4.05, z + 3.84, 0.96, 3.75, 0.08, 5))
    for side in (-1, 1):
        cx = x + side * 10.0
        pieces.extend(
            [
                b((cx, 3.64, z - 0.6), (7.24, 3.01, 5.9), 0),
                b((cx, 5.18, z - 0.54), (7.49, 0.28, 6.28), 1),
                b((cx, 5.38, z - 0.56), (7.68, 0.105, 6.39), 2),
                b((cx, 5.55, z - 0.53), (7.44, 0.22, 6.20), 3),
            ]
        )
        for dx in (-2.35, -0.76, 0.76, 2.35):
            pieces.append(moulding(cx + dx, 2.3, z + 2.6, 3.0, 0.186, 1))
            pieces.extend(
                arched_frame(cx + dx - 0.42, 2.62, z + 2.52, 0.81, 2.46, 0.06, 5)
            )
        tx = x + side * 6.8
        pieces.append(b((tx, 5.47, z - 1.8), (1.64, 6.65, 1.64), 1))
        pieces.extend(cupola(tx, 9.37, z - 1.8, 0.90, 1.17))
    for y in (3.45, 7.95):
        pieces.append(b((x, y, z + 3.49), (13.2, 0.07, 0.34), 2))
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


def distant_zion(x, rng):
    """Vary scale and design across the far terraces and window belts."""
    b = kit.box
    pieces = []
    towers = []
    for i in range(48):
        side = (-1, 1)[i % 2]
        z = rng.uniform(-94.0, -44.0)
        tx = x + side * rng.uniform(15.5, 65.0)
        w = rng.uniform(1.5, 4.1)
        h = rng.uniform(2.2, 9.2) * (1.13 - (z + 70.0) * 0.003)
        y = rng.uniform(0.9, 2.9)
        if any(
            (tx - px) ** 2 + (z - pz) ** 2 < (w + pw) * 1.05 for px, pz, pw in towers
        ):
            continue
        towers.append((tx, z, w))
        pieces.extend(
            [
                b((tx, y + 0.2, z), (w * 1.67, y * 1.8, w * 1.58), 0),
                b((tx, y + h * 0.5, z), (w, h, w * 1.1), 1),
                b((tx, y + h, z), (w * 1.08, 0.18, w * 1.21), 2),
            ]
        )
        if i % 4 == 0:
            cap = kit.lathe(
                [
                    [
                        (w * 0.39, 0),
                        (w * 0.41, 0.12 * h),
                        (w * 0.25, 0.24 * h),
                        (0.043, 0.36 * h),
                    ]
                ],
                around=16,
                mat=3,
            )
            pieces.append(kit.move(cap, (tx, y + h, z)))
        elif i % 4 == 1:
            pieces.append(b((tx, y + h + 0.17, z), (w * 0.91, 0.36, w * 0.95), 3))
            pieces.append(moulding(tx, y + h + 0.24, z, 0.27 * h, 0.18, 11))
        for row in range(1, 1 + int(h // 1.15)):
            for off in (-0.29, 0.0, 0.29):
                if rng.random() > 0.14:
                    y0 = y + row * 0.96
                    pieces.append(
                        b(
                            (tx + w * off, y0, z + w * 0.55 + 0.015),
                            (0.17, 0.37, 0.034),
                            4 if i % 3 else 5,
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
    pieces.extend(distant_zion(x, rng))
    return kit.join(pieces)


def end_terrain(rng):
    """Three connected ridges under the last Earth, without intersecting strips."""
    x, z = np.meshgrid(np.linspace(-112.0, 143.0, 161), np.linspace(-127.0, -37.0, 59))
    terrain = np.full(x.shape, -3.3)
    for centre, height, spread, phase in (
        (-60.0, 3.3, 5.7, 0.8),
        (-79.0, 5.0, 7.9, 2.4),
        (-108.0, 6.9, 9.3, 4.1),
    ):
        bending = 3.0 * np.sin(x * 0.102 + phase) + 1.9 * np.cos(
            x * 0.069 + 2.1 * phase
        )
        shape = (
            0.55
            + 0.23 * np.sin(x * 0.158 + phase)
            + 0.17 * np.cos(x * 0.338 + phase)
            + 0.075 * np.cos(x * 0.61)
        )
        terrain += height * np.exp(-(((z - centre - bending) / spread) ** 2)) * shape
    terrain += 0.13 * np.sin(x * 0.75 + z * 0.42) + 0.08 * rng.normal(0, 1, x.shape)
    return kit.sheet(np.stack((x, terrain, z), axis=-1), 0, facing=(0, 150, -70))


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
    chest = random_ellipse(rng, count // 3, (0, 1.01, 0), (0.275, 0.38, 0.158))
    hem = random_ellipse(rng, count // 9, (0, 0.71, 0), (0.227, 0.183, 0.137))
    data = [(head, 0.57), (chest, 0.07), (hem, 0.09)]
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


def upright_form(profile, depth, material, pleats=0.0, face=False):
    """Closed tailored silhouette. The flare comes from cloth, independent of the body."""
    around = 48
    tau = np.linspace(0, 2 * np.pi, around + 1)
    ring = np.array(profile)
    radius = ring[:, 0, None] * (1.0 + pleats * np.cos(11 * tau)[None, :])
    points = np.stack(
        np.broadcast_arrays(
            radius * np.cos(tau)[None, :],
            ring[:, 1, None],
            radius * np.sin(tau)[None, :] * depth,
        ),
        -1,
    )
    if face:
        yy = points[:, :, 1]
        front = np.maximum(0.0, np.sin(tau))[None, :]
        nose = 0.041 * front**14 * np.exp(-(((yy - 1.461) / 0.041) ** 2))
        cheek = 0.019 * front**3 * np.exp(-(((yy - 1.419) / 0.030) ** 2))
        brow = 0.012 * front**5 * np.exp(-(((yy - 1.516) / 0.024) ** 2))
        mouth = 0.009 * front**5 * np.exp(-(((yy - 1.392) / 0.016) ** 2))
        points[:, :, 2] += nose + cheek + brow + mouth
    uv = np.stack(
        np.broadcast_arrays((tau / (2 * np.pi))[None, :], ring[:, 1, None]), -1
    )
    return kit._grid(points, uv, material, wrap=True)


def shoe(x):
    """A rounded, low-polish formal shoe with a separate rolled sole."""
    profile = np.array(
        [
            [-0.116, 0.012, 0.037],
            [-0.089, 0.064, 0.076],
            [-0.033, 0.069, 0.083],
            [0.033, 0.074, 0.067],
            [0.082, 0.080, 0.054],
            [0.149, 0.070, 0.045],
            [0.189, 0.042, 0.029],
            [0.200, 0.008, 0.016],
        ]
    )
    theta = np.linspace(0.0, 2.0 * np.pi, 33)
    z, width, height = profile.T
    bottom = np.clip(np.sin(theta), -0.35, 1.0)
    xyz = np.stack(
        np.broadcast_arrays(
            x + width[:, None] * np.cos(theta)[None, :],
            0.040 + height[:, None] * bottom[None, :],
            z[:, None],
        ),
        -1,
    )
    return kit.sheet(xyz, 10, facing=None)


def costume(role):
    b = kit.box
    conductor = role == "conductor"
    player = role in ("brass", "violin")
    string = role == "violin"
    coat = [
        (0.006, 0.39),
        (0.235, 0.40),
        (0.26, 0.44),
        (0.245, 0.56),
        (0.217, 0.70),
        (0.204, 0.86),
        (0.207, 0.98),
        (0.235, 1.10),
        (0.252, 1.20),
        (0.21, 1.29),
        (0.133, 1.34),
        (0.006, 1.34),
    ]
    if not conductor and not player:
        coat[:5] = [
            (0.005, 0.045),
            (0.26, 0.06),
            (0.281, 0.12),
            (0.252, 0.36),
            (0.218, 0.68),
        ]
    cloth6 = upright_form(coat, 0.61, 6, pleats=0.038)
    height = np.linspace(1.33, 1.64, 19)
    width = np.interp(
        height,
        [1.33, 1.35, 1.38, 1.41, 1.46, 1.51, 1.55, 1.59, 1.618, 1.64],
        [0.004, 0.056, 0.088, 0.109, 0.126, 0.126, 0.125, 0.104, 0.072, 0.005],
    )
    head = upright_form(list(zip(width, height)), 0.86, 7, face=True)
    head = kit.move(head, (0, 0, 0.026))
    collar = upright_form(
        [(0.15, 1.29), (0.138, 1.31), (0.099, 1.385), (0.089, 1.39)], 0.80, 9
    )
    pieces = [cloth6, head, collar]
    for side in (-1.0, 1.0):
        if conductor or player:
            leg = kit.tube(
                [
                    (side * 0.112, 0.082, 0.01),
                    (side * 0.118, 0.36, 0.024),
                    (side * 0.101, 0.65, 0.0),
                ],
                [0.063, 0.069, 0.083],
                12,
                10,
            )
            pieces.extend((leg, shoe(side * 0.111)))
        shoulder = np.array([side * 0.177, 1.205, 0.0])
        if conductor:
            elbow = np.array([side * 0.444, 1.065, 0.112])
            hand = np.array([side * 0.788, 1.232, 0.174])
        elif string:
            elbow = np.array([-0.31, 1.04, 0.17] if side < 0 else [0.34, 0.970, 0.19])
            hand = np.array(
                [-0.465, 1.274, 0.345] if side < 0 else [0.28, 1.104, 0.437]
            )
        elif player:
            elbow = np.array([side * 0.26, 0.938, 0.115])
            hand = np.array([side * 0.067, 1.205, 0.376])
        else:
            elbow = np.array([side * 0.256, 0.924, 0.088])
            hand = np.array([side * 0.155, 0.969, 0.232])
        part = 20 if conductor else (40 if string and side > 0 else 0)
        path = kit.curve([shoulder, elbow, (elbow + hand) * 0.5, hand], 24)
        sleeve = kit.tube(
            path[:-2], np.linspace(0.105, 0.046, len(path) - 2), 14, 6 + part
        )
        cuff = kit.tube(path[-5:-1], 0.047, 14, 11 + part)
        palm = kit.tube(
            [path[-3], hand, hand + np.array([0, 0.023, 0.034])],
            [0.040, 0.043, 0.027],
            14,
            7 + part,
        )
        pieces.extend((sleeve, cuff, palm))
        lapel = np.array(
            [
                [side * 0.026, 1.10, 0.137],
                [side * 0.125, 1.286, 0.107],
                [side * 0.079, 1.298, 0.131],
                [side * 0.036, 1.22, 0.151],
            ]
        )
        pieces.append(kit.quad(*lapel, 9, facing=(0, 1.0, 1.0)))
        if conductor:
            pieces.append(kit.tube([lapel[0], lapel[1]], 0.010, 6, 11))
        for height in (0.66, 0.82, 0.96, 1.10):
            if conductor or player:
                pieces.append(
                    b((side * 0.085, height, 0.136), (0.022, 0.027, 0.018), 11)
                )
    if conductor:
        pieces.append(
            kit.tube(
                [(0.755, 1.222, 0.178), (0.79, 1.246, 0.196), (0.984, 1.668, 0.233)],
                [0.020, 0.016, 0.004],
                9,
                31,
            )
        )
    elif string:
        pieces.extend(violin())
    elif role == "choir":
        for side in (-1, 1):
            x = side * 0.102
            pieces.append(b((x, 0.98, 0.247), (0.199, 0.216, 0.026), 8))
            pieces.append(b((x, 0.981, 0.262), (0.186, 0.200, 0.008), 9))
            for level in (0.914, 0.940, 0.968, 1.0, 1.029):
                pieces.append(b((x, level, 0.271), (0.146, 0.003, 0.004), 11))
    return kit.join(pieces)


def violin():
    """A maple soundbox, ebony fingerboard, bridge and bowed strings."""
    b = kit.box
    u = np.linspace(0, 2 * np.pi, 121)
    longitudinal = np.cos(u)
    width = (
        0.113
        + 0.029 * np.sin(longitudinal * 6.8)
        - 0.045 * np.exp(-((longitudinal / 0.30) ** 2))
    )
    outline = np.stack(
        (0.057 + 0.278 * longitudinal, 1.21 + width * np.sin(u) + 0.022 * longitudinal),
        axis=-1,
    )
    center = np.array([0.051, 1.215])
    surface = []
    for scale, depth in [
        (0.013, 0.214),
        (0.80, 0.213),
        (1.0, 0.233),
        (1.0, 0.286),
        (0.82, 0.303),
        (0.014, 0.328),
    ]:
        edge = center + (outline - center) * scale
        surface.append(np.column_stack((edge, np.full(len(edge), depth))))
    surface = np.array(surface)
    mesh = kit.sheet(surface, 13)
    rim = kit.tube(surface[-3], 0.007, 6, 11)
    lower = kit.tube(surface[1], 0.007, 6, 14)
    head = kit.tube(
        [(-0.185, 1.222, 0.284), (-0.377, 1.239, 0.310), (-0.615, 1.265, 0.335)],
        [0.049, 0.035, 0.031],
        14,
        13,
    )
    finger = kit.tube(
        [(-0.061, 1.219, 0.330), (-0.246, 1.232, 0.356), (-0.566, 1.262, 0.368)],
        [0.033, 0.027, 0.021],
        10,
        14,
    )
    bridge = b((0.167, 1.228, 0.338), (0.054, 0.133, 0.034), 9)
    chin = b((0.289, 1.166, 0.328), (0.108, 0.105, 0.021), 14)
    pieces = [mesh, rim, lower, head, finger, bridge, chin]
    for i in range(4):
        y = 0.017 * (i - 1.5)
        pieces.append(
            kit.tube(
                [
                    (-0.58, 1.265 + y * 0.51, 0.378),
                    (0.181, 1.225 + y, 0.366),
                    (0.304, 1.202 + y * 0.55, 0.327),
                ],
                0.0028,
                5,
                11,
            )
        )
        px = -0.527 + 0.027 * (i % 2)
        pieces.append(
            kit.tube(
                [(px, 1.269, 0.321), (px, 1.269 + (-1) ** i * 0.071, 0.326)],
                0.011,
                8,
                14,
            )
        )
    for side in (-1, 1):
        pin = np.linspace(0, np.pi, 22)
        mark = np.column_stack(
            (
                0.034 + 0.062 * np.cos(pin),
                1.21 + side * (0.073 + 0.025 * np.sin(pin)),
                np.full(len(pin), 0.304),
            )
        )
        pieces.append(kit.tube(mark, 0.0044, 6, 14))
    # The bow and the right wrist share one translation in the vertex shader.
    bow = kit.curve(
        [
            (0.28, 1.086, 0.449),
            (0.192, 1.26, 0.437),
            (0.077, 1.46, 0.410),
            (-0.042, 1.668, 0.375),
        ],
        40,
    )
    hair = kit.curve(
        [
            (0.273, 1.106, 0.432),
            (0.154, 1.285, 0.414),
            (0.067, 1.471, 0.393),
            (-0.041, 1.664, 0.371),
        ],
        38,
    )
    pieces.extend(
        [
            kit.tube(bow, np.linspace(0.012, 0.005, len(bow)), 9, 54),
            kit.tube(hair, 0.003, 6, 51),
        ]
    )
    return pieces


def placements(cfg):
    x = cfg["centre_x"]
    choir = []
    players = []
    strings = []
    for row, number in enumerate(cfg["choir_count"]):
        for i in range(number):
            xx = x + (i - (number - 1) / 2) * 1.13
            arc = 0.009 * (xx - x) ** 2
            choir.append(
                (xx, 2.11 + row * 0.39, cfg["choir_z"] - row * 1.41 + arc, 0.0)
            )
    for side in (-1, 1):
        for i in range(7):
            musician = (
                x + side * (1.4 + (i % 4) * 1.37),
                1.57 + (i // 4) * 0.23,
                -21.5 - (i // 4) * 1.4,
            )
            if side < 0 and i != 5:
                strings.append((*musician, 4.0))
            else:
                players.append((*musician, 1.0))
    return choir, players, [(x, 1.63, -18.65, 2.0)], strings


def zion_points(cfg, rng):
    data = []

    def add(samples, anchor, phase, variation, kind):
        for points, hue in samples:
            repeats = np.broadcast_to(
                [phase, variation, hue, kind], (len(points), 4)
            ).copy()
            repeats[:, 1] = (variation + 0.21 * rng.random(len(points))) % 1.0
            repeats[:, 2] = np.clip(hue + 0.20 * rng.random(len(points)), 0, 1)
            data.append(
                np.column_stack(
                    (points, np.broadcast_to(anchor, points.shape), repeats)
                )
            )

    choir, players, conductors, strings = placements(cfg)
    for role, anchors, count, kind in (
        ("choir", choir, cfg["choir_sparks"], 0),
        ("brass", players, cfg["brass_sparks"], 0),
        ("conductor", conductors, 960, 4),
        ("brass", strings, cfg["brass_sparks"] // 2, 0),
    ):
        for *anchor, _ in anchors:
            add(person(rng, count, role), anchor, rng.random(), rng.random(), kind)
    for i in range(cfg["walkers"]):
        anchor = (rng.uniform(-14.0, 14.0), 0, rng.uniform(-3.6, 3.6))
        add(
            person(rng, cfg["walker_sparks"], "walker"),
            anchor,
            rng.random(),
            rng.random(),
            1,
        )
    points = rng.uniform([-22, 0.18, -53], [33, 15, 6], (3600, 3))
    add([(points, 0.32)], (0, 0, 0), 0, 0.1, 2)
    # Each drifting point carries an independent phase.
    data[-1][:, 6] = rng.random(len(points))
    data[-1][:, 7] = rng.random(len(points))
    points = random_ellipse(rng, 970, (0, 0, 0), (0.71, 0.94, 0.82))
    add([(points, 0.91)], (0, 0, 0), 0, 0.49, 3)
    data[-1][:, 6] = rng.random(len(points))
    return np.vstack(data)


def trumpet(x, y, z, form):
    """Valve assembly, mouthpiece, curled bore and spun metal bell."""
    b = kit.box
    if form == 0:
        reach, radi = 0.64, 0.145
    elif form == 1:
        reach, radi = 0.77, 0.181
    else:
        reach, radi = 0.52, 0.236
    outer = [
        (0.026, 0),
        (0.031, 0.24),
        (0.046, 0.53),
        (0.062, 0.72),
        (0.088, 0.83),
        (0.136, 0.93),
        (0.156, 0.984),
        (0.156, 1.0),
    ]
    inner = [
        (0.146, 1.0),
        (0.139, 0.965),
        (0.102, 0.903),
        (0.058, 0.795),
        (0.033, 0.66),
    ]
    rings = []
    outZ = z + 0.11
    for profile, material, outward in [(outer, 2, True), (inner, 2, False)]:
        segment = kit.lathe(
            [[(r * radi / 0.156, s * reach) for r, s in profile]],
            around=40,
            mat=material,
            outward=outward,
        )
        verts, idx = segment
        # Lathe axis becomes the axis of the instrument.
        verts[:, [1, 2]] = verts[:, [2, 1]]
        verts[:, [4, 5]] = verts[:, [5, 4]]
        verts[:, :3] += [x, y, outZ]
        rings.append((verts, idx))
    angles = np.linspace(0, 2 * np.pi, 48)
    rim = np.column_stack(
        (
            x + radi * np.cos(angles),
            y + radi * np.sin(angles),
            np.full(len(angles), outZ + reach),
        )
    )
    rings.append(kit.tube(rim, 0.012, 9, 11))
    pipe = kit.curve(
        [
            (x, y, z + 0.12),
            (x - 0.134, y - 0.11, z + 0.165),
            (x - 0.13, y - 0.172, z + 0.28),
            (x + 0.029, y - 0.18, z + 0.43),
            (x + 0.064, y - 0.076, z + 0.49),
            (x + 0.031, y + 0.027, z + 0.31),
            (x, y, z + 0.185),
        ],
        44,
    )
    rings.append(kit.tube(pipe, 0.018 + 0.005 * form, 9, 2))
    lead = kit.curve(
        [
            (x, y, z + 0.18),
            (x + 0.050, y + 0.1, z + 0.159),
            (x + 0.02, y + 0.16, z + 0.064),
            (x, y + 0.20, z + 0.019),
        ],
        23,
    )
    rings.append(kit.tube(lead, np.linspace(0.025, 0.011, len(lead)), 9, 2))
    rings.append(b((x, y + 0.20, z + 0.026), (0.044, 0.040, 0.038), 11))
    for j in range(3):
        u = x - 0.07 + j * 0.069
        rings.append(
            kit.move(
                kit.lathe(
                    [
                        [
                            (0.029, 0),
                            (0.028, 0.08),
                            (0.020, 0.126),
                            (0.019, 0.157),
                            (0.031, 0.165),
                        ]
                    ],
                    around=16,
                    mat=11,
                ),
                (u, y - 0.019, z + 0.239),
            )
        )
    return rings


def orchestra(cfg):
    items = []
    _, performers, _, _ = placements(cfg)
    for i, (x, y, z, _) in enumerate(performers):
        items.extend(
            trumpet(x, y + 1.183, z + 0.138, 0 if i % 7 < 3 else (1 if i % 2 else 2))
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
    r = rng.uniform(0.965, 1.38, len(end))
    start = np.column_stack(
        (r * np.cos(heading), r * np.sin(heading), rng.uniform(-0.48, 0.31, len(end)))
    )
    info = np.column_stack((art["order"][keep], art["weight"][keep]))
    return np.column_stack((start, end, art["rgb"][keep] ** 2.2, info))


def ink_measure(piece):
    """Return the visible glyph bounds and horizontal ink center in design pixels."""
    coverage = np.asarray(piece["cover"], dtype=np.float64)
    ys, xs = np.where(coverage > 0.10)
    if not len(xs):
        return None
    sx = piece["w"] / coverage.shape[1]
    sy = piece["h"] / coverage.shape[0]
    weights = coverage[ys, xs]
    midpoint = float(np.average(xs + 0.5, weights=weights) * sx)
    area = float(weights.sum() * sx * sy)
    return (
        xs.min() * sx,
        ys.min() * sy,
        (xs.max() + 1) * sx,
        (ys.max() + 1) * sy,
        midpoint,
        area,
    )


def shift_block(block, y_shift):
    for item in block.items:
        item[2] += y_shift
    refresh_block_bounds(block)


def refresh_block_bounds(block):
    left = min(item[1] for item in block.items)
    top = min(item[2] for item in block.items)
    right = max(item[1] + item[0]["w"] for item in block.items)
    bottom = max(item[2] + item[0]["h"] for item in block.items)
    block.box = (left, top, right, bottom)
    block.pivot = ((left + right) / 2, (top + bottom) / 2)


def center_title_lines(block, center):
    """Center the rendered ink per line, accounting for italic and glyph bearings."""
    top, bottom = math.inf, -math.inf
    for line in range(block.lines):
        items = [item for item in block.items if item[4] == line]
        measured = [(item, ink_measure(item[0])) for item in items]
        measured = [(item, box) for item, box in measured if box is not None]
        if not measured:
            continue
        inner_left = min(item[1] + box[0] for item, box in measured)
        inner_right = max(item[1] + box[2] for item, box in measured)
        mass = sum(box[5] for _, box in measured)
        centroid = sum((item[1] + box[4]) * box[5] for item, box in measured) / mass
        optical_x = 0.86 * (inner_left + inner_right) / 2 + 0.14 * centroid
        offset = center - optical_x
        for item in items:
            item[1] += offset
            item[6] += offset
        top = min(top, *(item[2] + box[1] for item, box in measured))
        bottom = max(bottom, *(item[2] + box[3] for item, box in measured))
    refresh_block_bounds(block)
    return top, bottom


class ExpressionCue:
    """Solid letterforms on a fixed plane in the air above the procession."""

    rise = 0.32
    exit_gap = 0.24
    exit_span = 0.22

    def __init__(self, letters, spec, lens):
        self.letters = letters
        self.enter = spec["enter"]
        self.clear = spec["clear"]
        passage = spec.get("passage")
        self.word_motion = 0.0 if passage else 1.0
        self.end = self.clear + self.exit_span + (0.0 if passage else self.exit_gap)
        spacing = spec.get("spacing", 0.0)
        self.gesture = float(spec["gesture"] == "joined")
        self.tint = tuple(
            (int(spec["colour"][i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)
        )
        x, y = spec["at"]
        rise_centre = 0 if passage else 117
        self.right, self.up = lens.r, lens.u
        self.scale = lens.tan * 30.0 / 540.0
        self.origin = (
            lens.pos
            + 30.0 * lens.f
            + self.scale
            * ((x - 540 * lens.aspect) * lens.r + (540 - y - rise_centre) * lens.u)
        )
        if passage:
            style = [
                dict(text=line, size=48, font="sans-medium", leading=1.22)
                for line in passage
            ]
            offsets = [0.0] * len(passage)
        else:
            style = [
                dict(
                    text=spec["name"].upper(),
                    size=27,
                    font="sans-medium",
                    track=0.25,
                    colour="accent",
                    leading=1.62,
                ),
                dict(text=spec["phrase"][0], size=66, font="serif-bold", leading=0.98),
                dict(text=spec["phrase"][1], size=66, font="serif-bold", leading=1.10),
                *[
                    dict(text=line, size=40, font="sans-medium", leading=1.08)
                    for line in spec["explanation"]
                ],
            ]
            offsets = [0.0, 0.0, 0.12] + [
                0.19 + 0.08 * i for i in range(len(spec["explanation"]))
            ]
        colours = {
            "cream": (1.16, 1.02, 0.81),
            "accent": tuple(
                0.32 * c + 0.94 * tint for c, tint in zip((1.0, 0.92, 0.78), self.tint)
            ),
        }
        block = lettering.Block(
            letters, dict(at=[0, -rise_centre], lines=style, enter={}, exit={}), colours
        )
        top, bottom = center_title_lines(block, 0)
        if passage:
            shift_block(block, -0.5 * (top + bottom))
        self.words = []
        for line, offset in enumerate(offsets):
            row = [item for item in block.items if item[4] == line]
            for i, (piece, px, py, colour, *_rest) in enumerate(row):
                starts = self.enter + offset + i * spacing
                stops = (
                    self.clear
                    if passage or line in (1, 2)
                    else self.clear + self.exit_gap
                )
                self.words.append((piece, px, py, colour, starts, stops))
        self.settled = max(word[4] + self.rise for word in self.words)
        if round(self.clear * 60) - math.ceil(self.settled * 60 - 1e-8) < 240:
            raise ValueError(
                f"Lettering at {self.enter:.2f}s has fewer than 240 settled frames"
            )

    def atmosphere(self, t):
        return dict(
            wordOrigin=tuple(self.origin),
            wordRight=tuple(self.right),
            wordUp=tuple(self.up),
            wordTint=self.tint,
            wordGesture=self.gesture,
            wordAir=lettering.ease((t - self.enter + 0.22) / 0.68)
            * lettering.ease((self.end + 0.12 - t) / 0.45),
        )

    def draw(self, lens, t):
        off = self.origin - lens.pos
        px = 540 / (lens.tan * (off @ lens.f))
        x = 540 * lens.aspect + (off @ lens.r) * px
        y = 540 - (off @ lens.u) * px
        zoom = px * self.scale
        for piece, sx, sy, colour, starts, stops in self.words:
            settle = lettering.ease((t - starts) / self.rise)
            leave = lettering.ease((t - stops) / self.exit_span)
            self.letters.put(
                piece,
                x + sx,
                y + sy + self.word_motion * (13 * (1 - settle) - 8 * leave),
                colour=colour,
                alpha=settle * (1 - leave),
                shadow=0.66,
                zoom=zoom,
                pivot=(x, y),
            )


def enamel_heart():
    """A rounded closed shell with a softened notch and tip."""
    angle = np.linspace(0.0, 2 * np.pi, 128, endpoint=False)
    edge = np.column_stack(
        (
            np.sin(angle) ** 3,
            (
                13 * np.cos(angle)
                - 5 * np.cos(2 * angle)
                - 2 * np.cos(3 * angle)
                - np.cos(4 * angle)
                + 2.4
            )
            / 16,
        )
    )
    for _ in range(4):
        edge = 0.5 * edge + 0.25 * (
            np.roll(edge, 1, axis=0) + np.roll(edge, -1, axis=0)
        )
    edge = np.vstack((edge, edge[0]))
    rings = np.linspace(0.002, np.pi - 0.002, 29)
    shape = np.empty((len(rings), len(edge), 3))
    shape[:, :, :2] = np.sin(rings)[:, None, None] * edge[None, :, :]
    shape[:, :, 2] = 0.34 * np.cos(rings)[:, None]
    vertices, indices = kit.sheet(shape, facing=(0, 0, 0))
    vertices[:, 3:6] *= -1
    return vertices, indices


class Scene:
    mirrored = True
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.cut_frames = [shot["frame"] for shot in cfg["shots"]]
        self.cameras = [kit.Track(shot["camera"]) for shot in cfg["shots"]]
        self.views = [shot["view"] for shot in cfg["shots"]]
        self.look = kit.Track(cfg["look"])
        self.earth = cfg["earth"]
        self.zion = cfg["zion"]
        self.coda = cfg["coda"]
        self.centre = np.array(self.earth["centre"])
        self.rng = np.random.default_rng(cfg["seed"])
        self.sky = stage.screen(SKY)
        self.aerial = stage.screen(AIR)
        self.air_composite = stage.screen("""#version 330
            in vec2 uv; out vec4 pixel; uniform sampler2D smoke;
            void main(){ pixel=texture(smoke,uv); }
        """)
        context = stage.ctx
        store = ROOT / "assets" / "earth"
        textures = []
        for filename in ("day_8192.jpg", "night_4096.jpg", "land_4096.png"):
            with Image.open(store / filename) as source:
                tex_image = source.convert("L" if filename.endswith(".png") else "RGB")
                tex_image.thumbnail((4096, 2048), Image.Resampling.LANCZOS)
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
        building = architecture(self.zion, self.rng)
        brass = orchestra(self.zion)
        costumes = [costume(role) for role in ("choir", "brass", "conductor", "violin")]
        self.terraces = stage.mesh(self.stone_p, building)
        self.brass = stage.mesh(self.stone_p, brass)
        self.figure_p = context.program(
            vertex_shader=FIGURE_VERTEX, fragment_shader=STONE
        )
        self.figures = [
            (
                stage.mesh(self.figure_p, mesh, (np.array(places), "4f", "figure")),
                len(places),
            )
            for mesh, places in zip(costumes, placements(self.zion))
        ]
        self.make_shadows(context, stage, building, brass, costumes)
        procession = np.column_stack(
            (
                self.rng.uniform(-11.0, 11.0, 56),
                self.rng.uniform(0.0, 1.0, 56),
                self.rng.uniform(-0.55, 0.55, 56),
                np.full(56, 3.0),
            )
        )
        self.procession_mesh = stage.mesh(
            self.figure_p, costume("procession"), (procession, "4f", "figure")
        )
        self.procession_count = len(procession)
        self.horizon = stage.mesh(self.stone_p, end_terrain(self.rng))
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
        self.guide_p = context.program(
            vertex_shader=GUIDE_VERTEX, fragment_shader=GUIDE_PIXEL
        )
        self.guide_point = context.vertex_array(self.guide_p, [])
        self.heart_pass = cfg.get("heart_pass")
        if self.heart_pass:
            self.heart_p = context.program(
                vertex_shader=HEART_VERTEX, fragment_shader=HEART_PIXEL
            )
            self.heart_mesh = stage.mesh(self.heart_p, enamel_heart())
        self.zion_p, self.zion_sparks = self.points(
            context,
            ZION_POINTS,
            zion_points(self.zion, self.rng),
            "3f 3f 4f",
            ("local", "anchor", "info"),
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
            context, ZION_POINTS, stars, "3f 3f 4f", ("local", "anchor", "info")
        )
        self.setup_words(stage)
        self.expressions = [
            ExpressionCue(
                self.letters, cue, self.lens(cue["enter"], self.letters.aspect, (0, 0))
            )
            for cue in cfg.get("expressions", []) + cfg.get("passages", [])
        ]

    def make_shadows(self, context, stage, building, brass, costumes):
        self.shadow_depth = context.depth_texture((1024, 1024))
        self.shadow_depth.compare_func = "<="
        self.shadow_depth.repeat_x = False
        self.shadow_depth.repeat_y = False
        self.shadow_depth.filter = (gl.LINEAR, gl.LINEAR)
        self.shadow_fbo = context.framebuffer(depth_attachment=self.shadow_depth)
        depth_only = "#version 330\nvoid main(){}"
        self.shadow_p = context.program(
            vertex_shader=SURFACE_VERTEX, fragment_shader=depth_only
        )
        self.shadow_figures_p = context.program(
            vertex_shader=FIGURE_VERTEX, fragment_shader=depth_only
        )
        self.shadow_building = stage.mesh(self.shadow_p, building)
        self.shadow_brass = stage.mesh(self.shadow_p, brass)
        self.shadow_figures = [
            (
                stage.mesh(
                    self.shadow_figures_p, mesh, (np.array(places), "4f", "figure")
                ),
                len(places),
            )
            for mesh, places in zip(costumes, placements(self.zion))
        ]

    def shadows(self, stage, view, base, choir):
        """Project depth from the broad key through the arches, clothing and instruments."""
        direction = kit.unit(
            base["sunrise"]
            if view == "zion" and base["dawn"] > 0.60
            else (-0.32, 0.82, 0.52)
        )
        is_stage = view == "performance"
        size = 16.5 if is_stage else 43.0
        at = np.array([5.0, 3.0, -23.0 if is_stage else -31.0])
        eye = at + 54.0 * direction
        forward = -direction
        right = kit.unit(np.cross(forward, [0.0, 1.0, 0.0]))
        up = np.cross(right, forward)
        camera = np.array(
            [
                [*right, -right @ eye],
                [*up, -up @ eye],
                [*-forward, forward @ eye],
                [0.0, 0.0, 0.0, 1.0],
            ]
        )
        projection = np.diag([1.0 / size, 1.0 / size, -2.0 / 121.0, 1.0])
        projection[2, 3] = -1.0
        matrix = (projection @ camera).T.astype("f4").tobytes()
        self.shadow_fbo.use()
        self.shadow_fbo.clear(depth=1.0)
        values = dict(base, vp=matrix, eye=tuple(eye), fw=tuple(forward), mirror=1.0)
        kit.put(self.shadow_p, **values)
        self.shadow_building.render()
        if choir > 0.01:
            self.shadow_brass.render()
            kit.put(self.shadow_figures_p, **values, travel=0.0)
            for figures, count in self.shadow_figures:
                figures.render(instances=count)
        stage.ms.use()
        self.shadow_depth.use(5)
        return dict(
            shadowMap=5,
            shadowVP=matrix,
            shadowRay=tuple(direction),
            shadowStrength=0.79 if is_stage else 0.69,
        )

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
            "rose": (0.55, 0.038, 0.114),
            "navy": (0.020, 0.080, 0.255),
        }
        full = brand.logo_rgba(height=max(152, int(490 * L.k)), ss=3)
        disk = brand.logo_rgba(
            height=max(152, int(490 * L.k)), parts=("ring", "globe", "grid"), ss=3
        )
        self.full_logo = L.picture(full, 1.0)
        self.disk_logo = L.picture(disk, 1.0)
        self.blocks = {}
        for spec in self.cfg["words"]:
            block = lettering.Block(L, spec, colours, {"emblem": full})
            if "glint" in spec:
                block.spec["_glint"] = colours[spec["glint"]]
            self.blocks[spec["id"]] = block

        center_x, center_y = self.cfg["title_centre"]
        for name in ("concert", "title"):
            block = self.blocks[name]
            top, bottom = center_title_lines(block, center_x)
            shift_block(block, center_y - 0.5 * (top + bottom))
        if "campaign_close" in self.blocks:
            center_title_lines(self.blocks["campaign_close"], center_x)

        card = self.blocks["card"]
        top, bottom = center_title_lines(card, center_x)
        emblem_x, emblem_y, emblem_h = self.coda["card_emblem"]
        emblem_top = (
            emblem_y - 0.5 * emblem_h + emblem_h * ink_measure(self.full_logo)[1]
        )
        offset = center_y - 0.5 * (min(top, emblem_top) + bottom)
        self.card_emblem = (emblem_x, emblem_y + offset, emblem_h)
        shift_block(card, offset)

    def shot_index(self, t):
        # Samples on either side of a shutter interval use the same shot.
        frame = math.floor(t * 60.0 + 0.5)
        return max(0, bisect_right(self.cut_frames, frame) - 1)

    def lens(self, t, aspect, jitter):
        tr = self.cameras[self.shot_index(t)]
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
        pulse = sum(
            0.48 * math.exp(-(((t - cue - 0.14) / 0.84) ** 2))
            for cue in self.zion["climax_cues"]
        )
        pulse += 0.36 * math.exp(-(((t - chord - 0.14) / 0.72) ** 2))
        crest = max(
            (t - x for x in self.zion["climax_cues"][:3] if 0.0 < t - x < 11.5),
            default=0.0,
        )
        column = sum(
            float(
                kit.smooth(start, start + 0.85, t)
                * (1.0 - kit.smooth(stop - 1.3, stop, t))
            )
            * gain
            for start, stop, gain in self.zion["beacons"]
        )
        title_light = kit.smooth(0.5, 3.5, t) * (1.0 - kit.smooth(17.6, 20.8, t))
        sunrise = kit.unit([0.475, 0.125 + 0.097 * dawn, -0.875])
        return dict(
            t=t,
            level=level,
            day=day,
            dawn=dawn,
            walkers=walkers,
            arrival=arrival,
            pastel=pastel,
            pulse=pulse,
            crescendo=crest,
            column=column,
            titleLight=title_light,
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

    def heart(self, t):
        cue = self.heart_pass
        if not cue or not cue["start"] < t < cue["end"]:
            return None
        u = float(kit.smooth(cue["start"], cue["end"], t))
        origin = np.array(cue["from"]) * (1 - u) + np.array(cue["to"]) * u
        origin[1] += 2.65 * math.sin(math.pi * u)
        gain = lettering.ease((t - cue["start"]) / 0.68) * lettering.ease(
            (cue["end"] - t) / 0.64
        )
        return origin, gain, u

    def draw(self, stage, lens, t, mirror):
        context = stage.ctx
        values = self.lighting(t)
        base = kit.lens_values(lens, mirror)
        base.update(values)
        pastel = values["pastel"]
        view = self.views[self.shot_index(t)]
        coda = self.coda
        orbit = view in ("orbit", "finale")
        show_land = not orbit
        reflection = (1.0 - kit.smooth(10.0, 14.5, lens.pos[1])) * (
            1.0 - kit.smooth(0.88, 0.998, pastel)
        )
        if mirror < 0 and (orbit or reflection <= 0.0):
            return
        leader, guide = self.leader(t)
        key = (self.zion["centre_x"], 6.1, self.zion["church_z"] + 4.0)
        base.update(
            sanctuary=key,
            beacon=leader,
            leader=leader,
            performance=1.0 if view == "performance" else 0.15,
        )
        choir = kit.smooth(
            self.zion["first_choir"] - 1.0, self.zion["first_choir"] + 3.0, t
        )
        travel = max(0.0, t - self.zion["walk_start"]) + 0.3 * max(
            0.0, t - self.zion["procession"]
        )

        # The mirror is evaluated by the kit before the main view. It must not sample
        # an earlier frame's light map, because cloud parts can start at any time.
        if mirror > 0 and show_land:
            base.update(self.shadows(stage, view, base, choir))
        else:
            self.shadow_depth.use(5)
            base.update(shadowMap=5, shadowStrength=0.0)
        if mirror > 0:
            context.disable(gl.DEPTH_TEST)
            stage.run(
                self.sky,
                stage.ms,
                **base,
                skyDist=lens.focus,
                space=1.0 if orbit else 0.0,
                moon=0.55 if view == "lake" else 0.0,
            )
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
            coda=kit.smooth(coda["chord"], coda["ink_full"], t),
            vanish=kit.smooth(coda["ink_full"] - 0.70, coda["ink_full"], t),
            arrival=kit.smooth(
                self.earth["arrival"] - 16, self.earth["arrival"] + 16, t
            )
            * (0.35 + 0.65 * values["level"]),
        )
        if orbit and t < coda["ink_full"] and mirror > 0:
            for i, tex in enumerate(self.maps, 2):
                tex.use(i)
            kit.put(self.sphere_p, **planet, atmosphere=0)
            self.sphere.render()
        if view == "finale" and mirror > 0:
            kit.put(self.stone_p, **base)
            self.horizon.render()
        if show_land:
            kit.put(self.stone_p, **base)
            self.terraces.render()
            if choir > 0.01 and not orbit:
                self.brass.render()
                kit.put(self.figure_p, **base, travel=travel)
                for figures, count in self.figures:
                    figures.render(instances=count)
            if view == "path" and values["walkers"] > 0.15:
                kit.put(self.figure_p, **base, travel=travel)
                self.procession_mesh.render(instances=self.procession_count)
        if mirror > 0 and show_land:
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

        heart = self.heart(t)
        if heart is not None:
            origin, gain, u = heart
            eye = lens.pos - origin
            turn = math.atan2(eye[0], eye[2]) + 0.46 * math.sin(2 * math.pi * u)
            kit.put(
                self.heart_p,
                **base,
                heartOrigin=tuple(origin),
                size=0.43 * gain,
                turn=turn,
            )
            self.heart_mesh.render()

        context.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        context.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = context.fbo
        target.depth_mask = False
        height = stage.H if mirror > 0 else stage.H / 2
        px = height / (2 * lens.tan)
        point_scale = (height / 270.0) ** 0.5
        if orbit and mirror > 0 and t < coda["ink_full"]:
            shell = dict(planet, radius=self.earth["radius"] * 1.021)
            kit.put(self.sphere_p, **shell, atmosphere=1)
            self.sphere.render()
            kit.put(self.world_p, **planet, px=px)
            self.world_sparks.render(gl.POINTS)
            if pastel < 0.97:
                kit.put(self.star_p, **base, px=px, pointScale=point_scale)
                self.stars.render(gl.POINTS)
        if not orbit and pastel < 0.97:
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
            if guide > 0.001:
                kit.put(self.guide_p, **base, guide=guide, px=px)
                self.guide_point.render(gl.POINTS, vertices=1)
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

    def air(self, stage, lens, t):
        view = self.views[self.shot_index(t)]
        if view in ("orbit", "finale"):
            return
        atmosphere = self.lighting(t)
        atmosphere["wordAir"] = 0.0
        for cue in self.expressions:
            if cue.enter - 0.22 <= t <= cue.end + 0.12:
                atmosphere.update(cue.atmosphere(t))
        heart = self.heart(t)
        atmosphere["heartLight"] = 0.0
        if heart is not None:
            origin, gain, _ = heart
            atmosphere.update(heartOrigin=tuple(origin), heartLight=gain)
        leader, guide = self.leader(t)
        shaft = 1.10 if view == "zion" else (0.68 if view == "performance" else 0.58)
        mist = {"lake": 1.15, "path": 1.42, "performance": 0.73, "zion": 1.24}[view]
        stage.hdr.use(0)
        stage.run(
            self.aerial,
            stage.scratch_fbo,
            **kit.lens_values(lens),
            **atmosphere,
            sceneColor=0,
            sanctuary=(self.zion["centre_x"], 6.1, self.zion["church_z"] + 4.0),
            beacon=leader,
            guide=guide,
            shaft=shaft,
            mist=mist,
            skyDist=lens.focus,
            heavens=kit.smooth(197.2, 214.2, t) * (1.0 if view == "zion" else 0.16),
        )
        context = stage.ctx
        context.enable(gl.BLEND)
        context.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
        stage.scratch.use(0)
        stage.run(self.air_composite, stage.hdr_fbo, smoke=0)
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
        L.exposure = self.cameras[self.shot_index(t)]("exposure", t)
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
            end_x, end_y, end_h = self.card_emblem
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
        for cue in self.expressions:
            if cue.enter <= t <= cue.end:
                cue.draw(self.lens(t, L.aspect, (0, 0)), t)

    def grade(self, t):
        x = kit.smooth(self.coda["chord"], self.coda["day_full"], t)
        return {
            "exposure": self.cameras[self.shot_index(t)]("exposure", t),
            "vignette": 0.20 - 0.16 * x,
            "peak": (1.0, 0.95 + 0.035 * x, 0.89 + 0.075 * x),
            "glowAmount": self.cfg["grade"]["glow"] - 0.031 * x,
        }


if __name__ == "__main__":
    kit.render("s11", Scene)
