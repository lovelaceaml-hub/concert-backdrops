"""All You Stars of Zion (Song 1): a blue-hour sky of folded paper stars over a sea of cloud.

The stars hang dark in the moonlight. On the first brass one of them is lit from inside;
its light is carried to a neighbour, answered, and passed from star to star until the whole
sky glows. At the last climax the sun rises through a heart of stars, and the stars become
the emblem.

Each star is a real folded shape: ten facets a side, punched with rows of small holes the
flame shines through, a gold foil edge, a gold cap and a silk tassel. The cloud is a real
volume the picture is marched through, lit by the moon, by the stars above it and at the
end by the sun.
"""
import math
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
import kit
import lettering

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))

RIN, DEPTH = 0.42, 0.30          # the star's inner radius and half thickness (outer radius 1)
PAPER, GOLD, SILK = 0, 1, 2

# the nine expressions' colours (concert bible, section 2), after cream
NINE = ["#FF4B5A", "#FFAF4C", "#FFCD01", "#28BB4A", "#3DB4FF", "#637AFF", "#A768FF", "#FF56AA", "#304D9B"]
NAMES = ["Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect", "Encouragement",
         "Consideration", "Compliment"]

def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2

# ------------------------------------------------------------------ the folded star

def star():
    ang = np.arange(10) * math.pi / 5
    rad = np.where(np.arange(10) % 2 == 0, 1.0, RIN)
    ring = np.stack([np.sin(ang) * rad, np.cos(ang) * rad, np.zeros(10)], axis=1)
    rows = []
    for side in (1.0, -1.0):
        apex = np.array([0.0, 0.0, side * DEPTH])
        for j in range(10):
            a, b = ring[j], ring[(j + 1) % 10]
            for p, bc in zip((apex, a, b) if side > 0 else (apex, b, a), ((1, 0), (0, 1), (0, 0))):
                rows.append((*p, 0, 0, side, *bc, PAPER))
    V = np.array(rows, "f4")
    paper = (V, np.arange(len(V), dtype="i4").reshape(-1, 3))
    # a gold cap on the top point with a hanging loop, and a silk tassel under the lowest fold
    cap = kit.move(kit.lathe([np.array([(0.070, 0.0), (0.060, 0.07), (0.034, 0.15), (0.012, 0.20), (0.0, 0.21)])], 14, GOLD), (0, 0.845, 0))
    a = np.linspace(0, 2 * np.pi, 17)
    loop = kit.tube(np.stack([0.05 * np.cos(a), 1.085 + 0.05 * np.sin(a), 0 * a], axis=1), 0.011, 6, GOLD)
    cord = kit.tube(np.array([(0, -RIN + 0.03, 0), (0, -RIN - 0.07, 0), (0, -RIN - 0.12, 0)]), 0.008, 6, GOLD)
    b = np.linspace(-np.pi / 2, np.pi / 2, 9)
    bead = kit.move(kit.lathe([np.stack([0.036 * np.cos(b), 0.036 * np.sin(b)], axis=1)], 12, GOLD), (0, -RIN - 0.15, 0))
    strands = lambda ang, y, r: r * (1 + 0.16 * np.sin(ang * 16))
    tuft = kit.move(kit.lathe([np.array([(0.0, -0.40), (0.030, -0.39), (0.046, -0.26), (0.040, -0.08), (0.022, -0.01), (0.012, 0.0)])], 24, SILK, strands), (0, -RIN - 0.185, 0))
    return kit.join([paper, cap, loop, cord, bead, tuft])

# ------------------------------------------------------------------ shaders

WORLD = kit.NOISE + """
uniform sampler3D noiseTex; uniform sampler2D heightTex, lampTex, bankTex;
uniform float t, thick, sunGain, moonGain, lampGain, night, dawn, haze;
uniform vec3 SUN, sunCol, MOON, moonCol, skyTop, skyLow, shadeCol, skyEye; uniform vec4 lampRect;

vec4 soft3(vec3 q){q=q*96.+.5; vec3 i=floor(q),f=fract(q); f=f*f*(3.-2.*f); return textureLod(noiseTex,(i+f-.5)/96.,0.);}
// height of the cloud tops: rolling billows and a few towers
float deck(vec2 xz){vec4 h=textureLod(heightTex,xz/460.,0.); float base=-9.+7.*h.r*h.r+13.*pow(h.g,4.);
 vec2 uv=(xz+vec2(124.,465.))/vec2(248.,540.);
 vec2 bank=textureLod(bankTex,uv,0.).rg;
 float inside=smoothstep(0.,.025,min(min(uv.x,uv.y),min(1.-uv.x,1.-uv.y)));
 return mix(base,bank.r,inside*bank.g);}
// how much cloud is at a point (0 none). mode 0: quick, for shadows; 2: with the small billows
float cloud(vec3 p,int mode){
 float below=deck(p.xz)-p.y;
 if(below<-5.5) return 0.;
 float n=soft3(p*vec3(1.,1.7,1.)/41.+vec3(t*.004,0.,t*.002)).r;
 float d=below/4.5+(n-.5)*2.3;
 if(d<=0.) return 0.;
 if(mode==2){
  float e=soft3(p/9.7+vec3(0.,t*.008,0.)).g;
  float e2=textureLod(noiseTex,p/3.1+vec3(t*.01,0.,0.),0.).g;
  float e3=textureLod(noiseTex,p/1.07,0.).g;
  d-=((1.-e)*.9+(1.-e2)*.40+(1.-e3)*.16)*(1.-smoothstep(0.,1.6,d));
 }
 return clamp(d,0.,1.)*smoothstep(-32.,-22.,p.y);
}
float hg(float c,float g){float g2=g*g; return (1.-g2)/pow(1.+g2-2.*g*c,1.5)*.0796;}
float reach(vec3 p,vec3 L){
 float s=cloud(p+L*3.,0)*3.5+cloud(p+L*11.,0)*10.+cloud(p+L*34.,0)*30.;
 if(s<4.) s+=cloud(p+L*80.,0)*40.;
 return exp(-s*thick*.9);
}
vec3 lampAt(vec2 xz){return textureLod(lampTex,(xz-lampRect.xy)*lampRect.zw,0.).rgb;}
// Three distant banks cross the line of sight at different ranges. A camera
// crane reveals their separate crests, and turns expose different faces.
vec3 distantShelves(vec3 base,vec3 r){
 vec2 bearing=normalize(r.xz+vec2(.00001));
 float slope=r.y/max(length(r.xz),.015);
 vec3 c=base;
 for(int i=0;i<3;i++){
  float index=float(i), travel=1050.-310.*index;
  vec2 sampleAt=skyEye.xz+bearing*travel;
  vec3 n=textureLod(heightTex,sampleAt/(520.-index*60.)+index*.23,0.).rgb;
  float crag=textureLod(heightTex,sampleAt/95.+.63,0.).g;
  float height=19.+8.*index + (12.+6.*index)*n.x+24.*n.y*n.y+6.*crag;
  float crest=(height-skyEye.y)/travel;
  float delta=slope-crest;
  float edgeWidth=.011+.008*(2.-index);
  float nearFace=1.-smoothstep(-edgeWidth,edgeWidth*.55,delta);
  float scattering=exp(-abs(delta)*43.);
  float oblique=.32+.68*pow(max(dot(r,normalize(vec3(-.35,.10,-1.))),0.),5.);
  vec3 baseHue=mix(vec3(.022,.035,.092),vec3(.124,.071,.13),dawn);
  vec3 lightHue=mix(vec3(.16,.15,.28),vec3(.91,.38,.19),dawn);
  float fill=.32+.68*min(moonGain*1.8+sunGain,1.);
  vec3 bank=baseHue*(.70+.24*n.y) + lightHue*scattering*oblique*fill*(.82-index*.18);
  c=mix(c,bank,nearFace*(.83-index*.12));
  c+=mix(vec3(.09,.12,.23),vec3(.45,.19,.072),dawn)*exp(-abs(delta)*160.)*oblique*oblique*fill*.43;
 }
 return c;
}
// the sky: never plain black. A band of deep-coloured cloud, stars in three sizes, and at the end the dawn
vec3 sky(vec3 r){
 float h=max(r.y,0.); float toSun=max(dot(r,SUN),0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.42));
 if(night>.003){
  vec3 gn=normalize(vec3(.35,.62,-.70)); float g=dot(r,gn);
  vec3 along=normalize(cross(gn,vec3(0,1,0))); float lon=atan(dot(r,cross(gn,along)),dot(r,along));
  float neb=fbm2(vec2(lon*2.2,g*5.)+3.); float neb2=fbm2(vec2(lon*5.,g*11.)+11.);
  float band=exp(-g*g*14.);
  c+=night*band*(mix(vec3(.030,.045,.13),vec3(.13,.05,.12),neb2)*smoothstep(.2,.75,neb)*2.6+vec3(.02,.026,.06));
  for(int k=0;k<3;k++){
   float sc=k==0?70.:(k==1?150.:300.); vec3 q=r*sc; vec3 id=floor(q);
   float hsh=hash3(id+float(k)*7.3);
   float dense=.02+.05*band;
   if(hsh<dense){
    vec3 f=fract(q)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
    float tw=.75+.25*sin(t*(1.+3.*hash3(id+5.))+hsh*900.);
    float sz=k==0?.085:(k==1?.11:.14);
    c+=night*mix(vec3(.75,.85,1.),vec3(1.,.86,.66),hash3(id+9.))*smoothstep(sz,0.,length(f))*tw*(k==0?4.:(k==1?1.8:.8))*smoothstep(.0,.12,r.y+.02);
   }
  }
 }
 if(dawn>.003){
  c=mix(c,sunCol*vec3(1.05,.62,.36),exp(-h*7.)*(.25+.75*pow(toSun,3.))*.85*dawn);
  c+=dawn*sunCol*vec3(1.,.72,.42)*(pow(toSun,18.)*.55+pow(toSun,160.)*1.6);
  c+=dawn*sunCol*smoothstep(.99980,.99995,toSun)*9.;
  if(r.y>.015){vec2 q=r.xz/r.y*.9; float f=fbm2(q*vec2(.55,1.7)+vec2(t*.01,3.));
   float streak=smoothstep(.5,.85,f)*smoothstep(.015,.12,r.y);
   c=mix(c,mix(vec3(.95,.55,.50),sunCol*vec3(1.25,.85,.55),pow(toSun,2.))*.9,streak*.6*dawn);}
 }
 // Sweeping cirrus above the shelf is further than the folded stars. Its
 // narrow warm underside is crossed by a much broader violet sky fill.
 float skyAngle=atan(r.x,-r.z);
 float cirrus=.18+.060*sin(skyAngle*1.6+.7)+.023*sin(skyAngle*6.2);
 float filament=exp(-abs(r.y-cirrus)*38.);
 vec2 w=vec2(skyAngle*2.6,r.y*21.)+skyEye.xz*.00022+vec2(t*.001,0.);
 float veils=smoothstep(.27,.79,textureLod(heightTex,w*.22,0.).r);
 c+=(night*.32+dawn*.55)*vec3(.088,.075,.16)*filament*veils;
 return distantShelves(c,r);
}
vec3 hazeCol(vec3 ray){return mix(skyLow,sunCol*vec3(1.05,.62,.36),dawn*(.25+.5*pow(max(dot(ray,SUN),0.),3.)));}
// light inside the cloud at a point, seen along `ray`
vec3 cloudGlow(vec3 p,vec3 ray){
 float up=smoothstep(-9.,3.,p.y-deck(p.xz));
 float open=exp(-(cloud(p+vec3(0.,5.,0.),0)*7.5)*thick*.7);        // open sky above: deeper in is darker
 vec3 c=mix(shadeCol*.25,mix(shadeCol,skyTop*1.5+vec3(.01),.5),up*open)*(.45+.55*open);
 float cm=dot(ray,MOON);
 if(moonGain>.002) c+=moonCol*moonGain*reach(p,MOON)*(mix(hg(cm,.5),hg(cm,-.2),.35)*4.+.3);
 // Lamp spill is warmer on the crest nearest the sources and turns violet
 // in the crevices. Directional moonlight reveals the shape of a white cloud.
 c+=mix(vec3(.012,.008,.035),vec3(.025,.018,.065),open)*up*night;
 c+=lampAt(p.xz)*lampGain*open*mix(.29,1.22,up);                     // warm light from the lit stars above
 if(sunGain>.002){
  float cs=dot(ray,SUN); float phase=mix(hg(cs,.55),hg(cs,-.2),.35)*4.+.25;
  c+=sunCol*sunGain*reach(p,SUN)*phase;
 }
 return c;
}
"""

SKY_FRAG = "#version 330\n" + WORLD + """
// The sky and the cloud volume, marched from the lens. Colour out, with the cloud's distance in alpha.
in vec2 uv; out vec4 o; uniform vec3 eye, fw, rt, up; uniform float tanfov, aspect, seedf, reading;
void main(){
 vec2 q=uv*2.-1.;
 vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 float T=1.; vec3 S=vec3(0.); float dsum=0.,wsum=0.;
 float top=13.;
 float t0=0., t1=700.;
 if(eye.y>top){ if(ray.y>=0.) t1=0.; else t0=(top-eye.y)/ray.y; }
 else if(ray.y>0.) t1=min(t1,(top-eye.y)/ray.y);
 float d=t0+.28*fract(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))+seedf*.61803);
 for(int i=0;i<130;i++){
  if(d>t1||T<.02) break;
  float st=max(.32,d*.03);
  vec3 p=eye+ray*d;
  float c=cloud(p,d<150.?2:0);
  if(c>.0005){
   float a=1.-exp(-c*thick*st);
   vec3 g=cloudGlow(p,ray);
   g=mix(g,hazeCol(ray),1.-exp(-d*haze));
   S+=T*a*g; dsum+=T*a*d; wsum+=T*a; T*=1.-a;
  }
  d+=st;
 }
 // As the words arrive the near side of the cloud bank falls into shadow.
 // Distant lamps and the bright crest retain their original light.
 float nearCloud=1.-smoothstep(85.,245.,dsum/max(wsum,.001));
 float shelter=reading*(1.-smoothstep(.08,.48,uv.y))*(.54+.46*nearCloud);
 vec3 c=sky(ray)*T+S*mix(vec3(1.),vec3(.28,.32,.41),shelter);
 o=vec4(c,mix(dsum/max(wsum,1e-4),3000.,T));
}
"""

BACK_FRAG = """#version 330
// The marched sky, laid behind everything at the cloud's own distance so a cloud tower hides the stars behind it.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform float tanfov, aspect, zn, zf;
void main(){vec2 px=.5/vec2(textureSize(src,0));
 o=(texture(src,uv+px*vec2(1,1))+texture(src,uv+px*vec2(-1,1))+texture(src,uv+px*vec2(1,-1))+texture(src,uv+px*vec2(-1,-1)))*.25;
 vec2 q=uv*2.-1.; float z=o.a/length(vec3(q.x*tanfov*aspect,q.y*tanfov,1.));
 float ndc=((zf+zn)-2.*zf*zn/max(z,zn))/(zf-zn);
 gl_FragDepth=min(ndc*.5+.5,.999999);}
"""

# where a star's centre is, how far it has gone into the heart (sA) and the emblem (sB)
PLACE = """
in vec4 ia;   // home, size
in vec4 ib;   // turn, turn rate, tilt, seed
in vec4 ic;   // time it is lit, paper, sway phase, takes part in the shapes (1) or not
in vec4 id;   // its place in the heart, when it sets off
in vec4 ie;   // its place in the emblem, when it sets off
in vec4 ig;   // its colour in the emblem
uniform float heartT, heartDur, emblemT, emblemDur, actorFade;
uniform vec4 ripples[6]; uniform vec2 rippleV[6];
float goA(){return ic.w>.5?smoothstep(0.,1.,(t-heartT-id.w)/heartDur):0.;}
float goB(){return ic.w>.5?smoothstep(0.,1.,(t-emblemT-ie.w)/emblemDur):0.;}
vec3 centre(float sA,float sB){
 vec3 c=ia.xyz+vec3(sin(t*.21+ic.z)*.22,sin(t*.33+ic.z*1.7)*.30,cos(t*.17+ic.z)*.22);
 if(ic.w>.5){
  vec3 a=id.xyz+vec3(sin(t*.5+ic.z)*.10,sin(t*.4+ic.z*1.3)*.12,0.);
  c=mix(c,a,sA)+vec3(sin(ic.z*3.)*5.,7.+3.*sin(ic.z*5.),cos(ic.z*4.)*5.)*sin(3.14159*sA)*.55;
  vec3 b=ie.xyz+vec3(sin(t*.5+ic.z)*.04,sin(t*.4+ic.z*1.3)*.05,0.)*(1.-smoothstep(0.,4.,t-emblemT-emblemDur-1.6));
  c=mix(c,b,sB)+vec3(cos(ic.z*4.)*3.,sin(ic.z*7.)*3.,2.+2.*sin(ic.z*3.))*sin(3.14159*sB)*.5;
 }
 return c;
}
float lit(){return smoothstep(0.,1.3,t-ic.x);}
// a ring of brightness that travels out from each wave's origin over stars already lit
float ripple(vec3 c){float s=0.; for(int i=0;i<6;i++){ if(rippleV[i].y<=0.) continue;
  float x=(t-ripples[i].w-distance(c,ripples[i].xyz)/rippleV[i].x)/.42; s+=rippleV[i].y*exp(-x*x)*step(-3.,x);} return s;}
"""

STAR_VERT = "#version 330\nuniform float t;\n" + PLACE + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float faceYaw, formSize, emblemSize;
out vec3 wp, lp, vn, tintTo; out vec2 bc; out float part, k, flare, paper, seed, form, toEmblem;
void main(){
 float sA=goA(), sB=goB(); form=max(sA,sB); toEmblem=sB;
 float size=mix(mix(ia.w,formSize*(.75+.5*fract(ib.w*7.3)),sA),emblemSize*(.8+.4*fract(ib.w*7.3)),sB)*mix(1.,actorFade,step(.5,ic.w));
 float yaw=mix(ib.x+ib.y*t,faceYaw+.25*sin(t*.6+ib.w*30.)*(1.-sB),form);
 float tilt=ib.z*(1.-form);
 vec3 q=pos; vec3 n=mat<.5?vec3(0.,0.,nrm.z):nrm;
 // the tassel hangs and sways a little
 float hang=max(-.56-pos.y,0.)*step(.5,mat);
 q.x+=sin(t*1.3+ib.w*20.)*hang*.22; q.z+=cos(t*1.07+ib.w*11.)*hang*.18;
 float ct=cos(tilt),stl=sin(tilt),cy=cos(yaw),sy=sin(yaw);
 q=vec3(q.x,q.y*ct-q.z*stl,q.y*stl+q.z*ct); n=vec3(n.x,n.y*ct-n.z*stl,n.y*stl+n.z*ct);
 q=vec3(q.x*cy+q.z*sy,q.y,-q.x*sy+q.z*cy); n=vec3(n.x*cy+n.z*sy,n.y,-n.x*sy+n.z*cy);
 lp=pos; vn=n; bc=st; part=mat; paper=ic.y; seed=ib.w; tintTo=ig.rgb;
 vec3 cen=centre(sA,sB);
 k=lit(); flare=exp(-max(t-ic.x,0.)*1.5)*step(ic.x,t)+ripple(cen)*k;
 wp=cen+q*size;
 gl_Position=vp*vec4(wp,1.);
}
"""

STAR_FRAG = "#version 330\n" + kit.NOISE + """
in vec3 wp, lp, vn, tintTo; in vec2 bc; in float part, k, flare, paper, seed, form, toEmblem;
uniform vec3 eye, SUN, sunCol, MOON, moonCol, skyTop, skyLow, shadeCol; uniform float sunGain, moonGain, t, level, pulse, lampGain, haze, dawn, fade;
uniform vec3 tints[10], glows[10]; uniform sampler2D lampTex; uniform vec4 lampRect;
out vec4 color;
const float RIN=.42;
float hole(vec2 p,vec2 c,float r){return smoothstep(r,r*.55,length(p-c));}
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 v=toEye/dist;
 vec3 lamp=textureLod(lampTex,(wp.xz-lampRect.xy)*lampRect.zw,0.).rgb*lampGain;
 vec3 amb0=mix(shadeCol*.55,skyTop*1.2+vec3(.03),.5)+lamp*.5;
 int pi=int(paper+.5);
 vec3 base=mix(tints[pi],tintTo,toEmblem), glow=mix(glows[pi],tintTo*vec3(1.,.9,.8)+vec3(.25,.12,.03),toEmblem);
 vec3 c;
 if(part<.5){
  vec3 n=normalize(cross(dFdx(wp),dFdy(wp))); if(dot(n,v)<0.) n=-n;        // flat facets, like folded paper
  // where we are on the star: along a point's ridge (s), across it (w), and in from the cut edge
  float a=atan(lp.x,lp.y); float r=length(lp.xy);
  float da=a-floor(a/1.2566371+.5)*1.2566371;
  float s=r*cos(da), w=abs(r*sin(da));
  float edge=.3505*(1.-s)-.9366*w;
  float along=dot(vec2(s-1.,w),vec2(-.9366,.3505));
  // the punched pattern: a row beside the edge, a row either side of each ridge, a ring round the middle
  float holes=0.;
  float e1=along*12.; holes=max(holes,hole(vec2(fract(e1)-.5,(edge-.115)*12.),vec2(0.),.17)*step(.085,along)*step(along,.60));
  for(int i=0;i<5;i++){float sk=.30+.105*float(i); holes=max(holes,hole(vec2(s,w),vec2(sk,.030+.052*(1.-sk)),.019-.002*float(i)));}
  holes=max(holes,hole(vec2(s,w),vec2(.185*cos(.314),.185*sin(.314)),.020));
  holes=max(holes,hole(vec2(s,w),vec2(.105,.0),.016));
  float foilband=smoothstep(.026,.020,edge);
  float pin=smoothstep(.006,.003,abs(edge-.058));                              // a fine gold line inside the edge
  holes*=1.-foilband;
  // paper: fibres, a faint cloudiness, the folds
  float fibre=noise3(vec3(s*165.,w*970.,seed*7.))*.56+noise3(lp*335.)*.44;
  float cloudy=noise3(lp*9.+seed*9.);
  float ridge=smoothstep(.016,.0,w), valley=smoothstep(.016,0.,abs(abs(da)-.6283)*r);
  vec3 alb=base*(.84+.18*fibre)*(.92+.12*cloudy)*(1.-.22*max(ridge,valley));
  // moon, sky and (at the end) the sun on the paper
  float nm=dot(n,MOON); float ns=dot(n,SUN);
  vec3 outside=alb*(moonCol*moonGain*(max(nm,0.)*.9+max(-nm,0.)*.22)+amb0*(.62+.38*n.y))*(1.-.4*min(k,1.));
  outside+=alb*sunCol*sunGain*(max(ns,0.)*.8+max(-ns,0.)*.55*(.8+.4*fibre));
  // the flame inside: the paper glows most near the middle, the folds leak light, the holes show the flame itself
  float g=k*mix(.16,1.,level)*(1.+.22*pulse)+flare*1.4;
  float prof=.50+1.05*exp(-r*r/.22);
  float thin=.72+.5*fibre-.25*cloudy;
  vec3 inside=glow*prof*thin*(.62+.38*abs(dot(n,v)))*g*1.25;
  inside+=glow*vec3(1.2,1.,.8)*(ridge*.55+valley*.9)*g*(.3+exp(-r*r/.3));
  float seeFlame=.35+exp(-r*r/.10)*2.4+exp(-r*r/.6)*.6;
  vec3 flame=mix(glow,vec3(1.,.82,.52),.55)*seeFlame*g*5.;
  c=outside+inside;
  c=mix(c,flame+outside*.1,holes);
  // gold foil along the cut edge and round the little star
  // A narrow chased-leaf vine and its seed apertures are cut beside each
  // ridge. Screen derivatives resolve the tooling into a tone at a distance.
  float veinWidth=.0018;
  float aa=max(fwidth(w),.00075);
  float stem=.065+.031*sin(10.5*s+seed*1.5)+.012*sin(26.*s);
  float etched=(1.-smoothstep(veinWidth,veinWidth+aa,abs(w-stem)))*smoothstep(.18,.32,s)*(1.-smoothstep(.68,.81,s));
  float leafAxis=sin(46.*s+seed*3.);
  float leaf=exp(-pow((w-stem-.021*leafAxis)/(.0045+aa),2.))*smoothstep(.1,.85,abs(leafAxis))*smoothstep(.22,.34,s)*(1.-smoothstep(.62,.78,s));
  c+=glow*g*(.47*etched+.29*leaf);
  float foil=max(foilband,max(pin*.85,etched*.70));
  vec3 h=normalize(v+MOON); vec3 hs=normalize(v+SUN);
  float tooth=noise3(lp*vec3(900.,900.,300.));
  vec3 gold=vec3(1.,.74,.32)*(.75+.5*tooth);
  vec3 foilc=gold*(amb0*1.5+moonCol*moonGain*(pow(max(dot(n,h),0.),40.)*6.+max(nm,0.)*.5)
    +sunCol*sunGain*(pow(max(dot(n,hs),0.),50.)*8.+max(ns,0.)*.5)+glow*g*(.55+1.3*exp(-r*r/.5)));
  c=mix(c,foilc,foil);
 }else{
  vec3 n=normalize(vn); if(dot(n,v)<0.) n=-n;
  float g=k*mix(.16,1.,level)+flare;
  float nm=dot(n,MOON), ns=dot(n,SUN);
  vec3 h=normalize(v+MOON), hs=normalize(v+SUN);
  if(part<1.5){
   vec3 gold=vec3(1.,.72,.30)*(.8+.4*noise3(lp*300.));
   c=gold*(amb0*1.3+moonCol*moonGain*(pow(max(dot(n,h),0.),36.)*5.+max(nm,0.)*.5)+sunCol*sunGain*(pow(max(dot(n,hs),0.),40.)*7.+max(ns,0.)*.6)+glow*g*.9);
  }else{
   float strand=.75+.25*noise3(lp*vec3(240.,8.,240.));
   vec3 silk=mix(base,vec3(.95,.70,.34),.45)*strand;
   c=silk*(amb0*.95+moonCol*moonGain*(max(nm,0.)*.7+.15)+sunCol*sunGain*(max(ns,0.)*.7+.25)+glow*g*.75);
  }
 }
 c=mix(mix(skyLow,sunCol*vec3(1.05,.62,.36),dawn*.4),c,exp(-dist*haze));
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c*fade,dist);
}
"""

HALO_VERT = "#version 330\nuniform float t;\n" + PLACE + """
uniform mat4 vp; uniform vec3 rt, up; uniform float formSize, emblemSize;
out vec2 q; out float k, paper, flare, toEmblem; out vec3 tintTo;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID];
 float sA=goA(), sB=goB(); toEmblem=sB; tintTo=ig.rgb;
 float size=mix(mix(ia.w,formSize,sA),emblemSize,sB)*mix(1.,actorFade,step(.5,ic.w));
 vec3 cen=centre(sA,sB);
 k=lit(); paper=ic.y; flare=exp(-max(t-ic.x,0.)*1.5)*step(ic.x,t)+ripple(cen)*k;
 gl_Position=vp*vec4(cen+(rt*q.x+up*q.y)*size*4.2,1.);
}
"""
HALO_FRAG = """#version 330
in vec2 q; in float k, paper, flare, toEmblem; in vec3 tintTo; out vec4 color;
uniform vec3 glows[10]; uniform float haloGain, level, pulse, fade;
void main(){
 float r2=dot(q,q);
 float a=exp(-r2*30.)*.50+exp(-r2*7.)*.085+.010*(1.-smoothstep(.1,1.,r2));
 a*=1.-smoothstep(.6,1.,r2);
 vec3 g=mix(glows[int(paper+.5)],tintTo*vec3(1.,.9,.8)+vec3(.25,.12,.03),toEmblem);
 color=vec4(g*a*haloGain*fade*(k*mix(.12,1.,level)*(1.+.3*pulse)+flare*1.6),0.);
}
"""

# the far sky of stars: tens of thousands of small lights out to the horizon
FAR_VERT = "#version 330\n" + """
in vec4 fa;   // place, size
in vec4 fb;   // time it is lit, paper, seed, unused
uniform mat4 vp; uniform vec3 eye; uniform float t, pxScale, level, haze;
out float k, paper, tw;
void main(){
 vec3 p=fa.xyz+vec3(0.,sin(t*.3+fb.z*40.)*.3,0.);
 float dist=length(p-eye);
 float px=fa.w/dist*pxScale;
 gl_PointSize=clamp(px,1.6,9.);
 k=smoothstep(0.,1.3,t-fb.x)*mix(.14,1.,level)*min(px*px/2.6,1.)*exp(-dist*haze);
 k+=exp(-max(t-fb.x,0.)*1.5)*step(fb.x,t)*.8;
 paper=fb.y; tw=.8+.2*sin(t*(1.5+2.*fb.z)+fb.z*300.);
 gl_Position=vp*vec4(p,1.);
}
"""
FAR_FRAG = """#version 330
in float k, paper, tw; out vec4 color; uniform vec3 glows[10]; uniform float farGain, fade;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float a=exp(-r2*3.2)*(1.-smoothstep(.7,1.,r2));
 color=vec4(mix(glows[int(paper+.5)],vec3(1.,.82,.55),.35)*a*k*tw*farGain*fade,0.);
}
"""

# fine gold dust in the air round the lens
DUST_VERT = "#version 330\n" + kit.NOISE + """
in vec4 seed;
uniform mat4 vp; uniform vec3 eye; uniform float t, pxScale, focus, blurPx, level;
out float a, soft;
void main(){
 float id=seed.w;
 vec3 vel=(vec3(hash1(id*1.3),hash1(id*2.7),hash1(id*4.1))-.5)*vec3(.10,.07,.10);
 vec3 p=seed.xyz+vel*t+vec3(sin(t*.31+id),cos(t*.23+id*1.7),sin(t*.27+id*.6))*.06;
 p=eye+mod(p-eye+12.,24.)-12.;                       // the dust travels with the lens
 float dist=length(p-eye);
 float coc=abs(dist-focus)/max(dist,.05)*blurPx;
 float size=(.004+.007*hash1(id*9.1+3.))/dist*pxScale;
 float px=max(size+coc,1.3);
 gl_PointSize=min(px,40.);
 float tw=.35+.65*pow(.5+.5*sin(t*(1.+2.*hash1(id*5.))+id*40.),3.);
 a=size*size/(px*px)*tw*smoothstep(12.,9.,dist)*smoothstep(.25,.7,dist);
 soft=px;
 gl_Position=vp*vec4(p,1.);
}
"""
DUST_FRAG = """#version 330
in float a, soft; out vec4 color; uniform vec3 dustCol; uniform float dustGain, fade;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float d=soft>3.?smoothstep(1.,.72,r2)*(.8+.2*r2):exp(-r2*2.5);
 color=vec4(dustCol*d*a*dustGain*fade,0.);
}
"""

# a comet of light that carries a word from one star to another, and the glitter thrown off where light lands
SPARK_VERT = "#version 330\n" + """
in vec4 cs;   // when along the flight the grain is shed (below 0: the comet's head), three random numbers
uniform mat4 vp; uniform vec3 eye, p0, p1, p2; uniform float t, t0, dur, pxScale, life, mode, spread;
out float k, hot;
vec3 path(float s){return mix(mix(p0,p1,s),mix(p1,p2,s),s);}
void main(){
 vec3 rnd=cs.yzw-.5; vec3 p; float size; k=0.; hot=0.;
 if(mode<.5){                                   // comet
  if(cs.x<0.){
   float s=clamp((t-t0)/dur,0.,1.); p=path(s*s*(3.-2.*s));
   k=step(t0,t)*step(t,t0+dur+.05)*5.; size=.34; hot=1.;
  }else{
   float age=t-(t0+dur*cs.x); float mine=life*(.35+cs.y);
   float s=cs.x; p=path(s*s*(3.-2.*s))+rnd*spread*(.12+age*1.1)+vec3(0.,-.22*age*age,0.);
   if(age>0.&&age<mine){float f=1.-age/mine; k=f*f*2.4*(.5+.5*sin(age*(9.+14.*cs.z)+cs.w*40.)); hot=f*f;}
   size=.045+.10*cs.z*cs.z;
  }
 }else{                                         // burst: glitter thrown out from a point, slowing and sinking
  float age=t-t0-cs.y*.12; float mine=life*(.4+.6*cs.z);
  vec3 dir=normalize(rnd+vec3(1e-3)); float sp=spread*(.25+cs.x*cs.x);
  p=p0+dir*sp*(1.-exp(-age*1.7))/1.7+vec3(0.,-.5*age*age,0.);
  if(age>0.&&age<mine){float f=1.-age/mine; k=f*f*3.*pow(.5+.5*sin(age*(8.+16.*cs.w)+cs.z*60.),2.); hot=f;}
  size=.05+.13*cs.w*cs.w;
 }
 float dist=length(p-eye);
 float px=size/dist*pxScale; gl_PointSize=clamp(px,1.5,mode<.5?70.:26.);
 k*=min(px*px/2.2,1.);
 gl_Position=vp*vec4(p,1.);
}
"""
SPARK_FRAG = """#version 330
in float k, hot; out vec4 color; uniform vec3 tone; uniform float fade;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float a=(exp(-r2*9.)+.16*exp(-r2*2.2))*(1.-smoothstep(.7,1.,r2));
 color=vec4(mix(tone,vec3(1.,.9,.72),hot*.6)*a*k*fade,0.);
}
"""

RAYS_FRAG = """#version 330
// Shafts from the sun: brightness smeared away from the sun's place in the picture, so clouds and stars cut it.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 sunAt; uniform float gain, seedf, aspect;
float hash2(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
void main(){
 const int N=28; vec2 d=(sunAt-uv); float len=length(d*vec2(aspect,1.));
 vec2 stp=d/float(N)*min(1.,.8/max(len,1e-3));
 float j=hash2(gl_FragCoord.xy+seedf*3.1);
 vec3 acc=vec3(0.); float w=1.,ws=0.;
 for(int i=0;i<N;i++){
  vec3 s=texture(src,uv+stp*(float(i)+j)).rgb;
  if(any(isnan(s))||any(isinf(s))) s=vec3(0.);
  float l=max(s.r,max(s.g,s.b));
  acc+=min(s,vec3(12.))*smoothstep(.9,2.6,l)*w; ws+=w; w*=.94;
 }
 o=vec4(acc/ws*gain*smoothstep(1.6,.2,len),0.);
}
"""

# ------------------------------------------------------------------ the scene

class Stars:
    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx; f = self.f = cfg["field"]
        self.track = kit.Track(cfg["camera"]); self.look = kit.Track(cfg["look"])
        puff = np.abs(2 * kit.fractal_noise((96, 96, 96), 2.3, 4) - 1) ** 0.8
        n3 = np.stack([kit.fractal_noise((96, 96, 96), 2.9, 3), puff], axis=-1)
        self.noise = C.texture3d((96, 96, 96), 2, n3.astype("f2").tobytes(), dtype="f2")
        self.noise.filter = (gl.LINEAR, gl.LINEAR)
        self.h2 = np.stack([kit.fractal_noise((512, 512), 2.6, 5), kit.fractal_noise((512, 512), 2.2, 6)], axis=-1)
        self.height = C.texture((512, 512), 2, self.h2.astype("f2").tobytes(), dtype="f2")
        self.height.filter = (gl.LINEAR, gl.LINEAR)
        # A second set of ridges winds beneath the community. Their crests
        # meet the paper and the actors' feet in the ray-marched volume.
        xx,zz=np.meshgrid(np.linspace(-124.,124.,320),np.linspace(-465.,75.,680))
        veil_y=np.full_like(xx,-8.)
        weight=np.zeros_like(xx)
        for guest in cfg.get("neighbours",[]):
            gx,gy,gz=guest["foot"]; size=guest["size"]
            u=(xx-gx)/size
            v=(zz-gz)/size
            slant=.36*np.sin(gz*.083)
            radius=(u+v*slant)**2*.46+v*v*.72
            influence=np.exp(-radius*.72)
            billow=(.42*np.sin(3.*u+v)+.26*np.sin(4.1*v-1.8*u)) * np.minimum(radius,1.)
            veil_y=np.maximum(veil_y,(gy-1.85)+billow-1.48*radius)
            weight=np.maximum(weight,influence)
        bank_data=np.stack([veil_y,np.minimum(1.,1.65*weight)],axis=-1).astype("f2")
        self.bank=C.texture((xx.shape[1],xx.shape[0]),2,bank_data.tobytes(),dtype="f2")
        self.bank.filter=(gl.LINEAR,gl.LINEAR)
        self.bank.repeat_x=self.bank.repeat_y=False
        self.p_sky = stage.screen(SKY_FRAG); self.p_back = stage.screen(BACK_FRAG)
        self.p_star = C.program(vertex_shader=STAR_VERT, fragment_shader=STAR_FRAG)
        self.p_halo = C.program(vertex_shader=HALO_VERT, fragment_shader=HALO_FRAG)
        self.p_far = C.program(vertex_shader=FAR_VERT, fragment_shader=FAR_FRAG)
        self.p_dust = C.program(vertex_shader=DUST_VERT, fragment_shader=DUST_FRAG)
        self.p_spark = C.program(vertex_shader=SPARK_VERT, fragment_shader=SPARK_FRAG)
        self.p_rays = stage.screen(RAYS_FRAG)
        srng = np.random.default_rng(9); ns = 2600
        sp = srng.random((ns, 4)); sp[0, 0] = -1.0
        self.sparks = C.vertex_array(self.p_spark, [(C.buffer(sp.astype("f4").tobytes()), "4f", "cs")], skip_errors=True)
        self.n_sparks = ns
        self.build_field()
        inst = self.inst.astype("f4")
        names = ("ia", "ib", "ic", "id", "ie", "ig")
        self.stars = stage.mesh(self.p_star, star(), (inst, "4f 4f 4f 4f 4f 4f", *names))
        ibuf = C.buffer(inst.tobytes())
        self.halos = C.vertex_array(self.p_halo, [(ibuf, "4f 4f 4f 4f 4f 4f/i", *names)], skip_errors=True)
        self.far = C.vertex_array(self.p_far, [(C.buffer(self.farpts.astype("f4").tobytes()), "4f 4f", "fa", "fb")], skip_errors=True)
        rng = np.random.default_rng(5); nd = f.get("dust", 9000)
        dust = np.concatenate([rng.uniform(-12, 12, (nd, 3)), rng.uniform(0, 1000, (nd, 1))], axis=1)
        self.dust = C.vertex_array(self.p_dust, [(C.buffer(dust.astype("f4").tobytes()), "4f", "seed")], skip_errors=True)
        self.n_dust = nd
        papers = [np.array([0.93, 0.86, 0.72])] + [0.39 * rgb(h) + 0.61 * np.array([0.88, 0.77, 0.63]) for h in NINE]
        glows = [np.array([1.0, 0.62, 0.25])] + [0.43 * rgb(h) / max(rgb(h).max(), 1e-3) + np.array([0.54, 0.34, 0.19]) for h in NINE]
        glows[9] = np.array([0.30, 0.46, 1.0])        # Compliment's navy glows a lighter blue
        for p in (self.p_star, self.p_halo, self.p_far):
            if "tints" in p: p["tints"].write(np.array(papers, "f4").tobytes())
            if "glows" in p: p["glows"].write(np.array(glows, "f4").tobytes())
        self.lamp = C.texture(self.lamp_shape, 3, dtype="f2"); self.lamp.filter = (gl.LINEAR, gl.LINEAR)
        self.lamp.repeat_x = self.lamp.repeat_y = False
        self.glow_rgb = np.array(glows)
        self.lamp_t = None
        self.setup_words(stage)
        print(f"stars: {len(self.inst)} folded stars, {len(self.farpts)} far lights", flush=True)

    # ---- where the stars hang and when each is lit
    def deck(self, x, z):
        u = (np.asarray(x) / 460.0 % 1.0) * 512 - 0.5; v = (np.asarray(z) / 460.0 % 1.0) * 512 - 0.5
        i0 = np.floor(u).astype(int); j0 = np.floor(v).astype(int); fu = u - i0; fv = v - j0
        h = self.h2
        def at(j, i): return h[j % 512, i % 512]
        s = (at(j0, i0) * ((1 - fu) * (1 - fv))[..., None] + at(j0, i0 + 1) * (fu * (1 - fv))[..., None]
             + at(j0 + 1, i0) * ((1 - fu) * fv)[..., None] + at(j0 + 1, i0 + 1) * (fu * fv)[..., None])
        return -9.0 + 7.0 * s[..., 0] ** 2 + 13.0 * s[..., 1] ** 4

    def build_field(self):
        f = self.f; rng = np.random.default_rng(f["seed"]); n = f["count"]
        x = rng.uniform(-f["half_width"], f["half_width"], n); z = rng.uniform(f["z_far"], f["z_near"], n)
        y = self.deck(x, z) + f["low"] + (f["high"] - f["low"]) * rng.random(n) ** 1.35
        size = f["sizes"][0] + (f["sizes"][1] - f["sizes"][0]) * rng.random(n) ** 2.2
        # Loosely gather the field into two sweeping wings of paper. Leave
        # uneven openings for the actors' silhouettes and a long sightline.
        side=np.where(x<0.,-1.,1.)
        wing=side*(12.+5.8*np.sin(z*.025+side*.74))
        x=.88*x+wing*(1.-np.minimum(np.abs(x)/f["half_width"],1.))**2
        y+=2.8*np.sin(z*.026+x*.025)
        P = np.stack([x, y, z], axis=1)
        # keep the air along the camera's path clear
        ts = np.arange(0, self.cfg["output"]["seconds"] + 0.01, 0.25)
        path = np.array([self.track("pos", t) for t in ts])
        for _ in range(2):
            d = np.linalg.norm(P[:, None, :] - path[None], axis=2); j = d.argmin(axis=1); dm = d[np.arange(n), j]
            near = dm < f["clear"]
            away = P[near] - path[j[near]]; away[:, 1] *= 0.6
            away /= np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-3)
            P[near] = path[j[near]] + away * (f["clear"] + rng.uniform(0.5, 3.0, (near.sum(), 1)))
        share = np.array([f["cream_share"]] + [(1 - f["cream_share"]) / 9] * 9)
        paper = rng.choice(10, n, p=share).astype(float)
        yaw = rng.uniform(0, 6.283, n); rate = rng.uniform(-0.16, 0.16, n); tilt = rng.uniform(-0.22, 0.22, n)
        seed = rng.uniform(0.02, 1.0, n); sway = rng.uniform(0, 6.283, n)
        self.names = {}
        for i, h in enumerate(self.cfg.get("heroes", [])):
            P[i] = h["at"]; size[i] = h["size"]; paper[i] = h.get("paper", 0); yaw[i] = h.get("yaw", 0.0)
            rate[i] = h.get("turn", 0.02); tilt[i] = h.get("tilt", 0.05); self.names[h["name"]] = i
        self.P = P
        # light passes from star to star: each wave starts at a place and travels out
        lit = np.full(n, 1e6)
        for h in self.cfg.get("heroes", []):
            if "lit" in h: lit[self.names[h["name"]]] = h["lit"]
        for c in self.cfg.get("comets", []):               # a comet lights the star it lands on
            if isinstance(c["to"], str) and c.get("lights", True):
                lit[self.names[c["to"]]] = min(lit[self.names[c["to"]]], c["t"] + c["takes"])
        jit = rng.uniform(0, 1, n)
        for w in self.cfg.get("waves", []):
            at = P[self.names[w["from"]]] if "from" in w else np.array(w["at"], float)
            d = np.linalg.norm((P - at) * np.array([1, w.get("flat", 1.0), 1]), axis=1)
            reach = w.get("reach", 1e9)
            when = w["t"] + (d / w["speed"]) ** w.get("curve", 1.0) + jit * w.get("scatter", 0.5)
            ok = (d <= reach) & (d > 0.01)
            lit[ok] = np.minimum(lit[ok], when[ok])
        self.lit = lit
        inst = np.zeros((n, 24))
        inst[:, 0:3] = P; inst[:, 3] = size
        inst[:, 4], inst[:, 5], inst[:, 6], inst[:, 7] = yaw, rate, tilt, seed
        inst[:, 8], inst[:, 9], inst[:, 10] = lit, paper, sway
        inst[:, 12:15] = P; inst[:, 16:19] = P; inst[:, 20:23] = 1.0
        self.shape_stars(inst, rng)
        self.inst = inst; self.paper = paper.astype(int)
        # the far sky: small lights to the horizon, lit by the same waves
        m = f["far_count"]
        fx = rng.uniform(-f["far_half_width"], f["far_half_width"], m); fz = rng.uniform(f["far_z"], f["z_near"] + 100, m)
        fy = self.deck(fx, fz) + f["low"] + (f["far_high"] - f["low"]) * rng.random(m) ** 1.5
        FP = np.stack([fx, fy, fz], axis=1)
        inside = (np.abs(fx) < f["half_width"]) & (fz > f["z_far"]) & (fz < f["z_near"])
        flit = np.full(m, 1e6); fj = rng.uniform(0, 1, m)
        for w in self.cfg.get("waves", []):
            at = P[self.names[w["from"]]] if "from" in w else np.array(w["at"], float)
            d = np.linalg.norm((FP - at) * np.array([1, w.get("flat", 1.0), 1]), axis=1)
            when = w["t"] + (d / w["speed"]) ** w.get("curve", 1.0) + fj * w.get("scatter", 0.5)
            ok = d <= w.get("reach", 1e9)
            flit[ok] = np.minimum(flit[ok], when[ok])
        fpaper = rng.choice(10, m, p=share)
        far = np.stack([fx, fy, fz, rng.uniform(0.5, 1.1, m), flit, fpaper, rng.uniform(0, 1, m), np.zeros(m)], axis=1)
        self.farpts = far[~inside]
        # the map of warm light the lit stars throw on the cloud below: 2 m a cell
        self.lamp_cell = 2.0
        self.lamp_origin = np.array([-f["half_width"] - 20.0, f["z_far"] - 20.0])
        self.lamp_shape = (int((2 * f["half_width"] + 40) / 2), int((f["z_near"] - f["z_far"] + 40) / 2))   # cells in x, z
        hgt = np.maximum(P[:, 1] - self.deck(P[:, 0], P[:, 2]), 1.5)
        self.lamp_w = size ** 2 * 26.0 / (hgt ** 2 + 30.0)
        self.lamp_ij = (np.clip(((P[:, 0] - self.lamp_origin[0]) / 2).astype(int), 0, self.lamp_shape[0] - 1),
                        np.clip(((P[:, 2] - self.lamp_origin[1]) / 2).astype(int), 0, self.lamp_shape[1] - 1))

    def place(self, where):
        return self.P[self.names[where]] if isinstance(where, str) else np.array(where, float)

    def shape_stars(self, inst, rng):
        """Choose the stars that gather into the heart and then the emblem, and give each its place in both."""
        sh = self.cfg["shapes"]; m = sh["count"]; c = np.array(sh["centre"], float); P = inst[:, 0:3]
        d = np.linalg.norm((P - c) * np.array([1, 1.4, 1]), axis=1); d[:len(self.cfg.get("heroes", []))] = 1e9
        d[P[:, 2] > sh.get("ahead_of", 1e9)] = 1e9          # only stars ahead of the camera, so none flies past the lens
        who = np.argsort(d)[:m]
        # the heart: a band of stars along its outline, open in the middle for the sun
        th = np.linspace(0, 2 * np.pi, 4001)
        hx = 16 * np.sin(th) ** 3; hy = 13 * np.cos(th) - 5 * np.cos(2 * th) - 2 * np.cos(3 * th) - np.cos(4 * th)
        seg = np.hypot(np.diff(hx), np.diff(hy)); along = np.concatenate([[0], np.cumsum(seg)])
        u = (np.arange(m) + rng.random(m)) / m * along[-1]
        x = np.interp(u, along, hx); y = np.interp(u, along, hy)
        nx = np.interp(u, along[1:], np.diff(hy) / seg); ny = -np.interp(u, along[1:], np.diff(hx) / seg)
        off = rng.normal(0, 1.0, m) * sh.get("band", 1.1)
        scale = sh["heart_height"] / 29.2
        heart = np.stack([(x + nx * off) * scale, (y + 2.4 + ny * off) * scale, rng.normal(0, 0.8, m)], axis=1)
        # the emblem: places on its two hearts, the globe and the branches, in their colours
        from p3d import brand
        pts = brand.logo_points(n=6000, seed=7)
        pick = rng.choice(len(pts["x"]), m, replace=False, p=pts["weight"] / pts["weight"].sum())
        emblem = np.stack([pts["x"][pick], pts["y"][pick], rng.normal(0, 0.01, m)], axis=1) * sh["emblem_height"]
        ecol = np.asarray(pts["rgb"], float)[pick]
        if ecol.max() > 1.5: ecol = ecol / 255.0
        # pair them so nobody crosses the whole picture: order all three by where they are from left to right
        o_star = np.argsort(P[who, 0]); o_heart = np.argsort(heart[:, 0]); o_emb = np.argsort(emblem[:, 0])
        hs = np.empty((m, 3)); hs[o_star] = heart[o_heart]
        es = np.empty((m, 3)); ec = np.empty((m, 3)); es[o_star] = emblem[o_emb]; ec[o_star] = ecol[o_emb]
        inst[who, 11] = 1.0
        inst[who, 12:15] = c + hs; inst[who, 15] = rng.uniform(0, sh.get("heart_spread", 2.5), m)
        inst[who, 16:19] = c + es; inst[who, 19] = rng.uniform(0, sh.get("emblem_spread", 1.6), m)
        inst[who, 20:23] = ec ** 2.2
        self.actors = who

    def setup_words(self, stage):
        from p3d import brand
        from stars_inscriptions import CloudWriting
        from stars_neighbours import Neighbours
        self.writing = CloudWriting(stage)
        self.neighbours = Neighbours(stage.ctx, self.cfg.get("neighbours", []))
        L = self.letters = lettering.Lettering(stage)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16)}
        light = {8: "#6F8CFF"}                               # Compliment's navy is lettered in a lighter blue
        for i, (name, h) in enumerate(zip(NAMES, NINE)):
            c = rgb(light.get(i, h)); cols[name.lower()] = tuple(0.92 * c / c.max() * 0.85 + 0.12)
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.blocks = {}
        for spec in self.cfg.get("words", []):
            b = lettering.Block(L, spec, cols, {"emblem": logo})
            if "glint" in spec: b.spec["_glint"] = cols[spec["glint"]]
            self.blocks[spec["id"]] = b
        self.emblem = L.picture(logo, 1.0)
        self.readings = [b for b in self.blocks.values() if b.spec.get("inscription")]

    def reading(self,t):
        return max((kit.smooth(b.enter["t"]-.8,b.enter["t"]+.4,t)
                    *(1.-kit.smooth(b.exit["t"],b.exit["t"]+b.exit["takes"],t))
                    for b in self.readings),default=0.)

    def ripples(self, t):
        act = [w for w in self.cfg.get("waves", []) if w["t"] <= t <= w["t"] + w.get("lasts", 14.0) and w.get("flash", 0.7) > 0]
        act = sorted(act, key=lambda w: -w["t"])[:6]
        R = np.zeros((6, 4), "f4"); V = np.zeros((6, 2), "f4")
        for i, w in enumerate(act):
            R[i, :3] = self.place(w["from"] if "from" in w else w["at"]); R[i, 3] = w["t"]; V[i] = (w["speed"], w.get("flash", 0.7))
        return R, V

    def lamp_map(self, t, level):
        k = np.clip((t - self.lit) / 1.3, 0, 1); k = k * k * (3 - 2 * k) * (0.16 + 0.84 * level)
        k += np.exp(-np.maximum(t - self.lit, 0) * 1.5) * (t >= self.lit)
        nx, nz = self.lamp_shape
        m = np.zeros((nz, nx, 3))
        np.add.at(m, (self.lamp_ij[1], self.lamp_ij[0]), self.glow_rgb[self.paper] * (k * self.lamp_w)[:, None])
        ker = np.array([1, 4, 8, 12, 14, 12, 8, 4, 1], float); ker /= ker.sum()
        for ax in (0, 1):
            m = sum(np.roll(m, s - 4, axis=ax) * ker[s] for s in range(9))
        self.lamp.write(m.astype("f2").tobytes())

    def values(self, t):
        L, k = self.look, self.cfg["sky"]
        el = math.radians(L("sun_height", t)); az = math.radians(k["sun_turn"])
        sun = (math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el))
        # Pearl-blue fill keeps the opening and quiet passages luminous.
        def twilight(channel, minimum):
            return tuple(np.maximum(L(channel,t),minimum))
        return {"t": t, "thick": k["thick"], "sunGain": L("sun",t),
                "moonGain": max(.85,L("moon",t)), "lampGain": k["lamp"],
                "night": L("night", t), "dawn": max(.18,L("dawn",t)), "haze": L("haze", t),
                "SUN": sun, "sunCol": tuple(L("sun_colour", t)), "MOON": tuple(kit.unit(k["moon_toward"])), "moonCol": tuple(k["moon_colour"]),
                "skyTop": twilight("sky_top",(.022,.045,.12)), "skyLow": twilight("sky_low",(.10,.13,.23)), "shadeCol": twilight("shade",(.05,.082,.17)),
                "noiseTex": 2, "heightTex": 3, "lampTex": 4, "bankTex": 5, "level": L("level", t), "pulse": self.pulse(t),
                "lampRect": (self.lamp_origin[0], self.lamp_origin[1], 1 / (self.lamp_shape[0] * 2.0), 1 / (self.lamp_shape[1] * 2.0)),
                "heartT": self.cfg["shapes"]["heart_at"], "heartDur": self.cfg["shapes"]["heart_takes"],
                "emblemT": self.cfg["shapes"]["emblem_at"], "emblemDur": self.cfg["shapes"]["emblem_takes"],
                "faceYaw": self.cfg["shapes"].get("face", 0.0), "formSize": self.cfg["shapes"].get("star_size", 0.9),
                "emblemSize": self.cfg["shapes"].get("emblem_star", 0.5), "actorFade": L("actors", t),
                "fade": L("stars", t)}

    def pulse(self, t):
        """A short lift on each strong beat of the music."""
        hits = self.cfg.get("hits", [])
        return float(sum(h[1] * math.exp(-(t - h[0]) / 0.28) for h in hits if 0 <= t - h[0] < 2.0))

    def lens(self, t, aspect, jitter):
        tr = self.track
        return kit.Lens(tr("pos", t), tr("look", t), tr("fov", t), tr("focus", t), tr("blur", t), aspect,
                        roll=tr("roll", t), near=0.08, far=4000.0, jitter=jitter)

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens)
        q = round(t * 30)                                   # the lamp map is drawn at this 30th of a second, wherever a part starts
        if self.lamp_t != q:
            self.lamp_map(q / 30.0, self.values(q / 30.0)["level"]); self.lamp_t = q
        self.noise.use(2); self.height.use(3); self.lamp.use(4); self.bank.use(5)
        C.disable(gl.DEPTH_TEST)
        stage.run(self.p_sky, stage.scratch_fbo, skyEye=tuple(lens.pos), reading=self.reading(t), seedf=float(int(t * 6000) % 97), **v, **lv)
        stage.ms.use()
        C.enable(gl.DEPTH_TEST)
        stage.scratch.use(0)
        kit.put(self.p_back[0], src=0, tanfov=lens.tan, aspect=lens.aspect, zn=lens.near, zf=lens.far); self.p_back[1].render(vertices=3)
        R, V = self.ripples(t)
        for p in (self.p_star, self.p_halo):
            p["ripples"].write(R.tobytes()); p["rippleV"].write(V.tobytes())
        kit.put(self.p_star, **v, **lv)
        self.stars.render(instances=len(self.inst))
        self.neighbours.draw(lens,t)
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = C.fbo; target.depth_mask = False
        look = self.cfg["sky"]
        kit.put(self.p_halo, haloGain=look["halo"], **v, **lv)
        self.halos.render(gl.TRIANGLES, vertices=6, instances=len(self.inst))
        C.enable(gl.PROGRAM_POINT_SIZE)
        px = stage.H / (2 * lens.tan)
        kit.put(self.p_far, pxScale=px, farGain=look["far"], **v, **lv)
        self.far.render(gl.POINTS, vertices=len(self.farpts))
        kit.put(self.p_dust, pxScale=px, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5,
                dustCol=tuple(look["dust_colour"]), dustGain=look["dust"] * (0.25 + 0.75 * v["level"]), **v, **lv)
        self.dust.render(gl.POINTS, vertices=self.n_dust)
        for c in self.cfg.get("comets", []):
            if c["t"] - 0.1 <= t <= c["t"] + c["takes"] + c.get("life", 2.2) * 1.4:
                a, b = self.place(c["from"]), self.place(c["to"])
                mid = (a + b) / 2 + np.array(c.get("lift", [0, 0.25 * np.linalg.norm(b - a), 0]))
                kit.put(self.p_spark, mode=0.0, p0=tuple(a), p1=tuple(mid), p2=tuple(b), t0=c["t"], dur=c["takes"], life=c.get("life", 2.2),
                        spread=c.get("spread", 0.5), pxScale=px, tone=tuple(self.glow_rgb[c.get("paper", 0)] * c.get("gain", 1.0)), **v, **lv)
                self.sparks.render(gl.POINTS, vertices=self.n_sparks)
        for b in self.cfg.get("bursts", []):
            if b["t"] <= t <= b["t"] + b.get("life", 3.0) + 0.2:
                kit.put(self.p_spark, mode=1.0, p0=tuple(self.place(b["at"])), t0=b["t"], life=b.get("life", 3.0), spread=b.get("speed", 9.0),
                        pxScale=px, tone=tuple(self.glow_rgb[b.get("paper", 0)] * b.get("gain", 1.0)), **v, **lv)
                self.sparks.render(gl.POINTS, vertices=int(self.n_sparks * b.get("share", 1.0)))
        target.depth_mask = True; C.disable(gl.BLEND)

    def air(self, stage, lens, t):
        gain = self.look("rays", t)
        if gain <= 0.003:
            return
        sun = np.array(self.values(t)["SUN"]); z = sun @ lens.f
        if z <= 0.02:
            return
        at = (0.5 + 0.5 * (sun @ lens.r) / (z * lens.tan * lens.aspect), 0.5 + 0.5 * (sun @ lens.u) / (z * lens.tan))
        stage.hdr.use(0)
        stage.run(self.p_rays, stage.scratch_fbo, src=0, sunAt=at, gain=gain * kit.smooth(0.02, 0.3, z),
                  seedf=float(int(t * 6000) % 89), aspect=lens.aspect)
        stage.add_scratch()

    def over(self, stage, t):
        """The lettering and the emblem, laid sharp over the picture."""
        L = self.letters; L.exposure = self.track("exposure", t)
        sh = self.cfg["shapes"]
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        backdrop = kit.smooth(178.3,183.4,t)
        if backdrop > 0:
            stage.run(self.writing.card,stage.sum_fbo,reveal=backdrop)
        if show > 0:
            # the emblem stands where the stars made it, then rises to its place on the end card
            lens = self.lens(t, L.aspect, (0, 0)); c = np.array(sh["centre"], float) - lens.pos
            z = c @ lens.f
            x = (0.5 + 0.5 * (c @ lens.r) / (z * lens.tan * lens.aspect)) * 1080 * L.aspect
            y = (0.5 - 0.5 * (c @ lens.u) / (z * lens.tan)) * 1080
            h = sh["emblem_height"] / (z * 2 * lens.tan) * 1080
            k = kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t)
            cx, cy, ch = sh["card"]
            x, y, h = x + (cx - x) * k, y + (cy - y) * k, h + (ch - h) * k
            w = h * self.emblem["w"]
            glow = 1.0 + sh.get("mark_glow", 0.5) * math.exp(-((t - sh["mark_at"] - sh["mark_takes"]) / 1.2) ** 2)
            L.put(self.emblem, x - w / 2, y - h / 2, colour=(glow, glow, glow), alpha=float(show), w=w, h=h)
        read_light = self.reading(t)
        if read_light > 0:
            stage.run(self.writing.mist,stage.sum_fbo,readLight=read_light,time=t)
        active = [b for b in self.readings if b.enter["t"] <= t <= b.exit["t"] + b.exit["takes"]]
        if active:
            self.writing.draw(self,stage,t,active)
        for b in self.blocks.values():
            if not b.spec.get("inscription"):
                b.draw(t, self.blocks)

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    from flight_path import directed

    # The wordless brass lift crosses the paired sprig and passes through its heart.
    # This is the 90–109 second excursion from the concert’s Song 1 Flight score.
    filmed_stars = directed(Stars, [(90, 109, 7, 1)],
                            ((1.8, .97, .36), (.72, .42, 1.38)), seed=1)
    kit.render("stars", filmed_stars)
