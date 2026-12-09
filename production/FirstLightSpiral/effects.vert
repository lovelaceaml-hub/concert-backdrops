#version 330
in vec4 seed;uniform mat4 vp;uniform vec3 eye,focus;uniform float time,travelTime,hit,treble,swelling,power,passage,reveal,arrival,launch,pixels;
out vec3 light;out float streak;

uniform float radius0,angle0;
vec3 bend(vec3 v){
 float r=max(14.,radius0+v.z/length(vec2(1.,2.05)));
 float theta=angle0+2.05*log((r+13.05)/(radius0+13.05));vec2 radial=vec2(cos(theta),sin(theta));
 vec2 back=normalize(radial+2.05*r/(r+13.05)*vec2(-radial.y,radial.x));
 vec2 xz=r*radial+v.x*vec2(back.y,-back.x);return vec3(xz.x,v.y,xz.y);
}
void main(){
 float trail=float(gl_VertexID%5)/4.,family=seed.w;vec3 p;float gain=0.,size=1.;float pi=3.141593;
 if(family<.72){
   // Fine filaments follow the actual route; every point is a short moving train of sparks.
   float raw=seed.x*98.+travelTime*(1.1+seed.y*1.2)-eye.z+trail*(.05+.43*passage);
   float depth=mod(raw,98.);float z=eye.z+6.-depth;
   float q=(14.4-z)/17.;float center=1.7*sin(.9*q)+.72*sin(1.81*q+.3);
   float strand=floor(seed.z*13.);float a=q*.73+strand*.483+seed.y*.32+.11*sin(q*2.);
   float rad=(5.2+2.7*seed.y+.48*sin(strand+q*1.2))*(1.+.16*swelling);
   p=vec3(center+rad*cos(a),2.25+.8*sin(q*.72)+rad*.53*sin(a),z);
   float packet=pow(.5+.5*cos(depth*.25+travelTime*.8+strand*.53),5.);
   gain=(.05+.70*packet)*(.23+.84*power)*(.34+1.1*hit+.56*passage+.35*swelling)*smoothstep(0.,4.,depth)*(1.-smoothstep(67.,97.,depth));
   size=1.0+4.0*pow(seed.y,5.)+2.1*treble;
 }else if(family<.91){
   // Threads of molten light orbit the featured object and spiral inward during the reveal.
   float spin=time*.65+seed.x*2.*pi+trail*.055;
   float rad=(2.95+.40*seed.y)*(1.-.68*reveal)+.27*sin(seed.z*18.+spin*2.);
   float a=spin+seed.y*.5;vec3 ring=vec3(rad*cos(a),rad*.63*sin(a),rad*.46*sin(a+.7));
   p=focus+ring+vec3(0.,(seed.z-.5)*.6,0.);
   gain=(.55*arrival+.94*sin(clamp(reveal,0.,1.)*pi))*(.54+.46*hit)*pow(.5+.5*sin(a*3.+seed.z*2.),2.)*(1.-smoothstep(.98,1.,reveal));
   size=1.2+4.1*pow(seed.z,3.);
 }else{
   // A wave leaves the award on the departure accent and runs down the corridor.
   float a=seed.x*2.*pi,age=clamp(launch,0.,1.);
   float r=(.6+9.*age)*(1.+.06*sin(5.*a));
   p=focus+vec3(r*cos(a),r*.69*sin(a),-.5-21.*age+seed.y*.7+trail*.23);
   gain=sin(age*pi)*(.8+hit)*(.60+.4*seed.z);size=1.4+3.0*seed.y;
 }
 vec4 clip=vp*vec4(bend(p),1.);gl_Position=clip;
 light=mix(mix(vec3(.21,1.1,1.08),vec3(.48,.36,1.3),.5+.5*sin(time*.13+seed.x)),mix(vec3(1.8,.96,.36),vec3(1.4,.42,.68),.5+.5*sin(time*.11+seed.y)),smoothstep(.24,.73,seed.z))*gain*(1.-.73*trail)*(.36+seed.y);
 light*=smoothstep(.62,3.4,clip.w);gl_PointSize=clamp(pixels/1080.*size*sqrt(12./max(2.,clip.w)),1.,19.);
 streak=seed.y;
}
