#version 330
in vec2 uv;out vec4 color;uniform vec3 fw,rt,up;uniform float lens,seconds,pulse,power,finale;uniform float breath,wind,rise;uniform sampler2D earth;
float h(vec3 s){return fract(sin(dot(s,vec3(41.7,81.31,126.9)))*43218.17);}
float noise(vec3 v){vec3 i=floor(v),a=fract(v);a=a*a*(3.-2.*a);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),a.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),a.x),a.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),a.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),a.x),a.y),a.z);}
float fb(vec3 v){return noise(v)*.54+noise(v*2.09+1.)*.26+noise(v*4.21+3.)*.13+noise(v*8.71)*.07;}
uniform vec3 ages,weights;
uniform float crescendo;
vec3 auroraSpectrum(float t){
 vec3 teal=vec3(.025,.68,.62),violet=vec3(.31,.09,.78),rose=vec3(.81,.11,.31),amber=vec3(1.,.47,.10);
 t=fract(t)*4.;
 if(t<1.)return mix(teal,violet,smoothstep(0.,1.,t));
 if(t<2.)return mix(violet,rose,smoothstep(1.,2.,t));
 if(t<3.)return mix(rose,amber,smoothstep(2.,3.,t));
 return mix(amber,teal,smoothstep(3.,4.,t));
}
float travellingPulse(float arc){
 vec3 phase=(vec3(arc)-ages*.61)/.105;
 vec3 fronts=exp(-phase*phase)*exp(-ages*.50);
 return dot(fronts,weights);
}
vec3 lightCurtains(vec3 direction,float clock,float grain,float lift){
 float az=atan(direction.z,direction.x);
 float fold=.23*sin(2.*az+clock*.044)+.105*sin(5.*az+grain*3.)+.29*(grain-.5);
 float h=direction.y-fold;
 float veil=exp(-abs(h-.16)*5.2)*(.28+.72*pow(.5+.5*cos(19.*az+5.*grain+clock*.13),2.));
 float pleat=exp(-abs(h-.12-.035*sin(12.*az+clock*.12))*20.);
 float wave=travellingPulse(.40+.42*direction.y+.19*sin(az+grain*4.));
 vec3 hue=auroraSpectrum(.55+.14*az+.57*grain+clock*.0021);
 return hue*((.045+.18*crescendo+.09*lift)*veil+pleat*(.026+.085*lift)+wave*(.20+.64*crescendo)*(veil+.65*pleat))+
        mix(vec3(.03,.045,.11),vec3(.20,.095,.04),grain)*crescendo*(.28+grain*.72);
}

void main(){
 vec2 p=uv*2.-1.;vec3 r=normalize(fw+lens*(p.x*1.77778*rt+p.y*up));vec3 s=r*3.3+vec3(2.+seconds*.0012,.9,1.);
 float d=fb(s),striae=fb(s*1.8+vec3(d,1.4*d,1.)),band=exp(-abs(r.y+.14*r.x+(.50-d)*.80)*2.6);
 vec3 neb=vec3(.0017,.0030,.014)+(.44+.56*band)*(.52+.48*power)*pow(max(.01,d),1.7)*vec3(.029,.049,.225);
 neb+=band*pow(striae,3.5)*vec3(.16,.072,.19);
 neb+=pow(max(0.,fb(s*1.4+4.)-.48)*2.,2.)*vec3(.18,.065,.13);
 vec3 mist=vec3(0.);float trans=1.;
 for(int ii=0;ii<7;ii++){
   float k=float(ii);vec3 w=r*(8.+3.25*k)+vec3(seconds*.009,0.,seconds*.004);
   float f=fb(w*.29+vec3(1.2,0.,.3));float band=dot(w,normalize(vec3(.53,.79,.30)))+2.6*sin(w.z*.23)+1.1*sin(w.x*.4);
   float density=exp(-band*band*.052)*smoothstep(.43,.74,f)*.29;
   mist+=trans*density*mix(mix(vec3(.041,.125,.39),vec3(.020,.27,.30),smoothstep(.37,.61,noise(w*.21+2.))),mix(vec3(.34,.085,.40),vec3(.50,.14,.18),noise(w*.24-1.)),smoothstep(.41,.66,noise(w*.20)));trans*=1.-density*.38;
 }
 neb=vec3(.0013,.003,.015)+.29*neb+mist*(.64+.48*power);
 float sun=pow(max(0.,dot(r,normalize(vec3(-.3,-.04,-1.)))),35.);
 neb+=sun*(.06+.13*power)*vec3(.38,.20,.24);
 // Translucent shells of luminous dust lift on sustained voices and split into strands on bright attacks.
 float arch=r.y-.18-.17*sin(3.6*r.x+.36*sin(seconds*.057))-.075*sin(7.*r.x+3.2*d+rise*.55);
 float filament=exp(-abs(arch)*14.)*(.38+.62*striae);
 float pleats=.46+.54*pow(.5+.5*cos(32.*r.x+6.*striae+seconds*.22),2.);
 neb+=filament*pleats*(.12+.52*breath*breath+.46*rise)*mix(vec3(.064,.095,.22),vec3(.21,.105,.12),wind);
 neb+=exp(-abs(arch-.045-.012*sin(22.*r.x))*37.)*(.014+.045*wind)*vec3(.42,.48,.76)*(.30+.70*rise);
 if(finale>.001){vec3 cc=vec3(.15,-1.03,-2.85);float rr=1.08;float b=dot(cc,r);float disc=b*b-dot(cc,cc)+rr*rr;
 if(disc>0.){vec3 n=normalize(r*(b-sqrt(disc))-cc);vec2 st=vec2(.5+atan(n.x,n.z)/6.283+seconds*.0007,.50-asin(clamp(n.y,-1.,1.))/3.14159);float rim=pow(max(0.,1.-abs(dot(n,r))),3.8);
 vec3 surface=pow(texture(earth,st).rgb,vec3(1.6))*(.09+.27*max(0.,dot(n,normalize(vec3(-.6,.8,.3)))))+rim*vec3(.19,.27,.51);neb=mix(neb,surface,finale);}
 }
 neb+=lightCurtains(r,seconds,striae,rise)+crescendo*mist*.95;color=vec4(neb,1.);
}
