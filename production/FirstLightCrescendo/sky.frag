#version 330
in vec2 uv;out vec4 c;uniform vec3 fw,rt,up,originDir;uniform float lens,time,power,finale,room;
float h(vec3 v){return fract(sin(dot(v,vec3(33.42,97.59,64.33)))*42758.5);}
float noise(vec3 p){vec3 i=floor(p),a=fract(p);a=a*a*(3.-2.*a);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),a.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),a.x),a.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),a.x),mix(h(i+vec3(0,1,1)),h(i+1.),a.x),a.y),a.z);}
float fb(vec3 p){return noise(p)*.55+noise(p*2.06+1.)*.26+noise(p*4.11+2.)*.13+noise(p*8.3+4.)*.06;}
uniform float amp,stageColor;uniform vec3 bandColor,rimColor;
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

void main(){vec2 pp=uv*2.-1.;vec3 r=normalize(fw+lens*(rt*pp.x*1.77778+up*pp.y));float f=fb(r*3.9+vec3(.2,time*.002,2.5));float swirl=fb(r*7.3+f*2.+vec3(1.,.3,2.));
 float milky=exp(-abs(r.y+.34*r.x+.09+.24*sin(r.z*4.+f*2.3))*4.4);
 vec3 neb=mix(vec3(.0018,.004,.017),vec3(.023,.038,.104),f);
 neb+=milky*pow(swirl,2.6)*mix(vec3(.16,.38,.60),vec3(.66,.18,.34),f);
 vec3 origin=normalize(originDir);float dist=acos(clamp(dot(r,origin),-1.,1.));float ang=atan(dot(r,up)-dot(origin,up),dot(r,rt)-dot(origin,rt));
 float rays=.20+.80*pow(.5+.5*sin(ang*17.+.6*sin(ang*5.)+time*.018),8.);
 float inner=exp(-dist*dist*36.);float f2=finale*finale;
 neb+=(.06+.42*power+1.9*f2)*exp(-dist*(5.2-2.3*finale))*vec3(1.,.54,.19)*(.40+swirl*.75);
 neb+=(.12*power+f2*1.40)*rays*exp(-dist*2.9)*vec3(1.,.70,.41);
 float cloud=pow(max(.04,swirl),1.6)*(.36+.64*milky);
 neb+=f2*cloud*mix(vec3(.48,.85,1.38),vec3(1.64,.78,.63),f);
 neb+=inner*vec3(1.0,.84,.54)*(.10*power+1.5*f2);
 if(room>.5)neb*=.69;
 neb+=.37*lightCurtains(r,time,swirl,amp)*(1.+.42*room+.62*finale);if(room>.5)neb*=.46;else neb*=.82+.18*finale;neb+=stageColor*milky*(bandColor*(.14+.24*swirl)+rimColor*.12*swirl*swirl);c=vec4(neb,1.);}
