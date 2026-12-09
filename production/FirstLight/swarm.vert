#version 330
in vec4 a,b;
uniform mat4 vp;uniform float t,kind,birth,pulse,energy,dawn,scalePx,space,mir,viewGain,card,shape,focus,hit;
out vec3 rgb;out float flare,tilt,soft;
const float tau=6.2831853;
mat2 R(float a){return mat2(cos(a),-sin(a),sin(a),cos(a));}
vec3 lead(float s){float z=-28.+39.*sin(s*.091+.38);return vec3(4.3*sin(z*.043)+2.8*sin(z*.092+.6)+2.8*sin(s*.49),4.4+2.3*sin(s*.41)+.5*cos(s*.99),z);}
vec3 river(float u,float phase,float seed){
 float z=u*148.-98.;float x=4.3*sin(z*.043)+2.8*sin(z*.092+.6);
 float ang=z*.087+t*.21+phase;
 float rise=4.+8.*(.5+.5*sin(z*.067-t*.105));
 return vec3(x+cos(ang)*(.9+rise*.57),2.4+rise*(.55+.46*sin(ang))+.23*sin(z*.62+t+seed),z);
}
void main(){
 vec3 warm=vec3(1.,.60,.21),cool=vec3(.30,.62,1.),cream=vec3(1.,.89,.66);
 rgb=mix(cool,warm,smoothstep(.22,.68,a.w));if(a.w>.85)rgb=mix(cream,vec3(.99,.44,.43),b.w*.75);
 vec3 p;float px=1.,alpha=1.;flare=0.;tilt=.18+.10*sin(b.y*tau);soft=0.;
 if(kind<.5){
  float y=2.*a.x-1.,h=sqrt(1.-y*y),ang=a.y*tau;
  p=vec3(h*cos(ang),y,h*sin(ang))*(135.+210.*a.z);
  alpha=(.50+.5*a.w)*(.79+.21*sin(t*(.8+a.y)+a.z*81.))*smoothstep(-.02,.035,birth-b.x);
  px=1.25+3.*pow(a.w,4.)+18.*pow(a.w,35.);flare=smoothstep(.80,.98,a.w);
 }else if(kind<1.5){
  // Hundreds of distinct lights, first in small families, then gathered into a rising river.
  float lane=floor(a.y*9.);float u=fract(a.x-t*(.013+.0008*lane));
  p=river(u,lane*.71,a.w);p+=vec3(b.y-.5,b.z-.5,a.z-.5)*(1.1+4.4*a.z);
  float phase=.74+.26*sin(t*(1.2+a.z)+b.w*9.);
  alpha=smoothstep(-.002,.029,birth-b.x)*phase*(.65+.55*energy);
  px=6.+13.*a.w+23.*pow(a.w,6.);flare=.85;rgb=mix(rgb,cream,.22);
 }else if(kind<2.5){
  float lane=floor(a.y*9.),u=fract(a.x-t*.013);
  p=river(u,lane*.702,a.w);float dust=.085+.36*pow(a.z,3.);
  p+=vec3(b.y-.5,b.z-.5,a.z-.5)*dust*3.;
  float brush=.32+.68*pow(.5+.5*cos(u*tau*4.-t*1.25+lane*.76),4.);
  alpha=brush*(.34+.65*energy)*smoothstep(-.02,.06,birth-b.x);
  px=1.65+3.25*pow(a.w,5.)+5.*pow(a.z,21.);flare=step(.98,a.w);rgb=mix(warm,cream,.55*a.z);
  if(lane<2.)rgb=mix(cool,cream,.6*a.z);
 }else if(kind<3.5){
  float recent=t*.89;float trail=pow(a.x,1.5)*3.05;
  p=lead(recent-trail);
  p+=vec3(cos(a.y*tau),sin(a.y*tau),b.z-.5)*(.027+.48*trail)*pow(a.z,.64);
  alpha=pow(1.-a.x,1.48)*(.67+.46*energy);
  px=1.5+4.*pow(a.w,5.)+4.*pow(1.-a.x,14.);flare=step(.954,a.w);rgb=mix(vec3(1.,.43,.12),cream,1.-a.x*.77);
 }else if(kind<4.5){
  float recent=t*.89;
  p=lead(recent);float r=pow(a.x,1.95)*.55;float ang=t*.55+a.y*tau;
  p+=r*vec3(cos(ang),sin(ang)*.7,sin(a.z*tau));
  alpha=(1.-a.x)*.95+.11;px=2.+5.*pow(a.w,7.);flare=step(.98,a.w);
  if(gl_VertexID==0){p=lead(recent);px=105.;alpha=3.8;flare=1.;}
  rgb=mix(vec3(1.,.53,.19),vec3(1.,.96,.80),1.-a.x);
 }else if(kind<5.5){
  // A luminous globe-spanning embrace, nine sweeping lanes inclined at different angles.
  float lane=floor(a.y*9.),ang=a.x*tau+t*.105+lane*.54;
  float rad=5.35+.15*lane+.05*sin(ang*4.+t*.65);
  p=vec3(cos(ang)*rad,.0,sin(ang)*rad);
  p.yz=R(.10+.065*lane)*p.yz;p.xy=R((lane-4.)*.16+.29)*p.xy;
  p+=vec3(a.z-.5,b.z-.5,b.w-.5)*(.04+.10*a.w);
  alpha=(.26+.72*pow(.5+.5*cos(ang*3.-t*1.6+lane),3.))*(.55+.65*energy);
  rgb=mix(cool,cream,lane/8.);px=1.55+4.*pow(a.w,5.)+18.*pow(a.w,38.);flare=step(.95,a.w);
 }else if(kind<6.5){
  float y=a.x*2.-1.,ang=a.y*tau;vec3 dir=vec3(sqrt(1.-y*y)*cos(ang),y,sqrt(1.-y*y)*sin(ang));
  float rr=8.+pow(a.z,1.9)*76.;p=dir*rr; px=2.1+11.*pow(a.w,5.)+19.*pow(a.w,48.);flare=step(.82,a.w);
  alpha=(.42+.55*a.w)*(.75+.25*sin(t*(1.4+b.y)+b.w*20.))*smoothstep(-.02,.04,birth-b.x);
 }else if(kind<7.5){
  // Four luminous spiral arms. Each arm contains dark gaps, young stars, and a warm central bulge.
  float rad=.28+pow(a.x,.72)*19.,arm=floor(a.y*4.);float az=arm*tau/4.+2.05*log(rad+.45)+t*.031+(a.z-.5)*(.28+.62*a.x);
  p=vec3(rad*cos(az),(b.z-.5)*(.45+.058*rad),rad*sin(az));
  if(b.w>.87){rad=pow(a.x,1.7)*4.;az=a.y*tau;p=vec3(rad*cos(az),(b.y-.5)*(2.5-.4*rad),rad*sin(az));}
  p.yz=R(.31)*p.yz;p.xy=R(.19)*p.xy;
  rgb=mix(vec3(1.,.55,.20),mix(cool,cream,a.w),smoothstep(.4,4.8,rad));
  px=1.4+3.4*pow(a.w,4.)+14.*pow(a.w,30.);alpha=(.32+.72*b.z)*(.77+.23*sin(a.z*42.+t));flare=step(.93,a.w);
 }else if(kind<8.5){
  // Stars rise over the mountain pass and unfold as two broad wings of light.
  float side=a.x<.5?-1.:1.;float s=fract(2.*a.x),feather=floor(a.y*15.)/14.;
  float shaft=pow(s,.88);float f=feather;float root=.16+.70*f;
  float arch=sin(s*2.38+.04);float lift=1.6*sin(t*.29+s*4.);
  float x=29.*shaft+8.*sin(s*2.5)*f;
  float y=7.+14.*arch+8.7*shaft+lift-7.3*sin(s*3.14)*f+3.*sin(s*2.2+f*2.8)*s;
  p=vec3(side*x,y,-69.-10.*shaft-7.*f*shaft+2.*sin(s*6.+t*.22));
  p+=vec3(a.z-.5,b.z-.5,b.y-.5)*(.09+.50*s);
  rgb=mix(vec3(1.,.47,.12),mix(cream,cool,feather*.74),s);px=1.5+4.8*pow(a.w,6.)+23.*pow(a.w,65.);
  alpha=(.39+.47*pow(.5+.5*cos(s*27.-t*2.6+feather*2.),3.))*(.78+.7*energy);flare=step(.955,a.w);
 }else{
  // A mass of stars blooms high above the summits. Discrete curved streamers bend with gravity and wind.
  float lane=floor(a.y*128.);float jitter=fract(a.y*128.)-.5;
  float angle=lane*2.399963+floor(lane/11.)*.13;
  float el=.25+.72*fract(lane*.618034);float life=fract(t*.094+floor(lane/22.)*.162);
  float travel=sqrt(life)*(.28+.72*a.x);float R=(9.+18.*b.w)*travel;
  float sr=sqrt(1.-el*el);vec3 dir=vec3(sr*cos(angle),el,sr*sin(angle));
  p=vec3(0.,29.,-82.)+dir*R; p.y+=12.*travel-9.*travel*travel;
  p.x+=3.*sin(travel*3.+lane)*travel*travel;p+=vec3(a.z-.5,jitter,b.z-.5)*(.12+.60*travel);
  rgb=mix(vec3(.30,.66,1.),vec3(1.,.58,.18),fract(lane*.367));rgb=mix(rgb,cream,a.w*.54);
  px=1.8+5.*pow(a.w,4.)+32.*pow(a.w,45.);flare=smoothstep(.79,.98,a.w);
  alpha=(.34+.94*pow(a.x,4.))*smoothstep(0.,.14,life)*smoothstep(1.,.73,life)*(.77+.58*energy);
 }
 float camFade=1.;
 if(mir>.5){if(p.y<.05)camFade=0.;}
 vec4 clip=vp*vec4(p,1.);gl_Position=clip;
 float nearScale=kind<.5?1.:clamp(sqrt(16./max(.08,clip.w)),.54,3.3);
 px*=nearScale;float blur=clamp(abs(1.-focus/max(.1,clip.w))*.17,0.,2.2);soft=blur*.18;
 gl_PointSize=clamp(px*scalePx,1.,220.*scalePx);
 rgb*=viewGain*alpha*camFade*(1.+.15*pulse)/(1.+blur*.09);
 if(clip.w<.13||alpha*viewGain*camFade<.003)gl_Position=vec4(4.,4.,2.,1.);
}
