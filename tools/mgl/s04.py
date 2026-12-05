"""I'm Sorry, Please Forgive Me (Song 4): rain on a still lake before dawn.

A wide dark lake under low cloud, far hills in the mist, reeds near the lens. Real rain falls:
streaks in the air at many depths, and every drop a true ring in the water, so the moon's path
breaks and mends. Two rings meet, and where they meet the water turns warm. The warmth stays
and spreads with each phrase, and each new place it reaches takes one expression's colour.
The rain eases, the cloud thins, the moon's path steadies. At the last climax the cloud opens
to an apricot dawn, the lake lies still and mirrors the sky, and the warm rings together are
two hearts on the water with the Earth seen through them. The hearts of light then stand up
from the water and become the emblem while the day turns pastel.

The water is one surface with true normals: wind ripples, the rain's rings, the large rings
of the story and the rings each warm place sends out on the music's downbeats. It mirrors the
sky itself (cloud, moon, dawn) and, through the kit's floor mirror, the hills, the reeds, the
rain and the emblem.
"""
from functools import lru_cache
import math
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image
import kit
import lettering
import s04_lakelight as lake_light
from s04_shore import Shore
from s04_flight import Flight, held_light, pearl
from s04_headland import PROBE, Headland
from stars import NINE, NAMES, rgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))

NR, NP = 20, 8                 # rings and warm places the water can hold at one moment

# ------------------------------------------------------------------ shaders

WORLD = kit.NOISE + PROBE + """
uniform sampler2D cloudTex;
uniform float t, cover, moonGain, night, dawn, sunGain, haze;
uniform vec3 MOON, SUN, moonCol, sunCol, skyTop, skyLow, shadeCol;
// the low cloud: how much of it lies in a direction (0 clear, 1 thick)
float deck(vec3 r,out float fine){
 vec2 q=r.xz/(r.y+.14); vec2 w=vec2(t*.0030,t*.0012);
 float a=texture(cloudTex,q*.045+w).r, b=texture(cloudTex,q*.13+w*2.1+.31).g, c=texture(cloudTex,q*.47+w*3.7+.7).r;
 float n=a*.60+b*.28+c*.12; float th=mix(.74,.16,cover);
 fine=clamp(1.-(n-th)/.5,0.,1.)*.65+(b*.6+c*.4)*.35;                      // bright where the cloud is thin
 return smoothstep(th,th+.26,n)*(1.-.6*pow(max(dot(r,MOON),0.),4.));     // the cloud is thinner where the moon stands
}
// the sky. direct 1: with the moon's and the sun's own discs and the stars; 0: as the water mirrors it
vec3 sky(vec3 r,float direct){
 float h=max(r.y,0.); float toSun=max(dot(r,SUN),0.), toMoon=max(dot(r,MOON),0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.5));
 vec3 dawnCol=sunCol*vec3(1.05,.62,.38);
 c=mix(c,dawnCol,exp(-h*9.)*(.08+.72*pow(toSun,9.))*.76*dawn);
 c+=dawn*sunCol*vec3(1.,.7,.4)*(pow(toSun,24.)*.45+pow(toSun,220.)*1.0);
 if(direct>.5&&night>.003&&r.y>.02){
  vec3 q=r*140.; vec3 id=floor(q); float hs=hash3(id);
  if(hs<.035){vec3 f=fract(q)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
   c+=night*vec3(.8,.88,1.)*smoothstep(.10,0.,length(f))*(.7+.3*sin(t*(1.+3.*hash3(id+5.))+hs*900.))*2.2;}
 }
 // A shaded lunar limb and dark maria survive the larger projection.
 vec3 east=normalize(cross(MOON,vec3(0,1,0)));
 vec3 north=cross(east,MOON);
 vec2 lunar=vec2(dot(r,east),dot(r,north))/.0175;
 float disc=dot(lunar,lunar);
 if(direct>.5 && disc<1.04 && toMoon>0.){
   vec3 ball=vec3(lunar,sqrt(max(0.,1.-disc)));
   float maria=texture(cloudTex,.5+.25*lunar).g*.69+texture(cloudTex,lunar*.83).r*.31;
   float relief=texture(cloudTex,lunar*2.6).g;
   float basalt=mix(.44,1.14,smoothstep(.36,.57,maria))*(.87+.18*relief);
   c+=moonCol*moonGain*basalt*(.20+2.8*max(0.,dot(ball,normalize(vec3(-.48,.30,.74)))))*
      (1.-smoothstep(.92,1.04,disc));
 }
 c+=moonCol*moonGain*(pow(toMoon,2100.)*.51+pow(toMoon,92.)*.17+pow(toMoon,12.)*.05);
 c+=sunCol*sunGain*direct*(smoothstep(.99972,.99990,toSun)*9.+pow(toSun,900.)*1.5);
 float fine; float d=deck(r,fine);
 vec3 cl=shadeCol*(.30+1.45*fine*fine);
 cl+=moonCol*moonGain*(pow(toMoon,5.)*.5*(1.-.75*d)+.05*fine);
 vec3 under=mix(vec3(.18,.30,.39),sunCol*vec3(1.25,.82,.5),pow(toSun,2.))*(.45+.75*fine);
 cl=mix(cl,under,dawn*clamp(exp(-h*3.5)*(.22+.78*toSun*toSun)+.4*pow(toSun,4.),0.,1.));
 float veil=texture(cloudTex,r.xz/(.12+max(.0,r.y))*.088+vec2(t*.0009,.26)).g;
 c+=vec3(.044,.064,.10)*night*(.14+.45*pow(veil,3.));
 cl+=vec3(.22,.24,.28)*pow(fine,4.)*(.35*moonGain+1.4*dawn)*(.2+.8*pow(toSun,3.));
 return mix(c,cl,d*.93);
}
// the mist lies low: how much of it a ray passes through
float fogTau(float y0,vec3 r,float d){
 const float H=16.; float k=r.y/H; float x=clamp(k*d,-30.,30.);
 float integ=abs(x)<1e-3?d:(1.-exp(-x))/k;
 return haze*exp(-max(y0,0.)/H)*integ;
}
vec3 fogCol(vec3 r){
 float toSun=max(dot(r,SUN),0.), toMoon=max(dot(r,MOON),0.);
 return mix(skyLow,shadeCol,.35)*.85+moonCol*moonGain*(pow(toMoon,6.)*.12+.01)+sunCol*vec3(1.05,.62,.38)*dawn*(.012+.25*pow(toSun,7.));
}
vec3 fogged(vec3 c,float y0,vec3 r,float d){return mix(fogCol(r),c,exp(-fogTau(y0,r,d)));}
"""

SKY_FRAG = "#version 330\n" + WORLD + """
in vec2 uv; out vec4 o; uniform vec3 fw, rt, up, realEye; uniform float tanfov, aspect;
void main(){
 vec2 q=uv*2.-1.; vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 ray.y=max(ray.y,.0005); ray=normalize(ray);
 vec3 c=fogged(sky(ray,1.),realEye.y,ray,5000.);
 o=vec4(c,3000.);
}
"""

WATER_VERT = """#version 330
in vec3 pos; uniform mat4 vp; out vec3 wp;
void main(){wp=pos; gl_Position=vp*vec4(pos,1.);}
"""

WATER_FRAG = "#version 330\n#define NR %d\n#define NP %d\n" % (NR, NP) + WORLD + """
in vec3 wp; out vec4 color;
uniform vec3 eye, deepCol, heartColL, heartColR; uniform mat4 vp;
uniform sampler2D reflTex, rippleTex, heartTex, landTex, dayMap;
uniform float rain, chop, pxAngle, mirrorAmt, heartsGain, earthGain, splash, moonVeil;
uniform vec4 ringA[NR], ringB[NR], ringC[NR], poolA[NP], poolB[NP], heartRect, earthBall;

// one of the story's rings: a short train of ripples travelling out, and the light that rides its crests
void ring(vec2 p,vec4 A,vec4 B,vec4 Cc,inout vec2 slope,inout vec3 light){
 float age=t-A.z; if(age<=0.||age>=Cc.y) return;
 vec2 dv=p-A.xy; float d=length(dv); float R=A.w*age, lam=Cc.x; float x=d-R;
 if(x>lam*1.2||x<-lam*(Cc.z+1.5)) return;
 float env=smoothstep(lam*1.2,0.,x)*smoothstep(-lam*(Cc.z+1.5),-lam*.5,x);
 float fade=smoothstep(0.,.3,age)*(1.-smoothstep(.5,1.,age/Cc.y))/(1.+R*.22);
 float ph=6.2832*x/lam;
 slope+=dv/max(d,1e-3)*cos(ph)*env*fade*B.w;
 light+=B.rgb*pow(.5+.5*sin(ph),4.)*env*fade*.6;
}
// the rain's own rings: every cell of the water takes a drop on its own clock
void rainRings(vec2 p,float cell,float lam,float life,float speed,float amp,float dens,inout vec2 slope,inout float glint){
 vec2 ic=floor(p/cell);
 for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){
  vec2 c=ic+vec2(i,j);
  float h=hash2(c*1.37+cell);
  float period=life*(1.5+2.2*h);
  float ph=t/period+h*17.; float k=floor(ph); float age=(ph-k)*period;
  if(age>life) continue;
  float on=smoothstep(dens,dens-.07,hash2(c+k*7.31+3.1));
  if(on<=0.) continue;
  vec2 o=(c+.15+.7*vec2(hash2(c+k*3.7),hash2(c*1.9+k*5.3)))*cell;
  vec2 dv=p-o; float d=length(dv); float x=d-speed*age;
  glint+=on*exp(-d*d/(lam*lam*.35))*exp(-age*9.);
  if(x>lam||x<-lam*3.5) continue;
  float env=smoothstep(lam,0.,x)*smoothstep(-lam*3.5,-lam,x);
  float fade=1.-age/life; fade*=fade;
  slope+=dv/max(d,1e-3)*cos(6.2832*x/lam)*env*fade*amp*on;
 }
}
// the Earth under the water, with its rim of light
vec4 earth(vec3 o,vec3 r){
 vec3 q=o-earthBall.xyz; float Rr=earthBall.w; float b=dot(q,r); float h=b*b-dot(q,q)+Rr*Rr;
 float miss=sqrt(max(dot(q,q)-b*b,0.));
 vec3 rimCol=vec3(.50,.74,1.)+vec3(.5,.3,.12);
 if(h<0.){float halo=exp(-max(miss-Rr,0.)/(Rr*.045)); return vec4(rimCol*1.15,halo);}
 vec3 n=(q+r*(-b-sqrt(h)))/Rr;
 const float ca=.985, sa=.174;                         // the axis leans a little toward the lens, so the north is at the top
 vec3 m=vec3(n.x,n.y*ca+n.z*sa,-n.y*sa+n.z*ca);
 float lon=atan(m.x,m.z)-4.085+t*.012;
 vec2 e=vec2(lon/6.2832+.5,.5-asin(clamp(m.y,-1.,1.))/3.14159);
 float land=textureLod(landTex,e,0.).r;
 float sunl=smoothstep(-.25,.7,dot(n,normalize(vec3(-.45,.8,.42))));
 vec3 surface=pow(texture(dayMap,e).rgb,vec3(1.8));
 vec3 col=mix(vec3(.006,.043,.12),surface,.33+.64*land)*(.19+1.14*sunl);
 float cl=texture(cloudTex,e*vec2(4.,2.)+vec2(t*.0015,0.)).r*texture(cloudTex,e*vec2(9.,4.5)+.3).g;
 col=mix(col,vec3(.80,.82,.86)*(.14+.9*sunl),smoothstep(.24,.52,cl)*.8);
 float fres=pow(1.-max(dot(n,-r),0.),3.);
 col+=rimCol*fres*(.30+.9*sunl)*.9;
 return vec4(col*1.05,1.);
}
void main(){
 vec3 toEye=eye-wp; float dist=length(toEye); vec3 V=toEye/dist; vec2 p=wp.xz;
 float foot=dist*dist/max(eye.y,.4)*pxAngle;            // the water one pixel covers along the view
 vec2 slope=vec2(0.); vec3 crest=vec3(0.); float glint=0.;
 vec2 w1=vec2(t*.05,t*.03), w2=vec2(-t*.07,t*.045);
 vec2 pa=vec2(p.x*.8+p.y*.6,-p.x*.6+p.y*.8), pb=vec2(p.x*.28-p.y*.96,p.x*.96+p.y*.28);
 float f1=1.-smoothstep(.12,.45,foot/7.3), f2=1.-smoothstep(.12,.45,foot/2.3), f3=1.-smoothstep(.12,.45,foot/.61), f4=1.-smoothstep(.12,.45,foot/.17);
 float wake=dot(p,vec2(.39,.92))*.69-t*.51;
 float swell=(sin(wake+1.6*sin(p.x*.064))* .026 + sin(p.y*1.25+p.x*.43-t*.81)*.009)*(.39+.61*chop);
 slope+=vec2(.39,.92)*swell*f1;
 if(f1>0.) slope+=(textureLod(rippleTex,p/7.3+w1*.3,1.).rg-.5)*.030*(.35+.65*chop)*f1;
 if(f2>0.) slope+=(textureLod(rippleTex,pa/2.3+w1,1.).ba-.5)*.055*chop*f2;
 if(f3>0.) slope+=(textureLod(rippleTex,pb/.61+w2,1.).rg-.5)*.050*chop*f3;
 if(f4>0.) slope+=(textureLod(rippleTex,pa/.17-w2*1.7,0.).ba-.5)*.035*chop*f4;
 float vs=1.-smoothstep(.25,.7,foot/.07), vb=1.-smoothstep(.25,.7,foot/.18);
 if(rain>.004){
  if(vs>0.) rainRings(p,1.0,.07,1.5,.42,.30*vs,rain*.85,slope,glint);
  if(vb>0.) rainRings(p,3.3,.18,3.2,.66,.26*vb,rain*.55,slope,glint);
 }
 for(int i=0;i<NR;i++) ring(p,ringA[i],ringB[i],ringC[i],slope,crest);
 vec3 n=normalize(vec3(-slope.x,1.,-slope.y));
 float sig2=.00010+chop*chop*(.0006+.0011*(1.-f2)+.0010*(1.-f3)+.0006*(1.-f4))+rain*.0022*(1.-.7*vs);
 vec3 I=-V; vec3 R=reflect(I,n); if(R.y<.015){R.y=.015; R=normalize(R);}
 float nv=max(dot(n,V),0.);
 float F=mirrorAmt+(1.-mirrorAmt)*pow(1.-nv,4.);
 // what the water mirrors: the sky itself, and through the floor mirror the hills, reeds, rain and emblem
 vec3 skyR=sky(R,0.);
 skyR=mix(fogCol(R),skyR,exp(-fogTau(0.,R,5000.)));
 vec3 Rm=vec3(R.x,-R.y,R.z); vec4 cp=vp*vec4(wp+Rm*60.,1.); vec2 uvr=cp.xy/max(cp.w,1e-3)*.5+.5;
 // In the lee of the slate ledge the water is sheltered. The shallow ripples
 // stretch the two figures' reflections without blurring away the offered hand.
 vec2 lee=(p-vec2(-16.27,-57.6))/vec2(2.25,3.8);
 float sheltered=exp(-dot(lee,lee));
 vec4 floorClip=vp*vec4(wp,1.);
 vec2 floorUV=floorClip.xy/max(floorClip.w,.001)*.5+.5;
 float mip=clamp(.5+3.4*sqrt(chop)+.5*log2(1.+sqrt(sig2)*60.),0.,5.);
 vec4 tx=textureLod(reflTex,mix(uvr,floorUV,sheltered*.82),mix(mip,.8,sheltered));
 if(any(isnan(tx))||any(isinf(tx))) tx=vec4(0.,0.,0.,1e4);
 float open=smoothstep(300.,9800.,tx.a);
 vec3 fieldLight=reflectedSky(R,.12+.38*chop);
 vec3 refl=tx.rgb+skyR*open;
 refl+=open*fieldLight*mix(vec3(.012,.028,.055),vec3(.082,.069,.047),dawn)*(.56+.44*pow(1.-nv,3.));
 // glitter: the moon's and then the sun's light on every small facet that is turned the right way
 vec3 Hm=normalize(V+MOON); float nh=max(dot(n,Hm),1e-3); float tan2=(1.-nh*nh)/(nh*nh);
 float D=exp(-tan2/sig2)/(3.14159*sig2*nh*nh*nh*nh);
 refl+=open*moonCol*moonGain*moonVeil*min(D*.0035/max(nv,.06),14.);
 if(sunGain>.003){
  vec3 Hs=normalize(V+SUN); nh=max(dot(n,Hs),1e-3); tan2=(1.-nh*nh)/(nh*nh);
  D=exp(-tan2/sig2)/(3.14159*sig2*nh*nh*nh*nh);
  refl+=open*sunCol*sunGain*min(D*.0025/max(nv,.06),10.);
 }
 F=mix(F,.69,sheltered*(1.-open)*.84);
 vec3 body=deepCol*(.6+.4*nv);
 float reply=smoothstep(40.,48.,t)*(1.-smoothstep(74.,99.,t));
 body+=vec3(.11,.064,.024)*sheltered*(.14+.86*reply);
 // warm light in the water: a web of light over each warm place, its colour toward the rim
 float ca=texture(rippleTex,p/2.6+vec2(t*.021,-t*.017)).r, cb=texture(rippleTex,p/1.1-vec2(t*.03,t*.012)).g;
 float web=pow(1.-abs(ca+cb-1.),11.);
 float tributary=1.-smoothstep(.028,.119,abs(ca-cb+sin(.38*p.x+.19*p.y-t*.26)*.12));
 web=web*.65+.55*tributary;
 vec3 warm=vec3(0.);
 for(int i=0;i<NP;i++){
  float g=poolA[i].w; if(g<=.001) continue;
  float d=distance(p,poolA[i].xy), r=poolA[i].z; float x=d/r;
  float glow=exp(-x*x*2.4)+.30*exp(-x*2.0)+.9*exp(-x*x*30.);
  float halo=exp(-pow((d-r)/(.30*r+.6),2.));
  vec3 tint=mix(vec3(1.,.60,.26),poolB[i].rgb,.5*smoothstep(.25,.95,x));
  warm+=g*(tint*glow*(.62+.75*web)+poolB[i].rgb*halo*.16*(.7+.6*web));
 }
 warm+=crest;
 float tilt=length(slope);
 warm*=.8+.5*dot(slope/max(tilt,1e-4),V.xz)*min(tilt*8.,1.);
 // the hearts on the water, and the Earth seen through them
 if(heartsGain>.003||earthGain>.003){
  vec2 l=(p-heartRect.xy)/heartRect.z; l.y=-l.y;
  vec4 hm=texture(heartTex,l/vec2(1.7,1.2)+.5); float m=max(hm.r,hm.g);
  if(m>.002||hm.a>.002){
   vec3 hc=(heartColL*hm.r+heartColR*hm.g)/max(hm.r+hm.g,1e-3);
   float edge=4.*m*(1.-m);
   float wavesH=pow(.5+.5*cos(hm.b*26.-t*1.3),2.);
   float deepIn=hm.b*hm.b;
   vec3 heart=.44*heartsGain*mix(hc,vec3(1.,.78,.48),.45*deepIn)*(m*(.08+.62*deepIn)*(.70+.45*wavesH+1.1*web)+edge*.30);
   float window=max(m,hm.a)*earthGain;
   if(window>.003){
    vec3 Ir=normalize(I+vec3(slope.x,0.,slope.y)*.35);
    vec4 e=earth(wp,Ir);
    body=mix(body,e.rgb,e.a*window); F*=1.-.88*e.a*window; heart*=1.-.92*e.a*window;
   }
   warm+=heart;
  }
 }
 vec3 c=mix(body,refl,F)+warm;
 c+=(moonCol*moonGain*.8+skyLow*2.+warm*.6)*min(glint,1.5)*splash;
 c=fogged(c,eye.y,I,dist);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

HILL_VERT = """#version 330
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float mirror; out vec3 wp, wn;
void main(){wp=pos; wn=nrm; gl_Position=vp*vec4(pos.x,pos.y*mirror,pos.z,1.);}
"""
HILL_FRAG = "#version 330\n" + WORLD + """
in vec3 wp, wn; out vec4 color; uniform vec3 realEye;
void main(){
 vec3 toE=realEye-wp; float dist=length(toE); vec3 V=toE/dist; vec3 n=normalize(wn);
 float fissure=texture(cloudTex,wp.xz/66.+wp.y*.007).g;
 float forest=texture(cloudTex,wp.xz/175.).r;
 float flank=max(0.,1.-n.y);
 float stone=smoothstep(.12,.53,flank+fissure*.23);
 vec3 alb=mix(vec3(.032,.084,.080)*(.54+.85*forest),vec3(.18,.195,.22)*(.54+.83*fissure),stone);
 float snow=smoothstep(105.,175.,wp.y+31.*(fissure-.5))*smoothstep(.45,.85,n.y);
 alb=mix(alb,vec3(.33,.43,.50),snow*.60);
 vec3 c=alb*(skyTop*1.05+shadeCol*.75+moonCol*moonGain*max(dot(n,MOON),0.)*.98+
             sunCol*(sunGain*(.23+2.2*max(dot(n,SUN),0.)) + dawn*.13));
 c=mix(fogCol(-V)*.70,c,exp(-fogTau(realEye.y,-V,dist)*.39));
 color=vec4(c,dist);
}
"""

REED_VERT = """#version 330
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
in vec4 ra;   // foot x, foot z, height, heading
in vec4 rb;   // lean, bend, sway phase, width
uniform mat4 vp; uniform float mirror, t, windAmp;
out vec3 wp, wn; out float along, part, seed;
vec3 stalk(float u){
 vec2 dir=vec2(cos(ra.w),sin(ra.w));
 float sway=(sin(t*.9+rb.z)*.6+sin(t*2.1+rb.z*1.7)*.3+sin(t*5.3+rb.z*3.1)*.1)*windAmp;
 float off=(rb.x*u+rb.y*u*u+sway*u*u*.10)*ra.z;
 vec2 sw=vec2(-dir.y,dir.x)*sway*u*u*.05*ra.z;
 return vec3(ra.x+dir.x*off+sw.x,u*ra.z*(1.-.18*abs(rb.y)*u),ra.y+dir.y*off+sw.y);
}
void main(){
 vec2 dir=vec2(cos(ra.w),sin(ra.w)); vec2 side=vec2(-dir.y,dir.x);
 vec3 p; vec3 n;
 if(mat<.5){float u=pos.y; p=stalk(u)+vec3(side.x,0.,side.y)*pos.x*rb.w*(1.-.9*u*u*u);
  n=normalize(vec3(dir.x,.25,dir.y)+vec3(side.x,0.,side.y)*pos.x*1.2); along=u;}
 else{vec3 c=stalk(.84); vec3 ax=normalize(stalk(.90)-c);       // the seed head sits on its stalk
  p=c+vec3(pos.x,0.,pos.z)+ax*pos.y; n=nrm; along=.9;}
 part=mat; seed=rb.z; wp=p; wn=n;
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""
REED_FRAG = "#version 330\n#define NP %d\n" % NP + WORLD + """
in vec3 wp, wn; in float along, part, seed; out vec4 color;
uniform vec3 realEye; uniform vec4 poolA[NP], poolB[NP];
void main(){
 vec3 toE=realEye-wp; float dist=length(toE); vec3 V=toE/dist; vec3 n=normalize(wn); if(dot(n,V)<0.) n=-n;
 vec3 alb=part<.5?mix(vec3(.045,.075,.04),vec3(.26,.22,.11),clamp(smoothstep(.35,1.,along)+.25*sin(seed*7.),0.,1.)):vec3(.17,.09,.05);
 float thin=part<.5?1.:.2;
 vec3 light=skyTop*1.4+shadeCol*.9+moonCol*moonGain*(max(dot(n,MOON),0.)*.6+pow(max(dot(-V,MOON),0.),3.)*.9*thin)
  +sunCol*sunGain*(max(dot(n,SUN),0.)*.8+pow(max(dot(-V,SUN),0.),3.)*1.4*thin)+sunCol*dawn*.35;
 for(int i=0;i<NP;i++){
  float g=poolA[i].w; if(g<=.001) continue;
  vec2 dv=poolA[i].xy-wp.xz; float r=poolA[i].z; float d2=dot(dv,dv)+wp.y*wp.y;
  light+=mix(vec3(1.,.55,.2),poolB[i].rgb,.4)*g*2.2*r*r/(r*r+d2)*(.45+.55*max(dot(n,normalize(vec3(dv.x,-wp.y,dv.y))),0.));
 }
 vec3 c=alb*light*(.5+.5*smoothstep(0.,.5,wp.y));
 c=fogged(c,realEye.y,-V,dist);
 color=vec4(c,dist);
}
"""

RAIN_VERT = "#version 330\n#define NP %d\n" % NP + """
in vec4 seed;
uniform mat4 vp; uniform vec3 realEye, MOON, moonCol, shadeCol, skyTop, sunCol;
uniform float t, rain, mirror, pxScale, focus, blurPx, moonGain, dawn, rainGain;
uniform vec4 poolA[NP], poolB[NP];
out vec2 q; out vec3 col;
const vec3 BOX=vec3(46.,26.,46.);
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID];
 float id=seed.w; float v=7.+3.5*fract(id*7.13);
 vec3 fall=vec3(.9+.5*fract(id*1.93),-v,.35);
 vec3 p=seed.xyz*BOX+fall*t;
 p=realEye+mod(p-realEye+BOX*.5,BOX)-BOX*.5;                // the rain travels with the lens
 vec3 rel=p-realEye; float dist=length(rel);
 float on=smoothstep(0.,.06,rain-fract(id*3.71));
 float fade=on*smoothstep(1.8,4.,dist)*(1.-smoothstep(17.,22.5,length(rel.xz)))*(1.-smoothstep(10.,12.8,abs(rel.y)))*step(.05,p.y);
 vec3 dir=normalize(fall); float len=v*(.045+.06*fract(id*5.17));
 vec3 side=normalize(cross(dir,rel));
 float coc=abs(dist-focus)/max(dist,.05)*blurPx;
 float truePx=.0026/dist*pxScale; float px=max(truePx+coc*.6,1.5);
 float hw=px*dist/pxScale*.5;
 vec3 P=p+dir*len*.5*q.y+side*hw*q.x;
 vec3 vd=rel/dist;
 vec3 L=shadeCol*1.1+skyTop+moonCol*moonGain*(.06+1.6*pow(max(dot(vd,MOON),0.),5.))+sunCol*dawn*.5;
 for(int i=0;i<NP;i++){
  float g=poolA[i].w; if(g<=.001) continue;
  vec2 dv=poolA[i].xy-p.xz; float r=poolA[i].z;
  L+=mix(vec3(1.,.55,.2),poolB[i].rgb,.4)*g*2.5*r*r/(r*r+dot(dv,dv)+p.y*p.y);
 }
 col=L*fade*(truePx/px)*rainGain;
 gl_Position=vp*vec4(P.x,P.y*mirror,P.z,1.);
}
"""
RAIN_FRAG = """#version 330
in vec2 q; in vec3 col; out vec4 color;
void main(){color=vec4(col*(1.-q.x*q.x)*(1.-q.y*q.y*q.y*q.y),0.);}
"""

# glitter that rides the crests of each warm place's rings
SPARK_VERT = "#version 330\n#define NP %d\n" % NP + """
in vec4 sa;   // which warm place, its offset from the middle (metres), a random number
uniform mat4 vp; uniform vec3 realEye; uniform float t, mirror, pxScale, sparkGain;
uniform vec4 poolA[NP], poolB[NP];
out vec3 col;
void main(){
 int i=int(sa.x+.5); vec4 A=poolA[i]; float d=length(sa.yz);
 vec3 p=vec3(A.x+sa.y,.02,A.y+sa.z);
 float inside=1.-smoothstep(A.z*.85,A.z*1.12,d);
 float wave=pow(.5+.5*sin(6.2832*(d/2.2-(t-poolB[i].w)/3.08)),8.);
 float tw=pow(.5+.5*sin(t*(2.+5.*fract(sa.w*7.7))+sa.w*90.),4.);
 float k=A.w*inside*(wave*1.7+.10)*tw;
 float dist=length(p-realEye); float px=(.03+.05*fract(sa.w*3.3))/dist*pxScale;
 gl_PointSize=clamp(px,1.5,7.); k*=min(px*px/2.2,1.);
 col=mix(poolB[i].rgb,vec3(1.,.85,.6),.5)*k*sparkGain;
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""
POINT_FRAG = """#version 330
in vec3 col; out vec4 color;
void main(){vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 color=vec4(col*exp(-r2*3.)*(1.-smoothstep(.7,1.,r2)),0.);}
"""

# the hearts of light on the water, which stand up and become the emblem
EMBLEM_VERT = """#version 330
in vec4 ea;   // its place in the emblem (x, y, bulge), when it sets off
in vec4 eb;   // its colour in the emblem, its part
uniform mat4 vp; uniform vec3 realEye, centre;
uniform float t, mirror, pxScale, liftT, liftDur, liftSpread, flatSize, upSize, upHeight, heartsGain, emblemFade, emblemGain, earthGain;
out vec3 col;
void main(){
 float s=smoothstep(0.,1.,(t-liftT-ea.w*liftSpread)/liftDur);
 float ang=s*1.5708; float sc=mix(flatSize,upSize,s);
 float sd=fract(ea.w*91.7+eb.a*.37);
 vec3 p=centre+vec3(ea.x*sc,ea.y*sc*sin(ang)+upHeight*s+.03,-ea.y*sc*cos(ang)+ea.z*upSize*s);
 p+=vec3(sin(sd*40.),.6+.4*sin(sd*23.),cos(sd*31.))*sin(3.14159*s)*2.4;
 float heart=step(eb.a,1.5);
 float tw=pow(.5+.5*sin(t*(1.5+4.*sd)+sd*90.),6.);
 float k0=.12*heartsGain*heart*(.04+1.1*tw)*(1.-earthGain*(1.-smoothstep(.29,.33,distance(ea.xy,vec2(-.015,.162)))));   // none over the Earth
 float k=mix(k0,emblemGain,smoothstep(0.,.45,s))*emblemFade;
 float dist=length(p-realEye); float px=mix(.11,.17,s)/dist*pxScale;
 gl_PointSize=clamp(px,1.4,9.); k*=min(px*px/2.,1.);
 col=mix(eb.rgb,eb.rgb*vec3(1.,.93,.82),step(.95,min(eb.r,min(eb.g,eb.b))))*k;
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""

AIR_FRAG = "#version 330\n#define NP %d\n" % NP + WORLD + """
// Light in the mist: the glow over each warm place and over the hearts, and banks of mist that drift.
in vec2 uv; out vec4 o; uniform sampler2D src, heartTex;
uniform vec3 eye, fw, rt, up, heartColL, heartColR; uniform float tanfov, aspect, seedf, heartsGain, mistGain, glowGain, earthGain;
uniform vec4 poolA[NP], poolB[NP], heartRect;
void main(){
 vec2 q=uv*2.-1.; vec3 ray=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov);
 float far=min(texture(src,uv).a,240.);
 float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+seedf*.61803);
 const int N=7; float ds=far/float(N); vec3 S=vec3(0.);
 vec3 amb=mix(skyLow,shadeCol,.3)*1.3+moonCol*moonGain*(.03+.30*pow(max(dot(ray,MOON),0.),6.))+sunCol*dawn*(.05+.3*pow(max(dot(ray,SUN),0.),4.));
 for(int i=0;i<N;i++){
  vec3 p=eye+ray*(float(i)+j)*ds; if(p.y<0.) break;
  float w=texture(cloudTex,p.xz*.0045+vec2(t*.0021,t*.0011)).r*texture(cloudTex,p.xz*.017-vec2(t*.003,0.)).g;
  float bank=mistGain*exp(-p.y/4.5)*smoothstep(.16,.46,w)*exp(-(float(i)+j)*ds/170.);
  float thin=haze*exp(-p.y/16.)+bank*.004;
  vec3 L=vec3(0.);
  for(int k=0;k<NP;k++){
   float g=poolA[k].w; if(g<=.001) continue;
   vec2 dv=p.xz-poolA[k].xy; float r=poolA[k].z;
   float q2=(dot(dv,dv)+p.y*p.y*3.)/(r*r); L+=mix(vec3(1.,.5,.18),poolB[k].rgb,.45)*g/(1.+q2*q2);
  }
  if(heartsGain>.003){
   vec2 l=(p.xz-heartRect.xy)/heartRect.z; l.y=-l.y;
   vec4 hm=texture(heartTex,l/vec2(1.7,1.2)+.5);
   L+=heartsGain*(heartColL*hm.r+heartColR*hm.g)*.55*exp(-p.y/12.)*(1.-.92*hm.a*earthGain);   // the air over the Earth stays clear
  }
  S+=ds*((thin+bank*.012)*L*glowGain+bank*.004*amb);
 }
 o=vec4(S,0.);
}
"""

# ------------------------------------------------------------------ the scene

class Lake:
    mirrored = True
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx; self.w = cfg["world"]
        self.track = kit.Track(cfg["camera"]); self.look = kit.Track(cfg["look"])
        n2 = np.stack([kit.fractal_noise((512, 512), 2.4, 5), kit.fractal_noise((512, 512), 1.9, 6)], axis=-1)
        self.n2 = n2
        self.cloud = C.texture((512, 512), 2, n2.astype("f2").tobytes(), dtype="f2")
        self.cloud.filter = (gl.LINEAR, gl.LINEAR)
        r4 = np.stack([kit.fractal_noise((256, 256), 1.5, 11 + i) for i in range(4)], axis=-1)
        self.ripple = C.texture((256, 256), 4, r4.astype("f2").tobytes(), dtype="f2")
        self.ripple.build_mipmaps(); self.ripple.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        land = Image.open(ROOT / "assets" / "p3d" / "brand" / "land_2048.png").convert("L").resize((1024, 512), Image.LANCZOS)
        self.land = C.texture((1024, 512), 1, np.asarray(land, "u1").tobytes())
        self.land.filter = (gl.LINEAR, gl.LINEAR); self.land.repeat_y = False
        with Image.open(ROOT / "assets/earth/day_8192.jpg") as earth:
            day = earth.resize((2048,1024),Image.Resampling.LANCZOS).convert("RGB")
        self.day = C.texture(day.size,3,day.tobytes())
        self.day.build_mipmaps()
        self.day.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.day.repeat_y = False
        self.build_emblem(C)
        self.p_sky = stage.screen(SKY_FRAG); self.p_air = stage.screen(AIR_FRAG)
        self.p_water = C.program(vertex_shader=WATER_VERT, fragment_shader=WATER_FRAG)
        self.p_hill = C.program(vertex_shader=HILL_VERT, fragment_shader=HILL_FRAG)
        self.p_reed = C.program(vertex_shader=REED_VERT, fragment_shader=REED_FRAG)
        self.p_rain = C.program(vertex_shader=RAIN_VERT, fragment_shader=RAIN_FRAG)
        self.p_spark = C.program(vertex_shader=SPARK_VERT, fragment_shader=POINT_FRAG)
        g = np.sinh(np.linspace(-5.0, 5.0, 72)) / math.sinh(5.0) * 6000.0
        X, Z = np.meshgrid(g, g - 60.0, indexing="ij")
        self.water = stage.mesh(self.p_water, kit.sheet(np.stack([X, 0 * X, Z], axis=-1)))
        self.hills = stage.mesh(self.p_hill, self.build_hills())
        self.build_reeds(stage)
        rng = np.random.default_rng(21); nr = self.w["rain_count"]
        drops = np.concatenate([rng.random((nr, 3)), rng.uniform(0, 1000, (nr, 1))], axis=1)
        self.rain = C.vertex_array(self.p_rain, [(C.buffer(drops.astype("f4").tobytes()), "4f/i", "seed")], skip_errors=True)
        self.n_rain = nr
        # the warm places, the rings and the glitter that rides them
        self.pools = cfg["pools"]; self.rings = sorted(cfg["rings"], key=lambda r: r["t"])
        self.ring_t = np.array([r["t"] for r in self.rings]); self.ring_end = np.array([r["t"] + r["life"] for r in self.rings])
        cols = {n.lower(): rgb(h) for n, h in zip(NAMES, NINE)}
        self.pool_rgb = [cols[p["colour"]] / max(cols[p["colour"]].max(), 1e-3) * 0.9 + 0.06 for p in self.pools]
        sp = []
        for i, p in enumerate(self.pools):
            m = self.w["sparks_each"]; big = max(k[1] for k in p["grow"])
            rad = big * rng.random(m) ** 0.62; a = rng.uniform(0, 6.283, m)
            sp.append(np.stack([np.full(m, float(i)), rad * np.cos(a), rad * np.sin(a), rng.random(m)], axis=1))
        sp = np.concatenate(sp)
        self.sparks = C.vertex_array(self.p_spark, [(C.buffer(sp.astype("f4").tobytes()), "4f", "sa")], skip_errors=True)
        self.n_sparks = len(sp)
        self.headland = Headland(stage)
        self.shore = Shore(stage)
        self.flight=Flight(stage)
        self.inscriptions = lake_light.Inscriptions(stage,cfg,self.pool_rgb)
        self.p_crest = C.program(vertex_shader=lake_light.CREST_VERT, fragment_shader=lake_light.CREST_FRAG)
        u, v = np.meshgrid(np.linspace(0,1,194), np.linspace(0,1,136), indexing="ij")
        self.crest = stage.mesh(self.p_crest,kit.sheet(np.stack([u,0*u,v],-1),uv=np.stack([u,v],-1)))
        self.p_card = stage.screen(lake_light.CARD_FRAG)
        self.setup_words(stage)
        print(f"lake: {self.n_blades} reed blades, {self.n_heads} seed heads, {nr} rain streaks, {self.n_emblem} emblem lights, "
              f"{len(self.rings)} rings, {len(self.pools)} warm places", flush=True)

    # ---- the emblem: its points for the lights, and its two hearts as a map on the water
    def build_emblem(self, C):
        from p3d import brand
        sh = self.cfg["shapes"]
        pts = brand.logo_points(n=60000, seed=7)
        x, y, z, part = (np.asarray(pts[k], float) for k in ("x", "y", "z", "part"))
        col = np.asarray(pts["rgb"], float)
        if col.max() > 1.5: col = col / 255.0
        rng = np.random.default_rng(31)
        keep = rng.random(len(x)) < np.clip(np.asarray(pts["weight"], float) * 1.4, 0.25, 1.0)
        order = 0.55 * (y - y.min()) / np.ptp(y) + 0.45 * rng.random(len(x))        # the tops of the hearts lift last
        cell = float(np.asarray(pts.get("cell", 0.004)).mean())                      # off the lattice, so the lights do not stand in rows
        ea = np.stack([x + rng.normal(0, cell * 0.6, len(x)), y + rng.normal(0, cell * 0.6, len(x)), z, order], axis=1)[keep]; eb = np.concatenate([col ** 2.2, part[:, None]], axis=1)[keep]
        data = np.concatenate([ea, eb], axis=1).astype("f4")
        self.emblem_pts = C.vertex_array(self.p_emblem_prog(C), [(C.buffer(data.tobytes()), "4f 4f", "ea", "eb")], skip_errors=True)
        self.n_emblem = len(data)
        # the map: red the left heart, green the right, blue a wide soft copy (for rings that follow the outline), alpha the globe
        W, H = 408, 288
        def cover(mask):
            hgram, _, _ = np.histogram2d(y[mask], x[mask], bins=(H, W), range=((-0.6, 0.6), (-0.85, 0.85)))
            return np.clip(blur(hgram, 1.2) / 1.6, 0, 1)
        def blur(a, s):
            r = int(s * 3) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
            a = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, a)
            return np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, a)
        hl, hr, gl_ = cover(part == 1), cover(part == 0), cover((part == 3) | (part == 2))
        solid = lambda m: np.clip(blur((m > 0.25).astype(float), 3.2) * 1.0, 0, 1)
        hl, hr, gl_ = solid(hl), solid(hr), solid(gl_)
        wide = blur(np.maximum(hl, hr), 16.0)
        self.heart_map = np.stack([hl, hr, wide, gl_], axis=-1)
        self.heart_tex = C.texture((W, H), 4, self.heart_map.astype("f2").tobytes(), dtype="f2")
        self.heart_tex.filter = (gl.LINEAR, gl.LINEAR); self.heart_tex.repeat_x = self.heart_tex.repeat_y = False
        self.sh = sh

    def p_emblem_prog(self, C):
        if not hasattr(self, "_pe"):
            self._pe = C.program(vertex_shader=EMBLEM_VERT, fragment_shader=POINT_FRAG)
        return self._pe

    def in_hearts(self, x, z):
        """How far inside the hearts' wide map a place on the water is (0 well outside)."""
        sh = self.sh; lx = (np.asarray(x) - sh["flat_centre"][0]) / sh["flat_size"]; ly = -(np.asarray(z) - sh["flat_centre"][1]) / sh["flat_size"]
        H, W = self.heart_map.shape[:2]
        i = np.clip(((lx / 1.7 + 0.5) * W).astype(int), 0, W - 1); j = np.clip(((ly / 1.2 + 0.5) * H).astype(int), 0, H - 1)
        inside = (np.abs(lx) < 0.85) & (np.abs(ly) < 0.6)
        return np.where(inside, self.heart_map[j, i, 2], 0.0)

    def noise_at(self, x, z, scale, ch=0):
        u = (np.asarray(x) / scale % 1.0) * 512; v = (np.asarray(z) / scale % 1.0) * 512
        return self.n2[v.astype(int) % 512, u.astype(int) % 512, ch]

    def build_hills(self):
        """The far shore: a ring of wooded hills round the lake, lower where the dawn will come."""
        w = self.w; cx, cz = w["lake_centre"]
        ang = np.linspace(0, 2 * np.pi, 641)
        rad = w["lake_radius"] + np.r_[np.linspace(0,210,24), np.linspace(225,750,38), np.linspace(775,1550,44)]
        A, R = np.meshgrid(ang, rad, indexing="ij")
        X = cx + R * np.sin(A); Z = cz - R * np.cos(A)
        rise = kit.smooth(0, 320, R - w["lake_radius"])
        az = (A - math.radians(w["sun_turn"]) + np.pi) % (2 * np.pi) - np.pi          # 0 toward the dawn
        saddle = 0.22 + 0.78 * (1 - np.exp(-(az / 0.42) ** 2))
        h = rise * saddle * (30 + 170 * self.noise_at(X, Z, 2600, 0) ** 1.4 + 55 * self.noise_at(X, Z, 700, 1) + 22 * self.noise_at(X, Z, 210, 0)) + rise * 4
        h += 3.0 * self.noise_at(X, Z, 140, 1) * kit.smooth(0, 40, R - w["lake_radius"])
        # A near wooded headland, a broken middle escarpment and a higher glacial
        # watershed. Their different slopes separate by both light and aerial depth.
        shore = R-w["lake_radius"]
        near = np.exp(-((shore-57-23*np.sin(5*A)) / 48)**2)
        middle = np.exp(-((shore-325-105*np.sin(3*A+.8))/150)**2)
        far = np.exp(-((shore-960-168*np.sin(2*A))/310)**2)
        ridge = np.abs(self.noise_at(X+Z*.2,Z,630)-.49)*2
        h = h*.62 + rise*(45*middle+far*(85+160*ridge))*(.25+.75*saddle)
        h += kit.smooth(0,40,shore)*near*(11+29*self.noise_at(X,Z,215,1))
        h[-1] = h[0]
        return kit.sheet(np.stack([X, h, Z], axis=-1), facing=(cx, 1e6, cz))

    def build_reeds(self, stage):
        w = self.w; rng = np.random.default_rng(w["seed"])
        ts = np.arange(0, self.cfg["output"]["seconds"] + 0.01, 0.5)
        path = np.array([self.track("pos", t) for t in ts]); low = path[path[:, 1] < 7.0][:, [0, 2]]
        early = np.array([self.track("pos", t) for t in np.arange(0, w["reeds_until"], 0.5)])[:, [0, 2]]
        centres = []
        tries = 0
        while len(centres) < w["clumps_near"] and tries < 20000:                     # beds along the opening glide
            tries += 1
            c = early[rng.integers(len(early))] + rng.normal(0, 9.0, 2)
            d = np.linalg.norm(low - c, axis=1).min()
            if 3.6 < d < 16 and self.in_hearts(c[0], c[1]) < 0.03:
                centres.append((c, rng.uniform(0.6, 1.5)))
        tries = 0
        while len(centres) < w["clumps_near"] + w["clumps_far"] and tries < 20000:   # and scattered over the lake
            tries += 1
            c = np.array([rng.uniform(-95, 95), rng.uniform(-190, 60)])
            if np.linalg.norm(low - c, axis=1).min() > 6.0 and self.in_hearts(c[0], c[1]) < 0.02:
                centres.append((c, rng.uniform(0.8, 2.4)))
        rows = []
        for c, size in centres:
            m = int(w["blades"] * size * rng.uniform(0.7, 1.3))
            a = rng.uniform(0, 6.283, m); r = np.abs(rng.normal(0, 0.55 * size, m))
            x = c[0] + r * np.cos(a); z = c[1] + r * np.sin(a) * 0.8
            tall = rng.uniform(1.25, 2.7, m) * (1.0 - 0.25 * r / (r.max() + 1e-3))
            head = rng.random(m) < w["head_share"]
            rows.append(np.stack([x, z, tall, rng.uniform(0, 6.283, m), rng.normal(0, 0.07, m), np.where(head, rng.uniform(0.0, 0.08, m), rng.uniform(0.05, 0.42, m)),
                                  rng.uniform(0, 6.283, m), np.where(head, 0.012, rng.uniform(0.022, 0.05, m)), head.astype(float)], axis=1))
        R = np.concatenate(rows)
        d = np.linalg.norm(low[None] - R[:, None, 0:2], axis=2).min(axis=1)
        R = R[(d > w["clear"]) & (self.in_hearts(R[:, 0], R[:, 1]) < 0.03)]
        u = np.linspace(0, 1, 9)
        blade = kit.sheet(np.stack([np.stack([np.full(9, -0.5), u, 0 * u], -1), np.stack([np.full(9, 0.5), u, 0 * u], -1)], axis=0), mat=0)
        b = np.linspace(0, 1, 9)
        prof = np.stack([0.014 * np.sin(np.pi * b) ** 0.45 + 0.002, -0.02 + 0.19 * b], axis=1)
        headm = kit.lathe([prof], 8, mat=1)
        self.blades = stage.mesh(self.p_reed, blade, (R[:, :8], "4f 4f", "ra", "rb")); self.n_blades = len(R)
        H = R[R[:, 8] > 0.5]
        self.heads = stage.mesh(self.p_reed, headm, (H[:, :8], "4f 4f", "ra", "rb")); self.n_heads = len(H)

    def setup_words(self, stage):
        from p3d import brand
        L = self.letters = lettering.Lettering(stage)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16)}
        for name, h in zip(NAMES, NINE):
            c = rgb(h); cols[name.lower()] = tuple(0.92 * c / c.max() * 0.85 + 0.12)
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.blocks = {}
        for spec in self.cfg.get("words", []):
            b = lettering.Block(L, spec, cols, {"emblem": logo})
            if "glint" in spec: b.spec["_glint"] = cols[spec["glint"]]
            self.blocks[spec["id"]] = b
        self.emblem = L.picture(logo, 1.0)

    # ---- every value the shaders need at a moment
    def pool_values(self, t, level, hearts):
        A = np.zeros((NP, 4), "f4"); B = np.zeros((NP, 4), "f4")
        for i, p in enumerate(self.pools[:NP]):
            g = kit.smooth(p["t"], p["t"] + p.get("takes", 3.0), t) * level * (1.0 - 0.9 * hearts)
            ks = p["grow"]
            r = float(kit._pchip([k[0] for k in ks], [k[1] for k in ks], t)[0])
            A[i] = (p["at"][0], p["at"][1], max(r, 0.05), g if t >= p["t"] else 0.0)
            B[i] = (*self.pool_rgb[i], p["t"])
        return A, B

    def ring_values(self, t, level):
        A = np.zeros((NR, 4), "f4"); B = np.zeros((NR, 4), "f4"); Cc = np.ones((NR, 4), "f4")
        live = np.nonzero((self.ring_t < t) & (self.ring_end > t))[0][-NR:]
        for j, i in enumerate(live):
            r = self.rings[i]
            A[j] = (r["at"][0], r["at"][1], r["t"], r["speed"])
            B[j] = (*(np.array(r.get("light", (0, 0, 0))) * level), r["amp"])
            Cc[j] = (r["lam"], r["life"], r.get("crests", 3.0), 0.0)
        return A, B, Cc

    @lru_cache(maxsize=3)
    def values(self, t):
        L, w, sh = self.look, self.w, self.sh
        el = math.radians(L("sun_height", t)); az = math.radians(w["sun_turn"])
        sun = (math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el))
        level, hearts = L("level", t), L("hearts", t)
        pA, pB = self.pool_values(t, level, hearts)
        rA, rB, rC = self.ring_values(t, level)
        fc = sh["flat_centre"]
        return {"t": t, "cover": L("cover", t), "moonGain": L("moon", t), "night": L("night", t), "dawn": L("dawn", t),
                "sunGain": L("sun", t), "haze": L("haze", t), "SUN": sun, "MOON": tuple(kit.unit(w["moon_toward"])),
                "moonCol": tuple(w["moon_colour"]), "sunCol": tuple(L("sun_colour", t)), "skyTop": tuple(L("sky_top", t)),
                "skyLow": tuple(L("sky_low", t)), "shadeCol": tuple(L("shade", t)), "deepCol": tuple(L("deep", t)),
                "moonVeil": math.exp(-2.2 * 0.4 * min(1.0, 1.2 * L("cover", t))), "rain": L("rain", t), "chop": L("chop", t), "mirrorAmt": L("mirror", t), "splash": w["splash"],
                "heartsGain": hearts * w["hearts_gain"], "earthGain": L("earth", t), "mistGain": L("mist", t), "glowGain": w["glow_in_mist"],
                "heartColL": tuple(w["heart_left"]), "heartColR": tuple(w["heart_right"]),
                "heartRect": (fc[0], fc[1], sh["flat_size"], 0.0), "earthBall": tuple(w["earth_ball"]),
                "poolA": pA, "poolB": pB, "ringA": rA, "ringB": rB, "ringC": rC,
                "windAmp": 0.35 + 0.65 * L("chop", t), "rainGain": w["rain_gain"], "sparkGain": w["spark_gain"],
                "liftT": sh["lift_at"], "liftDur": sh["lift_takes"], "liftSpread": sh["lift_spread"], "flatSize": sh["flat_size"],
                "upSize": sh["emblem_height"], "upHeight": sh["centre"][1], "centre": (fc[0], 0.0, fc[1]),
                "emblemFade": L("emblem", t), "emblemGain": w["emblem_gain"],
                "cloudTex": 2, "rippleTex": 3, "heartTex": 4, "landTex": 5, "dayMap": 7, "morningProbe": 8, "reflTex": 1}

    def lens(self, t, aspect, jitter):
        tr = self.track
        return kit.Lens(tr("pos", t), tr("look", t), tr("fov", t), tr("focus", t), tr("blur", t), aspect,
                        roll=tr("roll", t), near=0.12, far=7000.0, jitter=(0.,0.))

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens, mirror)
        self.cloud.use(2); self.ripple.use(3); self.heart_tex.use(4); self.land.use(5); self.day.use(7); self.headland.probe.use(8)
        px = stage.H / (2 * lens.tan)
        if mirror > 0:
            C.disable(gl.DEPTH_TEST)
            kit.put(self.p_sky[0], **v, **lv); self.p_sky[1].render(vertices=3)
            C.enable(gl.DEPTH_TEST)
            stage.mirror_tex.use(1)
            kit.put(self.p_water, pxAngle=1.0 / px, **v, **lv)
            self.water.render()
        for p in (self.p_hill, self.p_reed):
            kit.put(p, **v, **lv)
        self.hills.render()
        self.blades.render(instances=self.n_blades)
        if self.n_heads:
            self.heads.render(instances=self.n_heads)
        self.headland.draw(v,lv)
        v["sharedHeart"]=tuple(held_light(t))
        v["heartLamp"]=float(pearl(t))
        self.flight.draw(t,v,lv)
        self.shore.draw(t,v,lv)
        rise = kit.smooth(172.28,184.0,t)
        fade = 1.-kit.smooth(204.,209.,t)
        if rise*fade > .002:
            C.enable(gl.BLEND)
            C.blend_func = (gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
            C.fbo.depth_mask = False
            for i in (1,0):
                kit.put(self.p_crest,**v,**lv,crestIndex=float(i),rise=float(rise),fade=float(fade),
                        lift=float(kit.smooth(202.8,210.,t)))
                self.crest.render()
            C.fbo.depth_mask = True
            C.disable(gl.BLEND)
        self.inscriptions.draw(stage,lens,t,mirror,self.pools)
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = C.fbo; target.depth_mask = False
        C.enable(gl.PROGRAM_POINT_SIZE)
        if mirror > 0 and v["poolA"][:, 3].max() > 0.001:
            kit.put(self.p_spark, pxScale=px, **v, **lv)
            self.sparks.render(gl.POINTS, vertices=self.n_sparks)
        if (v["heartsGain"] > 0.003 or t >= v["liftT"]) and v["emblemFade"] > 0.003 and (mirror > 0 or t >= v["liftT"]):
            kit.put(self._pe, pxScale=px, **v, **lv)
            self.emblem_pts.render(gl.POINTS, vertices=self.n_emblem)
        if mirror > 0 and v["rain"] > 0.004:
            kit.put(self.p_rain, pxScale=px, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5, **v, **lv)
            self.rain.render(gl.TRIANGLES, vertices=6, instances=self.n_rain)
        target.depth_mask = True; C.disable(gl.BLEND)

    def air(self, stage, lens, t):
        v = self.values(t)
        self.cloud.use(2); self.heart_tex.use(4); stage.hdr.use(0)
        stage.run(self.p_air, stage.scratch_fbo, src=0, seedf=3.0, **v, **kit.lens_values(lens))
        stage.add_scratch()

    def over(self, stage, t):
        """The lettering and the emblem, laid sharp over the picture."""
        L = self.letters; L.exposure = self.track("exposure", t)
        sh = self.sh
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        card = kit.smooth(sh["card_at"],sh["card_at"]+sh["card_takes"],t)
        if card > 0:
            kit.put(self.p_card[0],opacity=float(card))
            self.p_card[1].render(vertices=3)
        if show > 0:
            # the emblem stands where the lights made it, then rises to its place on the end card
            lens = self.lens(t, L.aspect, (0, 0)); c = np.array(sh["centre"], float) - lens.pos
            z = c @ lens.f
            x = (0.5 + 0.5 * (c @ lens.r) / (z * lens.tan * lens.aspect)) * 1080 * L.aspect
            y = (0.5 - 0.5 * (c @ lens.u) / (z * lens.tan)) * 1080
            h = sh["emblem_height"] / (z * 2 * lens.tan) * 1080
            k = kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t)
            cx, cy, ch = sh["card"]
            x, y, h = x + (cx - x) * k, y + (cy - y) * k, h + (ch - h) * k
            w = h * self.emblem["w"]
            glow = 1.0 + sh.get("mark_glow", 0.4) * math.exp(-((t - sh["mark_at"] - sh["mark_takes"]) / 1.2) ** 2)
            L.put(self.emblem, x - w / 2, y - h / 2, colour=(glow, glow, glow), alpha=float(show), w=w, h=h)
        for b in self.blocks.values():
            b.draw(t, self.blocks)

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    kit.render("s04", Lake)
