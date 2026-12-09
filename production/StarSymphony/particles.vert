#version 330
in vec4 a;in vec4 b;
uniform mat4 vp;
uniform vec3 eye;
uniform float T,kind,energy,progress,activity,scalePx,beat,reveal,opening,spiral,age,focus,galaxyYaw;
out vec3 color;out float crossRay,rot;
const float TAU=6.2831853;
mat2 rot2(float x){return mat2(cos(x),-sin(x),sin(x),cos(x));}
void main(){
 float u=a.x,v=a.y,w=a.z,h=a.w;vec3 p;float mag=1.,lum=1.;
 vec3 gold=vec3(1.,.66,.28),white=vec3(.93,.91,1.),blue=vec3(.26,.52,1.);
 color=mix(blue,gold,smoothstep(.22,.70,h));if(h>.90)color=mix(white,vec3(.98,.48,.44),v*.7);
 crossRay=step(.94,h);rot=.23+.12*sin(v*6.);
 if(kind<.5){
  // Background shell and a deep field of foreground stars; each point has a stable birth time.
  float z=2.*v-1.,az=u*TAU;vec3 dir=vec3(sqrt(1.-z*z)*cos(az),z,sqrt(1.-z*z)*sin(az));
  float distance=mix(10.,184.,pow(w,.68));
  p=dir*distance;p.xz=rot2(T*.0009)*p.xz;
  float birth=smoothstep(0.,.027,progress-b.x);
  lum=birth*(.62+.38*sin(T*(.45+1.23*u)+w*71.))*(.49+.74*h);
  mag=(.80+1.60*pow(h,3.)+6.0*pow(h,18.)+17.*pow(h,75.))*(.84+12./distance);
 }else if(kind<1.5){
  // A luminous barred spiral: separate young clusters, central bulge and dust arms.
  float rad=.48+pow(u,.68)*12.0;float arm=floor(h*4.);
  float az=arm*TAU/4.+2.1*log(rad+.6)+T*.030+w*.35;
  az+=(v-.5)*(.34+.70*u);float height=(b.y-.5)*(.22+rad*.043);
  if(b.w>.85){rad=pow(u,1.8)*3.;az=v*TAU;height=(b.y-.5)*2.7*(1.-rad*.21);}
  p=vec3(rad*cos(az),height,rad*sin(az));p.yz=rot2(.25)*p.yz;p.xy=rot2(.20)*p.xy;
  p.xz=rot2(galaxyYaw)*p.xz;
  color=mix(vec3(1.,.51,.21),mix(vec3(.31,.52,1.),vec3(1.,.76,.45),smoothstep(.35,.69,h)),smoothstep(.3,4.,rad));
  lum=(.26+.68*b.z)*(.64+.36*sin(T*.86+w*29.))*reveal;
  mag=1.70+4.0*pow(b.z,5.)+21.*pow(b.z,50.);crossRay=step(.984,b.z);
 }else if(kind<2.5){
  // A river of starlight carries illuminated stave lines and grains in three dimensions.
  float k=fract(u+T*.012),line=floor(v*5.);
  float z=(.5-k)*46.,x=3.*sin(z*.155+T*.22)+1.55*sin(z*.19-T*.14);
  float y=1.32*sin(z*.195+T*.20)+.31*cos(z*.51-T*.11);
  float spread=.012+.12*pow(w,2.);
  p=vec3(x+(line-2.)*.34+spread*cos(h*TAU),y+.24*(line-2.)*sin(z*.18+T*.2)+spread*sin(h*TAU),z);
  color=mix(vec3(.76,.35,.12),vec3(1.,.83,.49),h);if(b.z>.78)color=vec3(.80,.82,1.);
  lum=(.55+.45*pow(.5+.5*cos(20.*k-T*2.1),4.))*reveal;
  mag=1.5+3.9*pow(h,12.)+9.*pow(h,55.);
 }else if(kind<3.5){
  // Comet trails describe large interlocking arcs around the leading musical line.
  float s=fract(T*(.032+.010*b.y)+b.x);
  float runner=s-u*.115;
  float ang=runner*TAU*1.12+b.y*TAU;
  float r=2.7+3.5*b.y+runner*4.8;
  p=vec3(cos(ang)*r,sin(ang)*r*.47+runner*3.-1.6,sin(ang)*r);
  p.xy=rot2(b.z*1.07-.5)*p.xy;p+=vec3(v-.5,w-.5,h-.5)*(.025+.22*u);
  color=mix(vec3(1.,.37,.16),vec3(.38,.56,1.),b.y);color=mix(color,white,h*.45);
  lum=reveal*(1.-u)*smoothstep(0.,.09,s)*smoothstep(1.,.87,s);
  mag=1.3+4.*pow(1.-u,3.)+10.*pow(1.-u,36.);crossRay=step(.985,1.-u);
 }else{
  // A supernova of note-born stars, each phalanx arriving on a separate phrase.
  float y=v*2.-1.,phi=w*TAU;vec3 d=vec3(sqrt(1.-y*y)*cos(phi),y,sqrt(1.-y*y)*sin(phi));
  float life=fract(u+age*.105+h*.08);float dist=life*(5.+14.*h);
  p=d*dist;
  if(T>193.19 && T<201.01){
   float t=max(0.,T-193.2);
   if(b.x<.68){
    float shell=floor(b.y*4.);float stage=max(0.,t-shell*.72);
    float rr=(.18+stage*(1.53+.18*shell))*(1.+.047*sin(phi*5.+shell*.7))+.115*(u-.5);
    vec3 wave=vec3(cos(phi)*rr,(v-.5)*(.32+.12*stage),sin(phi)*rr);
    wave.yz=rot2(.19+.095*shell)*wave.yz;wave.xy=rot2(.15)*wave.xy;
    p=wave;
   }
  }
  p.y+=.9; color=mix(vec3(1.,.54,.16),vec3(.60,.72,1.),h);
  lum=reveal*pow(1.-life*.72,2.)*smoothstep(0.,.15,life);
  mag=1.5+5.*pow(h,5.)+13.*pow(h,45.);
 }
 vec4 clip=vp*vec4(p,1.);gl_Position=clip;
 float par=clamp(10./max(clip.w,1.),.55,3.5);
 float blur=clamp(abs(clip.w-focus)/max(1.,clip.w)*.33,0.,2.2);
 gl_PointSize=clamp((mag*sqrt(par)+blur)*scalePx,1.,80.);
 color*=lum*(.86+.42*energy)/(1.+.13*blur);
 if(clip.w<.17||lum<.003)gl_Position=vec4(3.,3.,2.,1.);
}
