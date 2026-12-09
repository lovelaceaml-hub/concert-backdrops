#include <metal_stdlib>
using namespace metal;
struct Edit {float4 bounds;float inserted;float seconds;};
constexpr sampler lin(coord::normalized,address::clamp_to_edge,filter::linear);
float window(float t,float a,float b,float edge){return smoothstep(a,a+edge,t)*(1.-smoothstep(b-edge,b,t));}
float lum(float3 c){return dot(c,float3(.22,.67,.11));}
float2 koreanLight(float t){
 float2 origin=float2(.577,.459),cloud=float2(.515,.501),stone=float2(.462,.525);
 float2 p=mix(origin,cloud,smoothstep(49.,50.80,t));
 p=mix(p,stone,smoothstep(50.65,51.78,t));
 p.y+=.20*smoothstep(51.78,53.85,t);
 return p;
}
float4 piece(texture2d<float> atlas,float2 cell,uint i){
 if(any(cell<0.)||any(cell>1.))return 0.;
 return atlas.sample(lin,(cell+float2(i%2,i/2))*.5);
}
float3 paint(float3 base,float4 fg,float opacity){return mix(base,fg.rgb,fg.a*opacity);}
kernel void finishFrame(texture2d<float> picture [[texture(0)]],texture2d<float,access::write> output [[texture(1)]],
 texture2d<float> shot [[texture(2)]],texture2d<float> earth [[texture(3)]],texture2d<float> emblem [[texture(4)]],
 texture2d<float> type [[texture(5)]],texture2d<float> silhouette [[texture(6)]],constant Edit &e [[buffer(0)]],uint2 px [[thread_position_in_grid]]){
 float2 uv=(float2(px)+.5)/float2(output.get_width(),output.get_height()), aspect=float2(16./9.,1.);
 float3 c=picture.sample(lin,uv).rgb;
 float t=e.seconds;
 float corner=1.-(1.-smoothstep(.071,.092,uv.x))*window(uv.y,.785,.985,.027);
 if(t>120.8 && t<131.)corner*=1.-(1.-smoothstep(.29,.35,uv.x))*window(uv.y,.825,.960,.024);
 if(t>=47.72 && t<54.18){
  float2 p=koreanLight(t);float envelope=window(t,47.72,54.18,.65);
  float3 tint=mix(float3(1.,.69,.26),float3(.80,.87,1.),smoothstep(51.4,52.8,t));
  float haze=1.-.65*window(t,50.53,52.5,.55);
  float glow=0.;
  for(int j=0;j<9;j++){
   float f=float(j)/8.;float2 q=koreanLight(t-f*.35);
   float d=length((uv-q)*aspect);
   glow+=(.55*exp(-d*d/.000011)+.17*exp(-d*d/.00019))*(1.-.8*f)/4.;
  }
  float2 rel=(uv-p)*aspect;
  float spark=exp(-abs(rel.x)*750.-abs(rel.y)*78.)+exp(-abs(rel.y)*850.-abs(rel.x)*88.);
  c+=(1.-c)*tint*envelope*haze*(glow+.24*spark);
 }
 if(e.inserted>.5){
  float3 scene=shot.sample(lin,uv).rgb;
  float road=max(window(t,97.78,99.51,.35),window(t,117.09,126.04,.65));
  float warm=smoothstep(.009,.15,c.r-c.b);
  float lanemask=exp(-pow((uv.x-.51)/(.14+.22*uv.y),2.))*smoothstep(.53,.85,uv.y);
  c*=1.-road*warm*lanemask*.31*corner;
  if(e.bounds.y>.5)c*=1.-.76*silhouette.sample(lin,uv).r*e.bounds.x*corner;
  c+=(1.-c)*scene*e.bounds.x*corner*(t>148.67?1.20:.80);
 }
 if(t>185.92&&t<189.18){
  float v=window(t,185.92,189.18,.49);
  c*=1.-v*corner*(.22*smoothstep(.59,.89,uv.y)+.11*window(uv.y,.22,.58,.09)*window(lum(c),.26,.88,.15));
 }
 if(t>=197.2&&t<210.4){
  float l=lum(c);
  c*=1.-.055*window(t,197.2,201.8,1.4)*smoothstep(.33,.92,uv.y)*corner;
  float crest=smoothstep(201.77,203.44,t);
  float y=.804-.193*crest-.085*pow(min(1.,abs(uv.x-.5)*1.95),2.);
  float band=exp(-pow((uv.y-y)/.025,2.))*window(t,201.73,203.58,.26);
  float ridge=l-lum(picture.sample(lin,uv+float2(0,.005)).rgb);
  float terrace=smoothstep(.09,.57,l)*(.25+.75*smoothstep(.005,.10,ridge));
  c+=(1.-c)*float3(1.,.79,.47)*band*terrace*.73*corner;
  float section=window(t,206.08,210.4,.60),sweep=.16+.68*smoothstep(206.4,209.6,t);
  float brass=smoothstep(.03,.25,c.r-c.b)*smoothstep(.20,.57,l);
  c+=(1.-c)*float3(.99,.78,.40)*section*brass*exp(-pow((uv.x-sweep)/.19,2.))*smoothstep(.4,.65,uv.y)*.64*corner;
 }
 if(t>=255.09){
  float take=smoothstep(255.09,255.27,t),motion=smoothstep(255.20,258.53,t);
  float dawn=smoothstep(255.31,258.70,t);
  float2 screen=uv*float2(1920,1080);
  float2 ctr=mix(float2(960.,540.),float2(957.1,178.5),motion);
  float radius=mix(403.,49.2,motion);
  float2 q=(screen-ctr)/radius;
  float2 from=(uv-.5)*aspect;float r=length(from);
  float2 clearUv=float2(.045,.21)+uv*float2(.170,.57);
  float3 night=mix(earth.sample(lin,clearUv).rgb,earth.sample(lin,uv).rgb,smoothstep(.395,.445,r));
  float vignette=exp(-length((uv-float2(.49,.72))*float2(1.6,.91))*2.7);
  float3 sky=float3(.016,.018,.06)+float3(.069,.099,.23)*vignette+float3(.026,.018,.060)*uv.y;
  // Settle into the night colors of the existing card. The original stars remain under its type.
  sky+=max(night-float3(.08,.095,.20),0.)*.18;
  float3 panel=mix(night,sky,dawn);
  float2 cell=(screen-float2(960.,204.5))/277.8+.5;
  panel=paint(panel,piece(emblem,cell,0),smoothstep(257.03,258.82,t));
  float dist=length(q);
  if(dist<1.017){
   float z=sqrt(max(0.,1.-dot(q,q))), rot=.15*motion;
   float2 sphere=float2(q.x*cos(rot)+z*sin(rot),q.y);
   float3 ocean=earth.sample(lin,float2(.5)+sphere*float2(403./1920.,403./1080.)).rgb;
   float edge=(1.-smoothstep(.973,1.012,dist))*(.96+.04*z);
   panel=mix(panel,ocean,edge);
  }
  panel=paint(panel,piece(emblem,cell,3),smoothstep(257.97,259.04,t));
  panel=paint(panel,piece(emblem,cell,1),smoothstep(257.90,259.03,t));
  float build=smoothstep(258.26,259.41,t);
  panel=paint(panel,piece(emblem,cell,2),smoothstep(0.,.25,build-(.76-cell.y)*.70));
  float4 complete=type.sample(lin,uv);
  float opacity=uv.y<.273?smoothstep(258.87,259.65,t):smoothstep(257.61+uv.y*.80,259.06+uv.y*.78,t);
  panel=paint(panel,complete,opacity);
  c=mix(c,panel,take);
 }
 output.write(float4(saturate(c),1.),px);
}
