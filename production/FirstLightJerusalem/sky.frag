#version 330
in vec2 uv;out vec4 c;uniform vec3 fw,rt,up,originDir;uniform float lens,time,power,finale,room;
float h(vec3 v){return fract(sin(dot(v,vec3(33.42,97.59,64.33)))*42758.5);}
float noise(vec3 p){vec3 i=floor(p),a=fract(p);a=a*a*(3.-2.*a);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),a.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),a.x),a.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),a.x),mix(h(i+vec3(0,1,1)),h(i+1.),a.x),a.y),a.z);}
float fb(vec3 p){return noise(p)*.55+noise(p*2.06+1.)*.26+noise(p*4.11+2.)*.13+noise(p*8.3+4.)*.06;}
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
 c=vec4(neb,1.);}
