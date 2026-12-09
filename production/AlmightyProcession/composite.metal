#include <metal_stdlib>
using namespace metal;
struct Edit {float4 bounds;float inserted;float seconds;};
kernel void finishFrame(texture2d<float,access::sample> picture [[texture(0)]],texture2d<float,access::write> target [[texture(1)]],
 texture2d<float,access::sample> shot [[texture(2)]],constant Edit &e [[buffer(0)]],uint2 px [[thread_position_in_grid]]){
 if(px.x>=target.get_width()||px.y>=target.get_height())return;
 constexpr sampler s(coord::normalized,address::clamp_to_edge,filter::linear);
 float2 uv=(float2(px)+.5)/float2(target.get_width(),target.get_height());
 float3 c=picture.sample(s,uv).rgb;
 if(e.inserted>.5){
  float3 scene=shot.sample(s,uv).rgb;
  // Preserve the handoff's animated corner mark and its occasional two-line concert signature.
  float2 uvlogo=(uv-float2(.048,.871))/float2(.053,.080);
  float mark=1.-smoothstep(.80,1.03,length(uvlogo));
  bool corner=(e.seconds>120.9&&e.seconds<130.6)||(e.seconds>237.8&&e.seconds<246.);
  float words=(1.-smoothstep(.295,.325,uv.x))*(1.-smoothstep(.029,.055,abs(uv.y-.888)))*smoothstep(.072,.092,uv.x);
  c=mix(scene,c,max(mark,corner?words:0.));
 }else if(e.bounds.z>e.bounds.x){
  // Propagate the adjacent strip of the same moving shot across the small podium footprint.
  float2 low=e.bounds.xy,high=e.bounds.zw,halfSize=max((high-low)*.53,float2(.00015));
  float2 center=(low+high)*.5,n=(uv-center)/halfSize;
  float coverage=(1.-smoothstep(.78,1.07,abs(n.x)))*(1.-smoothstep(.78,1.07,abs(n.y)));
  if(coverage>0.){
   float offset=halfSize.x*2.18;
   float3 l=picture.sample(s,uv-float2(offset,0)).rgb, r=picture.sample(s,uv+float2(offset,0)).rgb;
   float3 fill=mix(l,r,smoothstep(-.92,.92,n.x));c=mix(c,fill,coverage);
  }
 }
 target.write(float4(c,1),px);
}
