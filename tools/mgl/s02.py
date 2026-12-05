"""The Rose (Song 2): a moonlit winter garden round a still pool, and one closed rosebud.

The bud stands on a small island in the pool, frost on its leaves, one outer petal creased.
With each phrase of the music a ring of its petals opens and warm light gathers inside it;
the crease catches a line of gold, as if mended. At the builds the camera pulls back and the
other roses of the garden open in answer, three of them in the colours of the song's
expressions. A coral silk ribbon writes a curve through the air. The last climax is blush
dawn with the rose fully open; then petals lift from the roses where they stand and become
the emblem as the day turns pastel.

Every petal is a real curled sheet. Its shape is worked out point by point from how far it
has opened (a function of the time alone): it wraps round the bud while closed, leans out
and rolls its lip back as it opens, with veins, a velvet sheen, light coming through it from
the heart of the rose and from the low sun, frost on its rim and beads of dew.
"""
import math
import sys
from pathlib import Path
import numpy as np
import moderngl as gl
import kit
import lettering
from s02_gift import FlowerGift
from s02_silk import Inscriptions
from s02_rosarium import structure
from stars import NINE, NAMES, rgb, RAYS_FRAG, SPARK_VERT, SPARK_FRAG, DUST_VERT, DUST_FRAG

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))

EXT = 72.0                         # the garden reaches this far each way from the rose
STEM, HIP, GROUND = 0, 1, 2
GOLDEN = 2.39996323

# ------------------------------------------------------------------ shader text

COMMON = kit.NOISE + """
uniform float t, mirror, moonGain, sunGain, haze, mist, night, dawn, frost, cloud;
uniform vec3 eye, MOON, moonCol, SUN, sunCol, skyTop, skyLow, hazeCol, ambCol;
uniform vec4 lights[4]; uniform vec3 lightCol[4];
uniform vec4 waves[4]; uniform vec4 waveCol[4];
// the hero rose's light and the three coloured roses: light that falls off with distance
vec3 pointLights(vec3 p,vec3 n,float wrap,int skip){
 vec3 s=vec3(0.);
 for(int i=0;i<4;i++){ if(i==skip) continue;
  vec3 L=lights[i].xyz-p; float d2=dot(L,L);
  float nl=max((dot(n,L)/sqrt(d2)+wrap)/(1.+wrap),0.);
  s+=lightCol[i]*nl/(1.+d2*lights[i].w);}
 return s;
}
// a ring of coloured light that rolls out over the garden from where a word lands
float waveAt(vec3 p,int i){
 float x=(t-waves[i].w-distance(p.xz,waves[i].xz)/max(waveCol[i].w,.01))/.6;
 return exp(-x*x)*step(-3.,x)*step(waves[i].w-.01,t);
}
vec3 fogged(vec3 c,vec3 p,float dist){
 float k=1.-exp(-dist*haze*(1.+mist*exp(-max(p.y,0.)*.55)));
 return mix(c,hazeCol,k);
}
// frost and dew glitter: each crystal flashes as the lens moves past it
float glint(vec2 cell,vec3 v,float keep){
 float h=hash2(cell); if(h<keep) return 0.;
 float ph=hash2(cell+7.7)*40.+dot(v,vec3(19.,11.,23.))*9.;
 return pow(.5+.5*sin(ph),14.)*(.4+.6*hash2(cell+3.1));
}
"""

SKY_FRAG = "#version 330\n" + COMMON + """
// The winter sky: never plain black. Stars in three sizes, the moon behind thin cloud, a line of misted
// trees and hedges, and at the end the blush of dawn.
in vec2 uv; out vec4 o; uniform float skyFocus; uniform vec3 fw, rt, up; uniform float tanfov, aspect;
void main(){
 vec2 q=uv*2.-1.;
 vec3 r=normalize(fw+rt*q.x*tanfov*aspect+up*q.y*tanfov); r.y*=mirror;
 float h=max(r.y,0.);
 vec3 c=mix(skyLow,skyTop,pow(h,.45));
 if(night>.003){
  vec3 gn=normalize(vec3(.30,.55,-.78)); float g=dot(r,gn); float band=exp(-g*g*10.);
  float neb=fbm2(vec2(atan(r.x,-r.z)*2.2,g*5.)+3.);
  c+=night*band*smoothstep(.25,.8,neb)*vec3(.018,.026,.07);
  for(int k=0;k<3;k++){
   float sc=k==0?70.:(k==1?150.:300.); vec3 p=r*sc; vec3 id=floor(p);
   float hsh=hash3(id+float(k)*7.3);
   if(hsh<.02+.04*band){
    vec3 f=fract(p)-.5-(vec3(hash3(id+1.1),hash3(id+2.3),hash3(id+3.7))-.5)*.5;
    float tw=.75+.25*sin(t*(1.+3.*hash3(id+5.))+hsh*900.);
    float sz=k==0?.085:(k==1?.11:.14);
    c+=night*mix(vec3(.75,.85,1.),vec3(1.,.88,.72),hash3(id+9.))*smoothstep(sz,0.,length(f))*tw*(k==0?3.2:(k==1?1.5:.7))*smoothstep(.0,.12,r.y+.02);
   }
  }
 }
 float cm=max(dot(r,MOON),0.);
 // thin cloud drifting across, lit by the moon and later from below by the dawn
 float w=0.;
 if(r.y>.01){
  vec2 p=r.xz/(r.y+.10);
  float f=fbm2(p*vec2(.55,1.25)+vec2(t*.004,2.));
  w=smoothstep(.42,.80,f)*smoothstep(.0,.14,r.y)*cloud;
 }
 vec3 sh=normalize(vec3(SUN.x,0.,SUN.z)); float ts=max(dot(normalize(vec3(r.x,1e-4,r.z)),sh),0.);
 float disc=smoothstep(.99962,.99975,cm);
 float mare=.80+.20*noise2(r.xy*260.);
 vec3 moon=moonCol*moonGain*(disc*7.*mare*(1.-.75*w)+pow(cm,900.)*1.1+pow(cm,70.)*.16+pow(cm,7.)*.045);
 c+=moon;
 vec3 cl=moonCol*moonGain*(.06+.5*pow(cm,10.))+skyLow*.7+dawn*sunCol*vec3(1.,.50,.46)*(.25+.75*ts*ts)*1.25;
 c=mix(c,cl,w*.8);
 // dawn along the horizon, and the sun itself
 c=mix(c,sunCol*vec3(1.05,.60,.44),exp(-h*6.)*(.2+.8*pow(ts,3.))*.9*dawn);
 float cs=max(dot(r,SUN),0.);
 c+=sunGain*sunCol*(pow(cs,24.)*.35+pow(cs,220.)*1.2+smoothstep(.99965,.9999,cs)*9.);
 // the far line of hedges and trees, pale in the mist
 float az=atan(r.x,-r.z);
 float th=.040+.055*fbm2(vec2(az*7.,1.))+.060*smoothstep(.45,.85,noise2(vec2(az*15.,5.)))*(.55+.45*noise2(vec2(az*60.,9.)));
 float tree=smoothstep(th+.004,th-.004,r.y);
 float th2=.012+.030*fbm2(vec2(az*15.,4.));
 float tree2=smoothstep(th2+.003,th2-.003,r.y);
 c=mix(c,mix(hazeCol,skyLow*.6,.35),tree*.92);
 c=mix(c,mix(hazeCol*.6,skyLow*.25,.5),tree2);
 o=vec4(c,max(skyFocus,.10));
}
"""

# ---- a petal: its shape is worked out here from how far it has opened

PETAL_VERT = "#version 330\n" + """
in vec3 pos;
in vec4 ia;   // the rose: where its flower sits, its size
in vec4 ib;   // the petal: its angle round the rose, how far out it is (0 heart .. 1 outermost), petal 0 or sepal 1, seed
in vec4 ic;   // the rose: lean x, lean z, when it starts to open (below -900: the hero, opened by the look track), how long it takes
in vec4 id;   // the petal's colour, how far this rose opens
in vec4 ie;   // the colour of the rose's own light, creased petal 1
in vec4 ig;   // sway, sway phase, light number of this rose (-1 none), hero 1
uniform mat4 vp; uniform float t, mirror, heroBloom, heroGlow, gardenGlow, colourGlow, pulse;
uniform vec4 waves[4]; uniform vec4 waveCol[4];
out vec3 wp, vn, pcol, gcol, heart; out vec2 uv; out float q, kind, open, creased, seed, sc, own, hero;
const int N=8;
float A,B,C,L,W,rb,yb,o,kindv,qv,sd,fl;
vec3 surf(float u,float v,vec2 ry){
 float hw=kindv>.5?pow(v,.35)*pow(max(1.-v,.03),.9)*1.75:pow(v,.8)*pow(max(1.-v*.985,0.),.49)/.424;
 float R0=rb+L*ry.x, Y=yb+L*ry.y;
 float arc=u*W*L*hw; float au=abs(u);
 float reflex=(.04+o*(.10+.31*qv))*au*au*au*smoothstep(.15,.9,v)*L*(1.-kindv);
 float ruf=(.035*sin(u*3.7+sd*50.)*v*v*(.35+.65*o)+.014*sin(u*9.+sd*90.)*v*v*v)*L*(1.-kindv);
 float rib=.009*L*v*(1.-v)*sin(15.*u+2.4*sin(4.*v+sd*3.));
 float R=R0+reflex+ruf+rib;
 float ph=ib.x+clamp(arc/max(R0,.075),-2.1,2.1);
 Y-=reflex*.76;
 float furl=smoothstep(.76,1.,v)*o*(1.-kindv);
 Y+=furl*L*(.073*cos(u*3.9+sd*2.)-.098*u*u);
 ph+=furl*.082*sin(3.14*u+sd*1.8);
 if(fl>.5){                                  // the crease: a sharp fold across the petal, the tip bent past it
  vec2 d=vec2(u,v)-vec2(.05,.60); vec2 dir=normalize(vec2(1.,.30)); float al=dot(d,dir), di=dot(d,vec2(-dir.y,dir.x));
  float m=smoothstep(.85,.50,abs(al));
  R-=m*(.050*exp(-abs(di)/.035)-.06*smoothstep(0.,.3,di))*L;
  Y-=m*.05*smoothstep(0.,.3,di)*L;
 }
 return vec3(R*cos(ph),Y,R*sin(ph));
}
void main(){
 qv=ib.y; kindv=ib.z; sd=ib.w; fl=ie.w;
 float b=ic.z<-900.?heroBloom:id.w*smoothstep(0.,1.,(t-ic.z)/ic.w);
 float jit=(fract(sd*7.31)-.5)*.10;
 o=kindv>.5?smoothstep(0.,.22,b):smoothstep(0.,1.,(b-(1.-qv)*.62+jit)/.38)*(.50+.50*smoothstep(.15,1.,b))*mix(.12,1.,smoothstep(.08,.55,qv));
 L=mix(.40,1.,pow(qv,.8))*(1.+(fract(sd*3.7)-.5)*.10); W=mix(.44,.84,qv);
 rb=mix(.012,.12,qv); yb=mix(.10,0.,qv);
 // the petal's line from foot to lip: its angle from upright is A - B s + C s^4
 float Ac=mix(.85,1.05,qv), Bc=1.9, Cc=0.;
 float Ao=mix(.70,1.00,qv), Bo=mix(1.45,.35,pow(qv,.7)), Co=mix(.30,1.05,qv);
 if(kindv>.5){L=.50; W=.19; rb=.128; yb=-.03; Ac=1.08; Bc=1.60; Ao=1.80; Bo=-.6; Co=.5;}
 A=mix(Ac,Ao,o); B=mix(Bc,Bo,o); C=mix(Cc,Co,o);
 A+=.02*sin(t*.9+sd*30.)*o;                 // an open petal stirs a little
 float u=pos.x, v=pos.y;
 vec2 ry=vec2(0.); float ds=v/float(N);
 for(int i=0;i<N;i++){float s=(float(i)+.5)*ds; float s2=s*s; float th=A-B*s+C*s2*s2; ry+=vec2(sin(th),cos(th))*ds;}
 float thv=A-B*v+C*v*v*v*v;
 vec3 p0=surf(u,v,ry);
 vec3 pu=surf(u+.02,v,ry);
 vec3 pv=surf(u,v+.02,ry+vec2(sin(thv),cos(thv))*.02);
 vec3 norm=cross(pu-p0,pv-p0); vec3 n=norm*inversesqrt(max(dot(norm,norm),1e-16));       // faces the heart of the rose
 vec3 a=normalize(vec3(ic.x,1.,ic.y)); vec3 bx=normalize(vec3(1.,0.,0.)-a*a.x); vec3 bz=cross(bx,a);
 vec3 base=ia.xyz+vec3(sin(t*.5+ig.y),0.,cos(t*.37+ig.y*1.7))*ig.x;
 wp=base+(bx*p0.x+a*p0.y+bz*p0.z)*ia.w;
 vn=bx*n.x+a*n.y+bz*n.z;
 heart=base+a*.30*ia.w;
 float lvl=ic.z<-900.?heroGlow:(ig.z>.5?colourGlow:.5*gardenGlow)*smoothstep(.15,1.,b/max(id.w,.01));
 lvl*=1.+.18*pulse;
 gcol=ie.rgb*lvl*(ig.z==1.?.51:(ig.z>1.5?1.35:1.));
 for(int i=0;i<4;i++){
  float x=(t-waves[i].w-distance(base.xz,waves[i].xz)/max(waveCol[i].w,.01))/.6;
  gcol+=waveCol[i].rgb*exp(-x*x)*step(-3.,x)*step(waves[i].w-.01,t)*.9*(1.-step(.5,ig.w));
 }
 pcol=id.rgb; uv=vec2(u,v); q=qv; kind=kindv; open=o; creased=fl; seed=sd; sc=ia.w; own=ig.z; hero=ig.w;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""

PETAL_FRAG = "#version 330\n" + COMMON + """
in vec3 wp, vn, pcol, gcol, heart; in vec2 uv; in float q, kind, open, creased, seed, sc, own, hero;
uniform float mend, ringGain, ringR, sweepPos, sweepGain;
out vec4 color;
void main(){
 if(mirror<0.&&wp.y<0.) discard;
 vec3 V=eye-wp; float dist=length(V); V/=dist;
 vec3 n=normalize(vn); float inner=1.; if(dot(n,V)<0.){n=-n; inner=0.;}
 float u=uv.x, v=uv.y, au=abs(u);
 float fib=noise2(vec2(u*26.+seed*31.,v*5.)), fib2=noise2(vec2(u*70.+seed*11.,v*9.));
 float vein=smoothstep(.55,.9,fib)*.6+smoothstep(.6,.95,fib2)*.4;
 float rim=max(smoothstep(.80,1.,au),smoothstep(.93,1.,v));
 float lip=max(smoothstep(.93,1.,au),smoothstep(.975,1.,v));        // the thickness of the petal seen at its edge
 vec3 base=pcol; float thin;
 if(kind<.5){
  base*=mix(.60,1.06,smoothstep(0.,.85,v));                          // deeper in the throat
  base=mix(base,base*.80+vec3(.13,.09,.08),rim*.65);                 // a paler rolled lip
  base*=1.-.13*vein*(1.-.5*inner);
  float veinAxis=u*(3.5-1.65*v)+.17*sin(v*5.1+seed*6.);
  float tributary=abs(fract(veinAxis*6.1+1.2*v+.4*abs(u))-.5);
  float bound=max(.02,.85*fwidth(veinAxis*6.1));
  float trace=1.-smoothstep(.014,.014+bound,tributary);
  base*= (.92+.15*noise2(vec2(u*3.+seed*9.,v*4.)))*(1.-.13*trace);
  base=mix(base,base*vec3(1.16,.83,.91),.57*(1.-v));
  n=normalize(n+.028*vec3(sin(veinAxis*55.),.12,cos(veinAxis*55.))*(1.-smoothstep(.015,.11,bound)));
  if(inner<.5) base=mix(base,vec3(dot(base,vec3(.34)))*1.05+.015,.24);  // the outer face is paler and more matte
  thin=mix(.50,1.,smoothstep(.2,1.,max(au,v)))*(1.-.4*vein);
 }else{
  base=vec3(.030,.060,.030)*(.75+.5*fib); thin=.25;
 }
 float ao=inner>.5?mix(.14,1.,smoothstep(.02,.70,v*(.40+.60*open)+q*.12)):mix(.42,1.,smoothstep(0.,.55,v))*mix(.5,1.,q*.6+open*.4);
 vec3 through=mix(base,base*base*1.5,.55)*vec3(1.25,.80,.66);       // light that has come through a petal is deeper in colour
 vec3 sheenCol=mix(base,vec3(1.),.55);
 vec3 c=base*ambCol*(.75+.25*n.y)*ao;
 for(int k=0;k<2;k++){
  vec3 Ld=k==0?MOON:SUN; vec3 Lc=k==0?moonCol*moonGain:sunCol*sunGain;
  float nl=dot(n,Ld);
  float dif=max(nl,0.)*.85+max(nl+.35,0.)*.15;
  float sheen=pow(1.-max(dot(n,V),0.),3.)*(.3+.7*max(nl+.4,0.));
  float sp=pow(max(dot(n,normalize(V+Ld)),0.),20.)*.20;
  c+=Lc*(base*dif*ao+through*max(-nl,0.)*thin*.75*mix(.55,1.,ao)+sheenCol*sheen*ao*.34+sp*ao*(1.-kind)*.48);
 }
 // the rose's own light: its inner faces catch it, its outer faces let it through
 vec3 Lh=heart-wp; float dh=length(Lh)/sc; Lh=normalize(Lh);
 float fall=1./(1.+dh*dh*4.5);
 float face=inner>.5?(.30+.70*max(dot(n,Lh),0.)):(.50*thin+.12);
 c+=gcol*through*fall*face*2.6;
 c+=gcol*base*smoothstep(.5,0.,v)*inner*fall*1.2;
 c+=base*pointLights(wp,n,.4,int(floor(own+.5)))*ao*1.2;
 if(kind<.5){
  // the edge of the petal has thickness: a pale line that catches every light
  c+=lip*(ambCol*.8+moonCol*moonGain*.35+sunCol*sunGain*.5+gcol*fall*1.0)*vec3(1.,.81,.73)*.20;
  // frost along the lip, dew on the open faces
  float fr=frost*rim*(.35+.65*noise2(uv*vec2(14.,22.)+seed*5.));
  c+=fr*(moonCol*moonGain+ambCol*2.+sunCol*sunGain*.6)*(.07+2.4*glint(floor(uv*vec2(60.,90.))+seed*13.,V,.86));
  if(q>.45){
   vec2 g=vec2(u*3.0+seed*3.,v*4.6+seed*5.); vec2 cell=floor(g); float hh=hash2(cell+seed*17.);
   if(hh>.88){
    vec2 dd=(fract(g)-.5-(vec2(hash2(cell+1.3),hash2(cell+2.9))-.5)*.5)/(.07+.07*hash2(cell+4.4));
    float d=length(dd);
    if(d<1.){
     float dome=smoothstep(1.,.75,d);
     c*=1.-.30*dome*smoothstep(.45,1.,d);
     vec3 lit=moonCol*moonGain*1.6+sunCol*sunGain*2.2+gcol*fall*2.5+ambCol;
     c+=dome*lit*(smoothstep(.34,.06,length(dd-vec2(-.30,.34)))*1.2+smoothstep(.5,.2,length(dd+vec2(-.25,.30)))*.12);
    }
   }
  }
 }
 if(hero>.5&&kind<.5){
  // light travelling across the petals from the heart outward
  float band=exp(-pow((v-sweepPos+.25*(1.-q))/.11,2.));
  c+=sweepGain*band*(through*vec3(1.,.82,.55)*1.0+vec3(1.,.8,.5)*rim*.4)*mix(.5,1.,ao);
 }
 if(creased>.5){
  vec2 d=uv-vec2(.05,.60); vec2 dir=normalize(vec2(1.,.30)); float al=dot(d,dir), di=dot(d,vec2(-dir.y,dir.x));
  float m=smoothstep(.85,.50,abs(al));
  float line=exp(-pow(di/.016,2.))*m;
  c*=1.-.55*line*(1.-mend);                                          // the fold, dark while it is unmended
  c*=1.-.25*m*smoothstep(.10,0.,di)*step(0.,di)*(1.-mend);
  c+=ambCol*.5*exp(-pow((di+.035)/.02,2.))*m*(1.-mend);
  vec3 gold=vec3(1.,.70,.28);
  float fleck=step(.86,hash2(floor(uv*vec2(110.,170.))))*exp(-abs(di)/.06)*m;
  float seam=exp(-pow(di/.011,2.))*m;
  c=mix(c,gold*(.9+2.6*mend*(.7+.3*sin(al*40.-t*2.))),clamp(seam*mend,0.,1.));
  c+=gold*fleck*mend*(.5+2.5*glint(floor(uv*vec2(110.,170.)),V,.0));
  // a ring of light round the crease
  vec2 e=d*vec2(.62,1.); float rr=length(e); float an=atan(e.y,e.x);
  float ring=exp(-pow((rr-ringR)/.028,2.));
  c+=ringGain*ring*vec3(1.,.80,.48)*(1.1+.9*sin(an*3.-t*2.6))*1.6;
  c+=ringGain*vec3(1.,.72,.40)*exp(-rr*rr/(ringR*ringR+.001)*1.5)*.22;
 }
 c=fogged(c,wp,dist);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# ---- leaves

LEAF_VERT = "#version 330\n" + """
in vec3 pos; in vec3 nrm; in vec2 st;
in vec4 la;   // where, size
in vec4 lb;   // turn, droop, roll, seed
in vec4 lc;   // sway, sway phase
in vec4 ld;   // the nearest rose's heart, when it opens (below -900: the hero)
in vec4 le;   // that rose's light, how long it takes to open
uniform mat4 vp; uniform float t, mirror, heroGlow, gardenGlow, colourGlow;
out vec3 wp, vn, gcol, heart; out vec2 uv; out float seed;
void main(){
 vec3 q=pos*la.w, n=nrm;
 float cr=cos(lb.z),sr=sin(lb.z),cp=cos(lb.y),sp=sin(lb.y),cy=cos(lb.x),sy=sin(lb.x);
 q=vec3(q.x*cr-q.y*sr,q.x*sr+q.y*cr,q.z); n=vec3(n.x*cr-n.y*sr,n.x*sr+n.y*cr,n.z);
 q=vec3(q.x,q.y*cp-q.z*sp,q.y*sp+q.z*cp); n=vec3(n.x,n.y*cp-n.z*sp,n.y*sp+n.z*cp);
 q=vec3(q.x*cy+q.z*sy,q.y,-q.x*sy+q.z*cy); n=vec3(n.x*cy+n.z*sy,n.y,-n.x*sy+n.z*cy);
 wp=la.xyz+q+vec3(sin(t*.5+lc.y),0.,cos(t*.37+lc.y*1.7))*lc.x+n*sin(t*1.1+lb.w*40.)*.006*la.w;
 vn=n; uv=st; seed=lb.w; heart=ld.xyz;
 float lvl=ld.w<-900.?heroGlow:(le.w<0.?colourGlow:.5*gardenGlow)*smoothstep(.15,1.,(t-ld.w)/max(abs(le.w),.1));
 gcol=le.rgb*lvl;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""

LEAF_FRAG = "#version 330\n" + COMMON + """
in vec3 wp, vn, gcol, heart; in vec2 uv; in float seed; out vec4 color;
void main(){
 if(mirror<0.&&wp.y<0.) discard;
 float u=uv.x, v=uv.y, au=abs(u);
 if(au>1.-.20*fract(v*9.+.3)*smoothstep(.02,.2,v)) discard;          // the saw-toothed edge of a rose leaf
 vec3 V=eye-wp; float dist=length(V); V/=dist;
 vec3 n=normalize(vn); float top=1.; if(dot(n,V)<0.){n=-n; top=0.;}
 float rib=smoothstep(.07,.0,au);
 float lat=smoothstep(.80,1.,sin((v*13.-au*2.6)*6.283))*smoothstep(.05,.3,au);
 vec3 base=mix(vec3(.012,.036,.022),vec3(.028,.050,.020),noise2(uv*3.+seed*20.));
 base=mix(base,vec3(.09,.03,.035),smoothstep(.55,1.,au)*.5*hash1(seed*31.));   // some leaves are wine-red at the edge
 base*=1.-.3*max(rib,lat*.6); if(top<.5) base=base*.8+.012;
 vec3 c=base*ambCol*(.7+.3*n.y);
 for(int k=0;k<2;k++){
  vec3 Ld=k==0?MOON:SUN; vec3 Lc=k==0?moonCol*moonGain:sunCol*sunGain;
  float nl=dot(n,Ld);
  c+=Lc*(base*max(nl,0.)+base*vec3(1.3,1.6,.6)*max(-nl,0.)*.35+pow(max(dot(n,normalize(V+Ld)),0.),40.)*.30*top);
 }
 vec3 Lh=heart-wp; float d2=dot(Lh,Lh);
 c+=gcol*base*(.35+.65*abs(dot(n,Lh))/sqrt(d2))/(1.+d2*1.1)*2.6;
 c+=base*pointLights(wp,n,.5,-1)*.8;
 // frost: thick on the edge and along the ribs, crystals that flash
 float fr=frost*clamp(smoothstep(.62,1.,au+.25*noise2(uv*9.+seed))+max(rib,lat)*.30+.06*noise2(uv*30.),0.,1.);
 vec3 fl=moonCol*moonGain*(.25+.5*max(dot(n,MOON),0.))+ambCol*1.6+sunCol*sunGain*.5+gcol/(1.+d2*1.1)*1.5+pointLights(wp,n,.6,-1)*.6;
 c=mix(c,vec3(.80,.86,.95)*fl,fr*.42);
 c+=fr*fl*3.0*glint(floor(uv*vec2(26.,60.))+seed*91.,V,.78);
 c=fogged(c,wp,dist);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# ---- stems, hips and the ground

SOLID_VERT = "#version 330\n" + """
in vec3 pos; in vec3 nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float t, mirror;
out vec3 wp, vn; out float part, hedge;
void main(){
 hedge=mat>1.5 && mat<2.5 ? st.x:0.;
 wp=pos+(mat<1.5?vec3(sin(t*.5+st.x),0.,cos(t*.37+st.x*1.7))*st.y:vec3(0.));
 vn=nrm; part=mat;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""

SOLID_FRAG = "#version 330\n" + COMMON + """
in vec3 wp, vn; in float part, hedge; out vec4 color;
void main(){
 if(mirror<0.&&wp.y<0.) discard;
 vec3 V=eye-wp; float dist=length(V); V/=dist;
 vec3 n=normalize(vn); if(part<1.5&&dot(n,V)<0.) n=-n;
 vec3 base; float fr; float sparkle=0.;
 if(part<1.5){
  base=mix(vec3(.030,.055,.028),vec3(.060,.040,.030),noise3(wp*6.))*(part>.5?1.3:1.);
  fr=frost*smoothstep(.2,.9,n.y*.5+.5*noise3(wp*18.))*.6;
  sparkle=glint(floor(wp.xy*90.)+floor(wp.z*90.),V,.8);
 }else{
  // the garden's ground: dark earth and moss under hoar frost and a little snow
  float m=fbm2(wp.xz*.9), f2=fbm2(wp.xz*4.3+9.);
  base=mix(vec3(.012,.014,.014),vec3(.016,.030,.018),m);
  base*=mix(.55,1.,smoothstep(.0,.25,wp.y));                         // wet and dark at the water's edge
  fr=frost*smoothstep(.40,.72,f2*.55+m*.55)*smoothstep(.03,.16,wp.y)*.55;
  sparkle=glint(floor(wp.xz*60.),V,.86)+.6*glint(floor(wp.xz*23.)+5.,V,.93);
  if(hedge>.02){                                                     // clipped hedges round the garden: dark leaf, frost on their tops
   float lf=noise3(wp*vec3(7.,9.,7.)), lf2=noise3(wp*23.);
   vec3 hb=vec3(.008,.022,.014)*(.45+1.1*lf*lf2+.5*lf);
   n=normalize(n+(vec3(noise3(wp*11.),noise3(wp*11.+5.),noise3(wp*11.+9.))-.5)*1.1);
   base=mix(base,hb,smoothstep(.02,.25,hedge));
   fr=mix(fr,frost*smoothstep(.45,.9,n.y)*(.25+.5*lf2),smoothstep(.02,.25,hedge));
  }
 }
 if(part>2.5){base=part<3.5?vec3(.24,.15,.068):mix(vec3(.016,.048,.038),vec3(.085,.20,.12),.5+.5*n.y);fr*=.25;}
 if(part>4.5 && part<5.5){
  float strata=noise3(wp*vec3(1.1,9.,1.45))+ .32*noise3(wp*vec3(9.,49.,10.));
  float warm=smoothstep(.29,1.12,strata); base=mix(vec3(.082,.061,.054),vec3(.51,.355,.242),warm);
  fr*=.12; n=normalize(n+.043*(vec3(noise3(wp*9.),noise3(wp*9.+5.),noise3(wp*9.+11.))-.5));
 }
 if(part>5.5){base=vec3(.21,.102,.043);fr=0.;}
 vec3 c=base*ambCol*(.7+.3*n.y);
 if(part>2.5)c+=base*(.10+.12*max(0.,n.y));
 vec3 fl=ambCol*1.3;
 for(int k=0;k<2;k++){
  vec3 Ld=k==0?MOON:SUN; vec3 Lc=k==0?moonCol*moonGain:sunCol*sunGain;
  float nl=max(dot(n,Ld),0.); c+=Lc*base*nl; fl+=Lc*(.25+.75*nl);
 }
 vec3 pl=pointLights(wp,n,.5,-1);
 c+=base*pl*2.; fl+=pl*1.4;
 for(int i=0;i<4;i++) fl+=waveCol[i].rgb*waveAt(wp,i)*.45;
 c=mix(c,vec3(.78,.84,.95)*fl,fr*.62);
 c+=fr*fl*sparkle*2.6*smoothstep(60.,8.,dist);
 if(part>4.5 && part<6.5){
  float skyBounce=.18+.13*(1.-dawn);
  c+=base*vec3(1.,.76,.60)*skyBounce;
  c*=.78;
  if(part>5.5)c+=vec3(.44,.24,.094)*pow(1.-abs(dot(n,V)),2.);
 }
 if(part>7.5)c=vec3(.028,.091,.045)*(.45+max(n.y,0.)+.9*max(0.,dot(n,MOON)))+sunGain*vec3(.059,.089,.031);
 if(part>6.5 && part<7.5)c=vec3(1.45,.51,.13)*(.82+.18*max(n.y,0.))*(.60+.40*night);
 c=fogged(c,wp,dist);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# ---- the pool

WATER_FRAG = "#version 330\n" + COMMON + """
in vec3 wp, vn; in float part; out vec4 color;
uniform sampler2D reflTex, groundTex; uniform vec2 res; uniform float ext; uniform vec4 rip[6];
void main(){
 vec3 V=eye-wp; float dist=length(V); V/=dist;
 float gh=texture(groundTex,wp.xz/(2.*ext)+.5).r;
 // a still surface: a slow swell, and rings that travel out from the island each time the rose opens further
 vec2 g=(vec2(noise2(wp.xz*1.1+t*.05),noise2(wp.xz*1.1+7.-t*.04))-.5)*.006+(vec2(noise2(wp.xz*4.6+t*.11),noise2(wp.xz*4.6+3.-t*.09))-.5)*.003;
 float crest=0.;
 for(int i=0;i<6;i++){
  vec2 d=wp.xz-rip[i].xy; float r=length(d); float age=t-rip[i].z;
  if(age>0.&&age<16.){
   float x=r-1.2-age*1.25; float env=exp(-x*x*.8)*rip[i].w*exp(-age*.20)/(1.+r*.12);
   g+=d/max(r,.01)*cos(x*6.5)*env*.020; crest+=env*(.5+.5*cos(x*6.5));
  }
 }
 vec3 n=normalize(vec3(g.x,1.,g.y));
 float fres=.03+.97*pow(1.-max(dot(n,V),0.),5.); fres=mix(fres,1.,.20);
 float ice=smoothstep(-.16,-.015,gh);                                // thin ice at the frozen edge of the pool
 float icen=noise2(wp.xz*7.)*.6+noise2(wp.xz*23.)*.4;
 vec2 suv=gl_FragCoord.xy/res+g*vec2(1.6,3.2)*mix(1.,.3,smoothstep(4.,40.,dist));
 vec3 R=textureLod(reflTex,suv,ice*3.5*icen).rgb;
 vec3 deep=mix(vec3(.003,.006,.016),skyLow*.22,.35);
 vec3 c=mix(deep,R,fres);
 vec3 fl=ambCol*1.4+moonCol*moonGain*(.25+.6*max(MOON.y,0.))+sunCol*sunGain*.5+pointLights(wp,vec3(0,1,0),.6,-1)*1.3;
 for(int i=0;i<4;i++){ float w=waveAt(wp,i); fl+=waveCol[i].rgb*w*.8; c+=waveCol[i].rgb*w*.05*(.4+.6*icen); }
 c+=fl*crest*.03;
 float crystals=smoothstep(.35,.75,icen)*ice;
 c=mix(c,vec3(.72,.80,.95)*fl*(.5+.5*icen),clamp(ice*.22+crystals*.22,0.,1.)*(.4+.6*frost));
 c+=ice*frost*fl*1.1*glint(floor(wp.xz*70.),V,.93)*smoothstep(50.,6.,dist);
 c=fogged(c,wp,dist);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# ---- the coral ribbon

RIBBON_VERT = "#version 330\n" + """
in vec3 pos; in vec3 nrm; in vec2 st;
uniform mat4 vp; uniform float t, mirror;
out vec3 wp, vn; out vec2 uv;
void main(){
 float s=st.x;
 wp=pos+nrm*(sin(s*90.-t*2.4)*.035+sin(s*37.+t*1.3)*.05)+vec3(0.,sin(s*23.-t*.9)*.05,0.);
 vn=nrm; uv=st;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""

RIBBON_FRAG = "#version 330\n" + COMMON + """
in vec3 wp, vn; in vec2 uv; out vec4 color; uniform float ribHead, ribTail; uniform vec3 ribCol;
void main(){
 if(mirror<0.&&wp.y<0.) discard;
 float s=uv.x;
 if(s>ribHead||s<ribTail) discard;
 float endw=smoothstep(0.,.012,ribHead-s)*smoothstep(0.,.03,s-ribTail);
 if(abs(uv.y)>endw) discard;                                         // the ends taper to a point
 vec3 V=eye-wp; float dist=length(V); V/=dist;
 vec3 n=normalize(cross(dFdx(wp),dFdy(wp))); if(dot(n,vn)<0.) n=-n;  // the folds of the silk as it flutters
 n=normalize(mix(normalize(vn),n,.7)); if(dot(n,V)<0.) n=-n;
 vec3 T=normalize(cross(n,cross(vec3(0,1,0),n)+vec3(1e-3)));
 float weave=.92+.08*sin(uv.y*70.)+.05*noise2(vec2(s*900.,uv.y*8.));
 vec3 base=ribCol*weave*(1.-.25*smoothstep(.75,1.,abs(uv.y)))+vec3(.03,.0,.0);
 base=mix(base,vec3(1.,.72,.30),smoothstep(.86,.93,abs(uv.y))*.8);   // a fine gold edge
 vec3 c=base*ambCol*1.2;
 for(int k=0;k<2;k++){
  vec3 Ld=k==0?MOON:SUN; vec3 Lc=k==0?moonCol*moonGain:sunCol*sunGain;
  float nl=dot(n,Ld); vec3 H=normalize(V+Ld); float th=dot(T,H);
  c+=Lc*(base*(max(nl,0.)*.8+max(-nl,0.)*.45)+mix(base,vec3(1.),.6)*pow(max(1.-th*th,0.),24.)*.9);
 }
 c+=base*pointLights(wp,n,.6,-1)*2.4;
 c+=base*(.10+.9*exp(-(ribHead-s)*60.))*vec3(1.,.8,.6)*1.4;          // it carries its own light, brightest at the writing end
 c=fogged(c,wp,dist);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# ---- soft lights in the air: the glow of each rose's heart, the ribbon's writing end, the globe of the emblem

SPOT_VERT = "#version 330\n" + """
in vec4 sa;   // where, size
in vec4 sb;   // colour and strength
uniform mat4 vp; uniform vec3 rt, up; uniform float mirror;
out vec2 q; out vec3 col;
void main(){
 const vec2 corner[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
 q=corner[gl_VertexID]; col=sb.rgb*sb.a;
 vec3 c=vec3(sa.x,sa.y*mirror,sa.z);
 gl_Position=vp*vec4(c+(rt*q.x+up*q.y)*sa.w,1.);
}
"""
SPOT_FRAG = """#version 330
in vec2 q; in vec3 col; out vec4 color;
void main(){
 float r2=dot(q,q);
 float a=exp(-r2*26.)*.55+exp(-r2*6.)*.10+.012*(1.-smoothstep(.1,1.,r2));
 a*=1.-smoothstep(.6,1.,r2);
 color=vec4(col*a,0.);
}
"""

# ---- motes of light drawn in from the garden air to the heart of the rose

GATHER_VERT = "#version 330\n" + """
in vec4 gs;   // direction seeds, phase
uniform mat4 vp; uniform vec3 eye, centre; uniform float t, mirror, pxScale, gatherGain, reachR;
out float k;
void main(){
 float life=7.+5.*gs.z; float age=fract(t/life+gs.w); float e=1.-age;
 float az=gs.x*6.2832+age*2.2*(gs.y>.5?1.:-1.); float el=.05+gs.y*1.15;
 float r=reachR*(.35+.65*gs.z)*pow(e,1.6)+.10;
 vec3 p=centre+vec3(cos(az)*cos(el),sin(el)*.75,sin(az)*cos(el))*r;
 p.y+=sin(age*9.+gs.x*30.)*.10*e;
 float dist=length(p-eye);
 float px=(.011+.016*gs.z*gs.z)/dist*pxScale; gl_PointSize=clamp(px,1.5,14.);
 k=gatherGain*smoothstep(0.,.12,age)*smoothstep(1.,.90,age)*(.35+.65*age*age)*min(px*px/2.2,1.)*(.6+.4*sin(t*(5.+6.*gs.y)+gs.w*90.));
 gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);
}
"""
GATHER_FRAG = """#version 330
in float k; out vec4 color; uniform vec3 tone;
void main(){
 vec2 q=gl_PointCoord*2.-1.; float r2=dot(q,q);
 float a=(exp(-r2*9.)+.16*exp(-r2*2.2))*(1.-smoothstep(.7,1.,r2));
 color=vec4(tone*a*k,0.);
}
"""

# ---- petals that lift from the roses and become the emblem

FLY_VERT = "#version 330\n" + """
in vec3 pos;
in vec4 fa;   // the rose it leaves, its size
in vec4 fb;   // its place in the emblem, when it sets off
in vec4 fc;   // its colour in the emblem, seed
in vec4 fd;   // its own colour
uniform mat4 vp; uniform float t, mirror, flyT, flyDur, actors;
out vec3 wp, vn, col; out vec2 uv; out float arrived;
vec3 shape(float u,float v){
 float hw=pow(v,.8)*pow(max(1.-v*.985,0.),.49)/.424;
 return vec3(u*hw*.46,v-.5,.34*u*u*hw*hw+.28*(v-.5)*(v-.5)-.07);
}
vec3 turn(vec3 q,float a1,float a2,float a3){
 float c=cos(a3),s=sin(a3); q=vec3(q.x*c-q.y*s,q.x*s+q.y*c,q.z);
 c=cos(a1); s=sin(a1); q=vec3(q.x,q.y*c-q.z*s,q.y*s+q.z*c);
 c=cos(a2); s=sin(a2); return vec3(q.x*c+q.z*s,q.y,-q.x*s+q.z*c);
}
void main(){
 float sd=fc.w;
 float s=clamp((t-flyT-fb.w)/flyDur,0.,1.); float e=s*s*(3.-2.*s);
 vec3 c=mix(fa.xyz,fb.xyz,e);
 c+=vec3(sin(sd*40.)*1.5,1.6+1.6*fract(sd*5.3),cos(sd*31.)*1.0+.8)*sin(3.14159*e)*.8;
 c+=vec3(sin(t*.7+sd*20.),sin(t*.5+sd*33.),cos(t*.6+sd*27.))*.05*(1.-e);
 c+=vec3(sin(t*.5+sd*50.)*.02,sin(t*.4+sd*70.)*.03,0.)*e;
 float a1=(sd*17.+t*(.9+sd))*(1.-e)+(fract(sd*9.1)-.5)*.5*e;
 float a2=(sd*29.+t*(.6+.8*fract(sd*3.)))*(1.-e)+(fract(sd*7.7)-.5)*.6*e;
 float a3=sd*6.283;
 float u=pos.x,v=pos.y;
 vec3 p0=shape(u,v), pu=shape(u+.03,v), pv=shape(u,v+.03);
 vec3 norm=cross(pu-p0,pv-p0); vec3 n=norm*inversesqrt(max(dot(norm,norm),1e-16));
 float grow=smoothstep(0.,.10,s)*actors;
 wp=c+turn(p0,a1,a2,a3)*fa.w*grow; vn=turn(n,a1,a2,a3);
 col=mix(fd.rgb,fc.rgb,smoothstep(.25,.85,e)); uv=vec2(u,v); arrived=e;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
FLY_FRAG = "#version 330\n" + COMMON + """
in vec3 wp, vn, col; in vec2 uv; in float arrived; out vec4 color;
void main(){
 if(mirror<0.&&wp.y<0.) discard;
 vec3 V=eye-wp; float dist=length(V); V/=dist;
 vec3 n=normalize(vn); if(dot(n,V)<0.) n=-n;
 vec3 base=col*mix(.7,1.05,uv.y)*(.9+.1*noise2(uv*vec2(30.,6.)));
 vec3 through=mix(base,sqrt(base),.5);
 vec3 c=base*ambCol*1.1;
 for(int k=0;k<2;k++){
  vec3 Ld=k==0?MOON:SUN; vec3 Lc=k==0?moonCol*moonGain:sunCol*sunGain;
  float nl=dot(n,Ld);
  c+=Lc*(base*max(nl,0.)*.8+through*max(-nl,0.)*.6+mix(base,vec3(1.),.5)*pow(1.-max(dot(n,V),0.),3.)*.35);
 }
 c+=base*pointLights(wp,n,.5,-1);
 c+=base*arrived*.55;                                               // in the emblem each petal glows a little in its colour
 c=fogged(c,wp,dist*.5);
 if(any(isnan(c))||any(isinf(c))) c=vec3(0.);
 color=vec4(c,dist);
}
"""

# ------------------------------------------------------------------ building things

class Keys:
    """The look through the film: each name has its own keys [seconds, value], eased from one to the next."""
    def __init__(self, d):
        self.k = {n: (np.array([p[0] for p in v], float), np.array([p[1] for p in v], float)) for n, v in d.items()}
    def __call__(self, name, t):
        ts, vs = self.k[name]
        if len(ts) == 1 or t <= ts[0]:
            return vs[0]
        if t >= ts[-1]:
            return vs[-1]
        i = int(np.searchsorted(ts, t, side="right") - 1)
        u = (t - ts[i]) / (ts[i + 1] - ts[i]); u = u * u * (3 - 2 * u)
        return vs[i] + (vs[i + 1] - vs[i]) * u

def petal_grid(nu, nv):
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    P = np.stack([u, v, np.zeros_like(u)], axis=-1)
    return kit.sheet(P, 0, uv=np.stack([u, v], axis=-1))

def leaflet():
    """One leaflet of a rose leaf: a pointed oval folded along its rib and arched; its saw edge is cut in the shader."""
    a, b = 5, 7
    x, s = np.meshgrid(np.linspace(-1, 1, a), np.linspace(0, 1, b), indexing="ij")
    w = 0.30 * np.sin(np.pi * s ** 0.78) ** 0.8 + 0.004
    P = np.stack([x * w, np.abs(x) * w * 0.38 - 0.16 * s * s + 0.03 * np.sin(s * 9) * np.abs(x), s], axis=-1)
    return kit.sheet(P, 0, uv=np.stack([x, s], axis=-1), facing=(0, 50, 0.5))

def bezier(p0, p1, p2, p3, n):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u * u * p2 + u ** 3 * p3

def orient(mesh, axis, at, scale):
    """A copy of a mesh made upright, stood along `axis` at a place (the same lean the petals use)."""
    V = mesh[0].copy(); a = kit.unit(axis)
    bx = kit.unit(np.array([1.0, 0, 0]) - a * a[0]); bz = np.cross(bx, a)
    M = np.stack([bx, a, bz], axis=1)
    V[:, 0:3] = (V[:, 0:3] @ M.T) * scale + np.asarray(at); V[:, 3:6] = V[:, 3:6] @ M.T
    return V.astype("f4"), mesh[1]

SOFT = [(0.88, 0.50, 0.48), (0.90, 0.80, 0.62), (0.92, 0.56, 0.34), (0.62, 0.44, 0.64), (0.86, 0.86, 0.84), (0.72, 0.14, 0.20), (0.90, 0.62, 0.60)]

class Rose:
    mirrored = True
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg; C = stage.ctx; self.g = g = cfg["garden"]
        self.track = kit.Track(cfg["camera"]); self.look = Keys(cfg["look"])
        self.hero = np.array(g["hero"]["at"], float)
        self.p_sky = stage.screen(SKY_FRAG)
        self.p_petal = C.program(vertex_shader=PETAL_VERT, fragment_shader=PETAL_FRAG)
        self.p_leaf = C.program(vertex_shader=LEAF_VERT, fragment_shader=LEAF_FRAG)
        self.p_solid = C.program(vertex_shader=SOLID_VERT, fragment_shader=SOLID_FRAG)
        self.p_water = C.program(vertex_shader=SOLID_VERT, fragment_shader=WATER_FRAG)
        self.p_ribbon = C.program(vertex_shader=RIBBON_VERT, fragment_shader=RIBBON_FRAG)
        self.p_spot = C.program(vertex_shader=SPOT_VERT, fragment_shader=SPOT_FRAG)
        self.p_gather = C.program(vertex_shader=GATHER_VERT, fragment_shader=GATHER_FRAG)
        self.p_fly = C.program(vertex_shader=FLY_VERT, fragment_shader=FLY_FRAG)
        self.p_spark = C.program(vertex_shader=SPARK_VERT.replace("uniform mat4 vp;", "uniform mat4 vp; uniform float mirror;")
                                 .replace("gl_Position=vp*vec4(p,1.);", "gl_Position=vp*vec4(p.x,p.y*mirror,p.z,1.);"), fragment_shader=SPARK_FRAG)
        self.p_dust = C.program(vertex_shader=DUST_VERT, fragment_shader=DUST_FRAG)
        self.p_rays = stage.screen(RAYS_FRAG)
        self.build_ground(stage)
        self.arcades = stage.mesh(self.p_solid, structure())
        self.build_garden(stage)
        self.build_ribbon(stage)
        self.build_flyers(stage)
        rng = np.random.default_rng(5)
        ns = 2600; sp = rng.random((ns, 4)); sp[0, 0] = -1.0
        self.sparks = C.vertex_array(self.p_spark, [(C.buffer(sp.astype("f4").tobytes()), "4f", "cs")], skip_errors=True); self.n_sparks = ns
        ng = g.get("motes", 1400)
        self.gather = C.vertex_array(self.p_gather, [(C.buffer(rng.random((ng, 4)).astype("f4").tobytes()), "4f", "gs")], skip_errors=True); self.n_gather = ng
        nd = g.get("dust", 7000)
        dust = np.concatenate([rng.uniform(-12, 12, (nd, 3)), rng.uniform(0, 1000, (nd, 1))], axis=1)
        self.dust = C.vertex_array(self.p_dust, [(C.buffer(dust.astype("f4").tobytes()), "4f", "seed")], skip_errors=True); self.n_dust = nd
        self.spot_buf = C.buffer(reserve=(len(self.blooms) + 8) * 32, dynamic=True)
        self.spots = C.vertex_array(self.p_spot, [(self.spot_buf, "4f 4f/i", "sa", "sb")], skip_errors=True)
        self.gift=FlowerGift(stage,cfg["gift"])
        self.silk=Inscriptions(stage,cfg["readings"])
        self.setup_words(stage)
        print(f"rose: {self.n_hero} hero petals, {len(self.blooms) - 1} garden roses with {self.n_petals} petals, {self.n_leaves} leaves, {self.n_fly} petals for the emblem", flush=True)

    # ---- the ground and the pool
    def build_ground(self, stage):
        C = stage.ctx; g = self.g; n = 512
        ax = (np.arange(n) + 0.5) / n * 2 * EXT - EXT
        X, Z = np.meshgrid(ax, ax, indexing="xy")                    # rows are z, columns are x
        n1 = kit.fractal_noise((n, n), 2.4, g["seed"]); n2 = kit.fractal_noise((n, n), 2.0, g["seed"] + 1)
        zz = np.where(Z > 0, Z * g["pool_front"], Z)                   # the pool runs long toward the front
        d = np.hypot(X, zz) + (n1 - 0.5) * 7.0
        bank = kit.smooth(g["pool"], g["pool"] + 6.0, d)
        h = -0.40 + bank * (0.80 + 2.0 * n2) + kit.smooth(40, 70, np.hypot(X, Z)) * 5.0
        for x0, z0, r, hh in g["islands"]:
            dd = np.hypot(X - x0, Z - z0) / r
            h = np.maximum(h, hh * (1 - dd ** 4) + 0.5 * (n2 - 0.5) * (dd < 1.0) * (1 - dd))
        gx,gy,gz=self.cfg["gift"]["anchor"]
        platform=((X-gx)/1.67)**2+((Z-gz)/.91)**2
        h=np.maximum(h,gy-.024-.5*np.maximum(platform-.74,0.)**2)
        self.bare = h.astype("f4")
        self.height = (h + self.hedge_at(X, Z) * (h > 0.1)).astype("f4")
        self.ground_tex = C.texture((n, n), 1, self.height.tobytes(), dtype="f4")
        self.ground_tex.filter = (gl.LINEAR, gl.LINEAR); self.ground_tex.repeat_x = self.ground_tex.repeat_y = False
        m = 170; gq = np.linspace(-1, 1, m); wq = np.sign(gq) * np.abs(gq) ** 1.5 * (EXT - 0.5)
        GX, GZ = np.meshgrid(wq, wq, indexing="ij")
        hg = self.hedge_at(GX, GZ) * (self.ground_at(GX, GZ, self.bare) > 0.1)
        P = np.stack([GX, self.ground_at(GX, GZ, self.bare) + hg, GZ], axis=-1)
        self.ground = stage.mesh(self.p_solid, kit.sheet(P, GROUND, uv=np.stack([hg, hg * 0], axis=-1), facing=(0, 1e4, 0)))
        beds=[]
        rng=np.random.default_rng(188)
        for x,z,r,hh in g["islands"]+[[gx,gz,1.55,gy]]:
            a=np.linspace(0,2*math.pi,74)
            shape=r*(1+.075*np.cos(3*a+.3*x)+.04*np.sin(5*a+z))
            hz=.60 if x==gx and z==gz else .91
            for rad,y,w in [(.88,.11,.044),(.82,.20,.029)]:
                loop=np.column_stack((x+rad*shape*np.cos(a),.04*np.sin(3*a)+y,z+rad*shape*hz*np.sin(a)))
                beds.append(kit.tube(loop,w,7,3))
            for j in range(65):
                a=rng.uniform(0,2*math.pi);rad=r*rng.uniform(.63,.82)
                bx=x+math.cos(a)*rad;bz=z+math.sin(a)*rad*hz
                y=float(self.ground_at(bx,bz))-.032
                direction=np.array([math.cos(a),0.,math.sin(a)])
                lateral=np.array([-direction[2],0.,direction[0]])
                end=rng.uniform(.16,.34);width=rng.uniform(.025,.060)
                u=np.linspace(0,1,5)[:,None,None];v=np.array([-1.,0,1])[None,:,None]
                blade=np.array([bx,y,bz])+u*direction*end+(u-.59*u*u)*[0,end*1.9,0]+v*lateral*width*np.sin(np.pi*u)
                blade[:,:,1]+=(1-v[0,:,0]**2)[None,:]*.017*np.sin(np.pi*u[:,0,0])[:,None]
                beds.append(kit.sheet(blade,4))
        self.beds=stage.mesh(self.p_solid,kit.join(beds))
        self.water = stage.mesh(self.p_water, kit.quad((-400, 0, -400), (400, 0, -400), (400, 0, 400), (-400, 0, 400), GROUND, facing=(0, 100, 0)))

    def hedge_at(self, x, z):
        """Clipped hedges round the garden: a tall one with openings, a low one nearer the pool. Returns their height."""
        out = 0.0
        for r0, wave, half, high, gaps in self.g["hedges"]:
            az = np.arctan2(x, -z); d = np.hypot(x, z)
            r = r0 + wave * np.sin(az * 3 + r0) + 0.6 * np.sin(az * 11 + 2)
            m = kit.smooth(half, half * 0.55, np.abs(d - r)) * kit.smooth(0.72, 0.60, np.sin(az * gaps + r0 * 0.7))
            out = np.maximum(out, m * high * (1 + 0.06 * np.sin(az * 40)))
        return out

    def ground_at(self, x, z, h=None):
        n = self.height.shape[0]
        u = np.clip((np.asarray(x, float) + EXT) / (2 * EXT) * n - 0.5, 0, n - 1.001); v = np.clip((np.asarray(z, float) + EXT) / (2 * EXT) * n - 0.5, 0, n - 1.001)
        i = np.floor(u).astype(int); j = np.floor(v).astype(int); fu = u - i; fv = v - j; h = self.height if h is None else h
        return h[j, i] * (1 - fu) * (1 - fv) + h[j, i + 1] * fu * (1 - fv) + h[j + 1, i] * (1 - fu) * fv + h[j + 1, i + 1] * fu * fv

    # ---- the roses, their canes and leaves
    def petals(self, n, base, scale, lean, t0, dur, col_out, col_in, maxb, glow, sway, light, hero, rng, crease_toward=None):
        """The instance rows of one rose: n petals on the golden angle from the heart out, and five sepals."""
        rows = np.zeros((n + 5, 24)); turn0 = rng.uniform(0, 6.283)
        if crease_toward is not None:
            turn0 = crease_toward - (n - 2) * GOLDEN
        for i in range(n + 5):
            sep = i >= n
            q = 1.0 if sep else (i + 0.5) / n
            phi = (i - n) * 6.2832 / 5 + 0.3 + turn0 if sep else i * GOLDEN + turn0
            col = np.array(col_in) + (np.array(col_out) - np.array(col_in)) * q ** 0.7
            col = col * rng.uniform(0.93, 1.05)
            rows[i] = [*base, scale, phi, q, 1.0 if sep else 0.0, rng.uniform(0.02, 1.0), lean[0], lean[1], t0, dur,
                       *col, maxb, *glow, 1.0 if (crease_toward is not None and i == n - 2) else 0.0, sway[0], sway[1], light, hero]
        return rows

    def build_garden(self, stage):
        C = stage.ctx; g = self.g; rng = np.random.default_rng(g["seed"] + 3)
        ts = np.arange(0, self.cfg["output"]["seconds"] + 0.01, 0.5)
        path = np.array([self.track("pos", t) for t in ts])
        hero = g["hero"]; H = self.hero
        self.blooms = []          # heart, size, glow colour, opens at, takes, how far, light number
        rows, leaves, solid = [], [], []
        hip = kit.lathe([np.array([(0.0, -0.20), (0.045, -0.19), (0.090, -0.12), (0.118, -0.03), (0.105, 0.03), (0.06, 0.05)])], 14, HIP)

        def cane(root, tip, phase, radius, lean_out):
            p1 = root + (tip - root) * np.array([0.10, 0.45, 0.10]); p2 = root + (tip - root) * np.array([0.75, 0.80, 0.75])
            pts = bezier(root, p1, p2, tip, 14)
            V, T = kit.tube(pts, np.linspace(radius, radius * 0.5, 14), 6, STEM)
            hgt = np.repeat(np.maximum(pts[:, 1] - root[1], 0), 7)
            V[:, 6] = phase; V[:, 7] = 0.010 * hgt ** 1.3
            solid.append((V, T))
            tan = tip - p2
            return pts, np.array([tan[0] / max(tan[1], 0.05), tan[2] / max(tan[1], 0.05)]) * lean_out

        def leafy(pts, phase, root_y, glow_at, glow_t0, glow_col, glow_dur, size, every=2, count=3):
            for k in range(3, len(pts) - 1, every):
                p = pts[k]; az = rng.uniform(0, 6.283)
                out = np.array([math.cos(az), 0.15, math.sin(az)])
                for j in range(count):
                    off = (0.10 + 0.20 * (j == 0)) * size
                    a2 = az + (0 if j == 0 else (0.95 if j == 1 else -0.95))
                    q = p + out * 0.12 * size + np.array([math.cos(a2), 0, math.sin(a2)]) * off * (0.4 if j else 0.5)
                    hgt = max(q[1] - root_y, 0)
                    # the leaf's length runs along +z in its own space: turn it to point along a2
                    leaves.append([*q, size * rng.uniform(0.8, 1.2), math.atan2(math.cos(a2), math.sin(a2)), rng.uniform(-0.1, 0.55), rng.uniform(-0.4, 0.4), rng.uniform(0.02, 1),
                                   0.010 * hgt ** 1.3, phase, 0, 0, *glow_at, glow_t0, *glow_col, glow_dur])

        # the hero: one tall cane on the island, a second with a small bud, leaves below the flower
        lean = np.array(hero["lean"], float)
        root = np.array([H[0] + 0.30, float(self.ground_at(H[0] + 0.30, H[2] - 0.25)) - 0.05, H[2] - 0.25])
        a = kit.unit([lean[0], 1, lean[1]])
        p2 = H - a * 0.9; pts = bezier(root, root + (H - root) * np.array([0.3, 0.4, 0.3]), p2, H - a * 0.16, 16)
        V, T = kit.tube(pts, np.linspace(0.062, 0.040, 16), 8, STEM); V[:, 6] = 0.0; V[:, 7] = 0.0
        solid.append((V, T)); solid.append(self._swayed(orient(hip, a, H, 1.0), 0.0, 0.0))
        hglow = np.array(hero["glow"], float)
        hrows = self.petals(hero["petals"], H, 1.0, lean, -999.0, 1.0, hero["colour"], hero["colour_in"], 1.0, hglow, (0.0, 0.0), 0, 1.0, rng, crease_toward=hero["crease_toward"])
        self.n_hero = len(hrows)
        heart = H + a * 0.30
        self.blooms.append(dict(at=heart, size=1.0, glow=hglow, t0=-999.0, dur=1.0, maxb=1.0, light=0))
        leafy(pts[:-2], 0.0, root[1], heart, -999.0, hglow, 1.0, 0.46, every=2, count=5)
        # the coloured roses and the rest of the garden
        n = self.height.shape[0]
        named = {h["name"]: h for h in self.cfg.get("heroes", [])}
        sites = [(np.array(h["at"], float), h) for h in self.cfg.get("heroes", [])]
        cand = rng.uniform(-g["reach"], g["reach"], (6000, 2))
        cand = cand[(cand[:, 1] < g["front"]) | (np.abs(cand[:, 0]) > g["pool"] + 4)]
        gh = self.ground_at(cand[:, 0], cand[:, 1]); dc = np.hypot(cand[:, 0], cand[:, 1])
        cand = cand[(gh > 0.30) & (dc > g["pool"] - 1) & (dc < g["reach"]) & (self.hedge_at(cand[:, 0], cand[:, 1]) < 0.05)]
        for c in cand:
            if len(sites) >= g["bushes"] + len(named):
                break
            p3 = np.array([c[0], 2.5, c[1]])
            if np.min(np.linalg.norm(path - p3, axis=1)) < g["clear"]:
                continue
            if any(np.hypot(c[0] - s[0][0], c[1] - s[0][-1]) < g["apart"] for s in sites):
                continue
            sites.append((c, None))
        k0 = 1 + len(named)
        for x0, z0, r, hh in g["islands"][k0:k0 + g["isles"]]:           # small islands in the pool, each with its own rose bush
            sites.append((np.array([x0, z0]), None))
        for x0, z0, r, hh in g["islands"][k0 + g["isles"]:]:             # islands by the camera's way: canes, buds, frosted leaves
            sites.append((np.array([x0, z0]), "near"))
        self.names = {}
        wave_list = self.cfg.get("answers", [])
        for si, (c, h) in enumerate(sites):
            x, z = c[0], c[-1]; y0 = float(self.ground_at(x, z)) - 0.05; phase = rng.uniform(0, 6.283)
            near = isinstance(h, str); big = isinstance(h, dict)
            ncane = 3 if near else int(rng.integers(3, 6)); nbloom = 1 if big else (1 if near else int(rng.integers(1, 4)))
            mass = []
            for k in range(ncane):
                root = np.array([x + rng.uniform(-0.25, 0.25), y0, z + rng.uniform(-0.25, 0.25)])
                az = rng.uniform(0, 6.283); Hh = rng.uniform(1.7, 3.6) * (0.75 if near else 1.0); out = rng.uniform(0.12, 0.42) * Hh
                if big and k == 0:
                    Hh = h["height"]; out = 0.25; az = h.get("toward", 1.57)
                tip = root + np.array([math.cos(az) * out, Hh, math.sin(az) * out])
                pts, ln = cane(root, tip, phase, rng.uniform(0.030, 0.045), 0.8)
                if k < nbloom:
                    scale = h["size"] if (big and k == 0) else rng.uniform(0.52, 0.86) * (0.6 if near else 1.0)
                    aa = kit.unit([ln[0], 1, ln[1]]); base = tip + aa * 0.16 * scale
                    d = math.hypot(base[0] - H[0], base[2] - H[2])
                    if big and k == 0:
                        col = np.array([0.86, 0.86, 0.84]); e = rgb(NINE[h["colour"]]); glow = 0.75 * e / e.max() + np.array([0.25, 0.17, 0.10]); t0 = h["lit"]; light = h["light"]
                        self.names[h["name"]] = len(self.blooms)
                    else:
                        col = np.array(SOFT[int(rng.integers(0, len(SOFT)))]); glow = 0.45 * col / col.max() + np.array([0.55, 0.30, 0.10]); light = -1
                        t0 = 1e6
                        for w in wave_list:
                            if d <= w.get("reach", 1e9) and d >= w.get("from_r", 0.0):
                                t0 = min(t0, w["t"] + (d - w.get("from_r", 0.0)) / w["speed"] + rng.uniform(0, w.get("scatter", 1.5)))
                        if near:
                            t0 = g.get("near_open", 1e6) + rng.uniform(0, 4)
                    dur = 3.6 if (big and k == 0) else rng.uniform(5.0, 9.0); maxb = 0.95 if (big and k == 0) else rng.uniform(0.72, 1.0)
                    sway = (0.010 * max(base[1] - y0, 0) ** 1.3, phase)
                    rows.append(self.petals(g["petals"], base, scale, ln, t0, dur, col, col * np.array([0.92, 0.70, 0.72]), maxb, glow, sway, light, 0.0, rng))
                    solid.append(self._swayed(orient(hip, aa, base, scale), phase, sway[0]))
                    ht = base + aa * 0.30 * scale
                    self.blooms.append(dict(at=ht, size=scale, glow=glow, t0=t0, dur=dur, maxb=maxb, light=light))
                    leafy(pts, phase, y0, ht, t0, glow, -dur if light > 0 else dur, rng.uniform(0.36, 0.52))
                else:
                    b = self.blooms[-1] if len(self.blooms) > 1 else self.blooms[0]
                    leafy(pts, phase, y0, b["at"], b["t0"], b["glow"], -b["dur"] if b["light"] > 0 else b["dur"], rng.uniform(0.36, 0.52))
            # the body of the bush: a mound of leaves round the feet of its canes
            b = self.blooms[-1]; wide = 0.5 if near else rng.uniform(0.8, 1.3); tall = 0.8 if near else rng.uniform(1.1, 1.9)
            for _ in range(g["bush_leaves"] // (3 if near else 1)):
                az = rng.uniform(0, 6.283); el = rng.uniform(0.05, 1.5); rr = rng.uniform(0.55, 1.0)
                q = np.array([x + math.cos(az) * math.cos(el) * wide * rr, y0 + 0.1 + math.sin(el) * tall * rr, z + math.sin(az) * math.cos(el) * wide * rr])
                leaves.append([*q, rng.uniform(0.34, 0.56), math.atan2(math.cos(az), math.sin(az)) + rng.uniform(-0.8, 0.8), rng.uniform(-0.3, 0.7), rng.uniform(-0.6, 0.6), rng.uniform(0.02, 1),
                               0.010 * max(q[1] - y0, 0) ** 1.3, phase, 0, 0, *b["at"], b["t0"], *b["glow"], -b["dur"] if b["light"] > 0 else b["dur"]])
        inst = np.concatenate(rows).astype("f4"); self.n_petals = len(inst)
        fmt = ("4f 4f 4f 4f 4f 4f", "ia", "ib", "ic", "id", "ie", "ig")
        hp = hero.get("mesh", [25, 41]); gp = g.get("mesh", [9, 13])
        self.hero_petals = stage.mesh(self.p_petal, petal_grid(*hp), (hrows.astype("f4"), *fmt))
        self.garden_petals = stage.mesh(self.p_petal, petal_grid(*gp), (inst, *fmt))
        L = np.array(leaves, "f4"); self.n_leaves = len(L)
        self.leaves = stage.mesh(self.p_leaf, leaflet(), (L, "4f 4f 4f 4f 4f", "la", "lb", "lc", "ld", "le"))
        self.solid = stage.mesh(self.p_solid, kit.join(solid))
        # the three coloured roses are lights 1 to 3; the hero's heart is light 0
        self.light_of = {b["light"]: i for i, b in enumerate(self.blooms) if b["light"] >= 0}

    @staticmethod
    def _swayed(mesh, phase, amp):
        V = mesh[0].copy(); V[:, 6] = phase; V[:, 7] = amp
        return V, mesh[1]

    # ---- the ribbon
    def build_ribbon(self, stage):
        r = self.cfg["ribbon"]; n = r.get("points", 700)
        path = kit.curve(np.array(r["path"], float), n)
        for _ in range(3):                                           # ease the corners of the drawn line
            path[1:-1] = 0.25 * path[:-2] + 0.5 * path[1:-1] + 0.25 * path[2:]
        tan = np.gradient(path, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        side = np.cross(tan, [0, 1, 0]); side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6)
        nrm = np.cross(side, tan)
        s = np.linspace(0, 1, n); tw = r.get("twist", 9.0) * s * 6.283 + 0.6 * np.sin(s * 31)
        sd = side * np.cos(tw)[:, None] + nrm * np.sin(tw)[:, None]; nm = -side * np.sin(tw)[:, None] + nrm * np.cos(tw)[:, None]
        x = np.linspace(-1, 1, 7); w = r["width"] * (0.75 + 0.25 * np.sin(s * 47))
        P = path[:, None, :] + sd[:, None, :] * (x[None, :, None] * w[:, None, None]) + nm[:, None, :] * ((x[None, :, None] ** 2 - 0.4) * 0.22 * w[:, None, None])
        uv = np.stack(np.broadcast_arrays(s[:, None], x[None, :]), axis=-1)
        V, T = kit.sheet(P, 0, uv=uv)
        self.ribbon = stage.mesh(self.p_ribbon, (V, T)); self.rib_path = path

    # ---- the petals that become the emblem
    def build_flyers(self, stage):
        from p3d import brand
        sh = self.cfg["shapes"]; m = sh["count"]; rng = np.random.default_rng(31); c = np.array(sh["centre"], float)
        ahead = [b for b in self.blooms if b["at"][2] < sh.get("ahead_of", 1e9) and np.linalg.norm(b["at"] - c) < sh.get("within", 40)]
        w = np.array([b["size"] ** 2 for b in ahead]); w[0] *= sh.get("hero_share", 6.0)
        who = rng.choice(len(ahead), m, p=w / w.sum())
        home = np.array([ahead[i]["at"] for i in who]) + rng.normal(0, 0.25, (m, 3)) * np.array([ahead[i]["size"] for i in who])[:, None]
        pts = brand.logo_points(n=6000, seed=7)
        pick = rng.choice(len(pts["x"]), m, replace=False, p=pts["weight"] / pts["weight"].sum())
        emblem = np.stack([pts["x"][pick], pts["y"][pick], rng.normal(0, 0.012, m)], axis=1) * sh["emblem_height"]
        ecol = np.asarray(pts["rgb"], float)[pick]
        if ecol.max() > 1.5: ecol = ecol / 255.0
        o_home = np.argsort(home[:, 0]); o_emb = np.argsort(emblem[:, 0])       # pair them left to right so no petal crosses the picture
        es = np.empty((m, 3)); ec = np.empty((m, 3)); es[o_home] = emblem[o_emb]; ec[o_home] = ecol[o_emb]
        dist = np.linalg.norm(home - self.blooms[0]["at"], axis=1)
        delay = dist / sh.get("speed", 9.0) + rng.uniform(0, sh.get("spread", 2.0), m)
        own = np.array(SOFT)[rng.integers(0, len(SOFT), m)]; own[who == 0] = self.g["hero"]["colour"]
        inst = np.concatenate([home, np.full((m, 1), sh["petal"]) * rng.uniform(0.8, 1.25, (m, 1)), c + es, delay[:, None], ec ** 2.2, rng.uniform(0.02, 1, (m, 1)), own, np.zeros((m, 1))], axis=1)
        self.flyers = stage.mesh(self.p_fly, petal_grid(5, 8), (inst.astype("f4"), "4f 4f 4f 4f", "fa", "fb", "fc", "fd")); self.n_fly = m

    def setup_words(self, stage):
        from p3d import brand
        L = self.letters = lettering.Lettering(stage)
        u,v=np.meshgrid(np.linspace(-1,1,192),np.linspace(-1,1,108))
        light=np.exp(-1.3*(u+.4)**2-1.8*(v+.10)**2)
        field=np.zeros((108,192,4),"u1")
        field[:,:,:3]=np.array([14,12,30])+light[:,:,None]*np.array([36,18,20])
        field[:,:,3]=255
        self.card_field=L.picture(field,1080)
        cols = {"cream": (1.0, 0.93, 0.80), "white": (1.0, 0.98, 0.94), "gold": (1.0, 0.76, 0.36), "ink": (0.02, 0.04, 0.16), "coral": (1.0, 0.45, 0.36)}
        for i, (name, h) in enumerate(zip(NAMES, NINE)):
            c = rgb(h); cols[name.lower()] = tuple(0.92 * c / c.max() * 0.85 + 0.12)
        logo = brand.logo_rgba(height=int(520 * L.k))
        self.blocks = {}
        for spec in self.cfg.get("words", []):
            b = lettering.Block(L, spec, cols, {"emblem": logo})
            if "glint" in spec: b.spec["_glint"] = cols[spec["glint"]]
            self.blocks[spec["id"]] = b
        self.emblem = L.picture(logo, 1.0)

    # ---- the values of a moment
    def pulse(self, t):
        hits = self.cfg.get("hits", [])
        return float(sum(h[1] * math.exp(-(t - h[0]) / 0.35) for h in hits if 0 <= t - h[0] < 2.5))

    def bloom_level(self, b, t, hero_glow, garden_glow):
        if b["t0"] < -900:
            return hero_glow
        x = min(max((t - b["t0"]) / b["dur"], 0.0), 1.0); x = x * x * (3 - 2 * x)
        return (float(self.look("coloured", t)) if b["light"] > 0 else garden_glow) * float(kit.smooth(0.15, 1.0, x))

    def values(self, t):
        L, k = self.look, self.cfg["sky"]
        el = math.radians(L("sun_height", t)); az = math.radians(k["sun_turn"])
        sun = (math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el))
        hero_glow = float(L("glow", t)); garden = float(L("garden", t)); pulse = self.pulse(t)
        lights = np.zeros((4, 4), "f4"); lcol = np.zeros((4, 3), "f4")
        for num, i in self.light_of.items():
            b = self.blooms[i]; lvl = self.bloom_level(b, t, hero_glow, garden) * (1 + 0.18 * pulse)
            lights[num] = (*b["at"], k["light_fall"][0 if num == 0 else 1]); lcol[num] = b["glow"] * lvl * k["light_gain"][0 if num == 0 else 1]
        lcol[1]*=.52; lcol[2:]*=1.3
        waves = np.zeros((4, 4), "f4"); wcol = np.zeros((4, 4), "f4"); wcol[:, 3] = 1.0
        act = [w for w in self.cfg.get("waves", []) if w["t"] - 0.5 <= t <= w["t"] + w.get("lasts", 14.0)]
        for i, w in enumerate(sorted(act, key=lambda w: -w["t"])[:4]):
            at = self.blooms[self.names[w["from"]]]["at"] if "from" in w else np.array(w["at"], float)
            waves[i] = (*at, w["t"]); wcol[i] = (*(rgb(NINE[w["colour"]]) / rgb(NINE[w["colour"]]).max() * w.get("gain", 1.0)), w["speed"])
        rip = np.zeros((6, 4), "f4")
        rl = [r for r in self.cfg.get("ripples", []) if r[0] <= t <= r[0] + 16.0]
        for i, r in enumerate(sorted(rl, key=lambda r: -r[0])[:6]):
            rip[i] = (r[2] if len(r) > 2 else self.hero[0], r[3] if len(r) > 3 else self.hero[2], r[0], r[1])
        # Cool twilight in the garden, with a warmer fill on petals and paths.
        def twilight(channel, minimum):
            return tuple(np.maximum(L(channel,t),minimum))
        return {"t": t, "moonGain": max(1.1,float(L("moon",t))), "sunGain": float(L("sun",t)),
                "night": float(L("night",t)), "dawn": max(.24,float(L("dawn",t))),
                "haze": float(L("haze", t)), "mist": float(L("mist", t)), "frost": float(L("frost", t)), "cloud": float(L("cloud", t)),
                "MOON": tuple(kit.unit(k["moon_toward"])), "moonCol": tuple(k["moon_colour"]), "SUN": sun, "sunCol": tuple(L("sun_colour", t)),
                "skyTop": twilight("sky_top",(.022,.045,.12)), "skyLow": twilight("sky_low",(.12,.16,.26)), "hazeCol": tuple(L("haze_colour", t)), "ambCol": twilight("ambient",(.075,.091,.148)),
                "heroBloom": float(L("bloom", t)), "heroGlow": hero_glow, "gardenGlow": garden, "colourGlow": float(L("coloured", t)), "pulse": pulse,
                "mend": float(L("mend", t)), "ringGain": float(L("ring", t)), "ringR": float(L("ring_r", t)),
                "sweepPos": float(L("sweep", t)), "sweepGain": float(L("sweep_gain", t)),
                "ribHead": float(L("rib_head", t)), "ribTail": float(L("rib_tail", t)), "ribCol": tuple(self.cfg["ribbon"]["colour"]),
                "flyT": self.cfg["shapes"]["fly_at"], "flyDur": self.cfg["shapes"]["fly_takes"], "actors": float(L("actors", t)),
                "ext": EXT, "_lights": lights, "_lcol": lcol, "_waves": waves, "_wcol": wcol, "_rip": rip}

    def lens(self, t, aspect, jitter):
        tr = self.track
        return kit.Lens(tr("pos", t), tr("look", t), tr("fov", t), tr("focus", t), tr("blur", t), aspect,
                        roll=tr("roll", t), near=0.08, far=900.0, jitter=(0,0))

    def place(self, where):
        return self.blooms[self.names[where]]["at"] if isinstance(where, str) else (self.blooms[0]["at"] if where is None else np.array(where, float))

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx; v = self.values(t); lv = kit.lens_values(lens, mirror)
        arrays = {k: v.pop(k) for k in ("_lights", "_lcol", "_waves", "_wcol", "_rip")}
        res = (stage.W, stage.H)
        for p in (self.p_sky[0], self.p_petal, self.p_leaf, self.p_solid, self.p_water, self.p_ribbon, self.p_fly):
            kit.put(p, res=res, skyFocus=lens.focus, **v, **lv)
            for name, key in (("lights", "_lights"), ("lightCol", "_lcol"), ("waves", "_waves"), ("waveCol", "_wcol"), ("rip", "_rip")):
                if name in p: p[name].write(arrays[key].tobytes())
        C.disable(gl.DEPTH_TEST)
        self.p_sky[1].render(vertices=3)
        C.enable(gl.DEPTH_TEST)
        self.ground.render(); self.solid.render(); self.beds.render(); self.arcades.render()
        self.gift.draw(t,lv,mirror,max(v["moonGain"],v["sunGain"]), stage.H/(2*lens.tan))
        self.leaves.render(instances=self.n_leaves)
        self.garden_petals.render(instances=self.n_petals)
        self.hero_petals.render(instances=self.n_hero)
        if v["ribHead"] > v["ribTail"] + 1e-4:
            self.ribbon.render()
        if v["actors"] > 0.002 and t >= v["flyT"]:
            self.flyers.render(instances=self.n_fly)
        if mirror > 0:
            stage.mirror_tex.use(1); self.ground_tex.use(2)
            kit.put(self.p_water, reflTex=1, groundTex=2)
            self.water.render()
        # light in the air
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = C.fbo; target.depth_mask = False
        look = self.cfg["sky"]; L = self.look
        spots = []
        for b in self.blooms:
            lvl = self.bloom_level(b, t, v["heroGlow"], v["gardenGlow"]) * (1 + 0.18 * v["pulse"])
            if lvl > 0.004:
                spots.append((*b["at"], b["size"] * look["halo_size"], *b["glow"], lvl * look["halo"]))
        if v["ribHead"] > v["ribTail"] + 1e-4 and v["ribHead"] < 0.999:
            hp = self.rib_path[min(int(v["ribHead"] * (len(self.rib_path) - 1)), len(self.rib_path) - 1)]
            spots.append((*hp, 1.5, 1.0, 0.55, 0.40, 0.9))
        gl_ = float(L("globe", t))
        if gl_ > 0.003:
            sh = self.cfg["shapes"]; gc = np.array(sh["centre"], float) + np.array(sh.get("globe", [0, 0, 0]), float) * sh["emblem_height"]
            spots.append((*gc, sh["emblem_height"] * 1.1, 1.0, 0.86, 0.62, gl_))
        if spots:
            self.spot_buf.write(np.array(spots, "f4").tobytes())
            kit.put(self.p_spot, **lv)
            self.spots.render(gl.TRIANGLES, vertices=6, instances=len(spots))
        C.enable(gl.PROGRAM_POINT_SIZE)
        px = stage.H / (2 * lens.tan)
        gg = float(L("gather", t))
        if gg > 0.003 and mirror > 0:
            kit.put(self.p_gather, centre=tuple(self.blooms[0]["at"]), pxScale=px, gatherGain=gg, reachR=look["gather_reach"], tone=tuple(look["gather_colour"]), t=t, **lv)
            self.gather.render(gl.POINTS, vertices=self.n_gather)
        for c in self.cfg.get("comets", []):
            if c["t"] - 0.1 <= t <= c["t"] + c["takes"] + c.get("life", 2.2) * 1.4:
                a, b = self.place(c.get("from")), self.place(c["to"])
                mid = (a + b) / 2 + np.array(c.get("lift", [0, 0.25 * np.linalg.norm(b - a), 0]))
                kit.put(self.p_spark, mode=0.0, p0=tuple(a), p1=tuple(mid), p2=tuple(b), t0=c["t"], dur=c["takes"], life=c.get("life", 2.2),
                        spread=c.get("spread", 0.25), pxScale=px, tone=tuple(np.array(c["tone"]) * c.get("gain", 1.0)), fade=1.0, t=t, **lv)
                self.sparks.render(gl.POINTS, vertices=self.n_sparks)
        for b in self.cfg.get("bursts", []):
            if b["t"] <= t <= b["t"] + b.get("life", 3.0) + 0.2:
                kit.put(self.p_spark, mode=1.0, p0=tuple(self.place(b.get("at"))), t0=b["t"], life=b.get("life", 3.0), spread=b.get("speed", 3.0),
                        pxScale=px, tone=tuple(np.array(b["tone"]) * b.get("gain", 1.0)), fade=1.0, t=t, **lv)
                self.sparks.render(gl.POINTS, vertices=int(self.n_sparks * b.get("share", 1.0)))
        if mirror > 0:
            kit.put(self.p_dust, pxScale=px, focus=lens.focus, blurPx=lens.blur * 0.01 * stage.H * 0.5, level=1.0,
                    dustCol=tuple(L("dust_colour", t)), dustGain=float(L("dust", t)), fade=1.0, t=t, **lv)
            self.dust.render(gl.POINTS, vertices=self.n_dust)
        C.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        self.silk.draw(self,lens,t,mirror)
        target.depth_mask = True; C.disable(gl.BLEND)

    def air(self, stage, lens, t):
        gain = float(self.look("rays", t))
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
        if t>=sh["card_at"]:
            fade=kit.smooth(sh["card_at"],208.5,t)
            L.put(self.card_field,0,0,alpha=float(fade),w=1920,h=1080)
        show = kit.smooth(sh["mark_at"], sh["mark_at"] + sh["mark_takes"], t)
        if show > 0:
            # the emblem stands where the petals made it, then rises to its place on the end card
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
        for b in self.blocks.values():
            b.draw(t, self.blocks)

    def grade(self, t):
        return {"exposure": self.track("exposure", t)}

if __name__ == "__main__":
    kit.render("s02", Rose)
