#include <metal_stdlib>
using namespace metal;
struct Shot { float stage, earth, procession, daylight, titles, head, coda, lettering; };
inline float luminance(float3 c){return dot(c,float3(.2126,.7152,.0722));}
kernel void finishFrame(texture2d<float, access::sample> source [[texture(0)]],
                        texture2d<float, access::write> target [[texture(1)]],
                        constant Shot &s [[buffer(0)]],uint2 xy [[thread_position_in_grid]]){
 if(xy.x>=target.get_width()||xy.y>=target.get_height())return;
 constexpr sampler samp(coord::normalized,address::clamp_to_edge,filter::linear);
 float2 px=1./float2(target.get_width(),target.get_height());
 float2 uv=(float2(xy)+.5)*px;
 float3 c=source.sample(samp,uv).rgb;
 float Y=luminance(c);
 // Separate isolated stars and thin architecture from a broad luminous veil.
 float3 near=(source.sample(samp,uv+px*float2(1.25,.60)).rgb+
              source.sample(samp,uv+px*float2(-1.25,-.60)).rgb+
              source.sample(samp,uv+px*float2(.60,-1.25)).rgb+
              source.sample(samp,uv+px*float2(-.60,1.25)).rgb)*.25;
 float3 surrounding=(source.sample(samp,uv+px*float2(9,5)).rgb+
                 source.sample(samp,uv+px*float2(-9,-5)).rgb+
                 source.sample(samp,uv+px*float2(-5,9)).rgb+
                 source.sample(samp,uv+px*float2(5,-9)).rgb)*.25;
 float local=luminance(near),broad=luminance(surrounding);
 float shadows=smoothstep(.022,.13,Y)*(1.-smoothstep(.28,.55,Y));
 float edge=clamp(.25*(Y-local)+.12*(local-broad),-.021,.029)*smoothstep(.025,.18,Y);
 float veil=smoothstep(.10,.62,broad)*smoothstep(.12,.55,Y);
 float bright=smoothstep(.47,.98,Y);
 float warm=smoothstep(.015,.18,c.r-c.b);
 float stageArea=s.stage*smoothstep(.28,.67,uv.y);
 float blue=smoothstep(.012,.19,c.b-c.r)*smoothstep(.10,.43,Y);
 float ink=s.lettering*(1.-smoothstep(.44,.70,uv.y));
 float contrast=.013*smoothstep(.16,.38,Y)-.012*(1.-smoothstep(.085,.28,Y))*smoothstep(.015,.095,Y);
 float newY=Y+edge+contrast+.024*shadows
     -(.033+.027*ink+.026*s.daylight)*veil
     -(.027+.027*ink+.025*s.daylight)*bright
     +.060*blue*stageArea+.015*warm*stageArea;
 // Roll the shoulder more gradually on bright gold words while keeping a clean white core.
 float peak=max(c.r,max(c.g,c.b));
 float core=smoothstep(.77,.96,Y)*smoothstep(.79,.99,peak);
 float separation=smoothstep(.008,.15,Y-broad);
 newY=mix(newY,Y,core*(.58+.38*separation));
 float3 graded=c*(newY/max(Y,.001));
 float mid=smoothstep(.06,.26,Y)*(1.-smoothstep(.72,.95,Y));
 graded=mix(float3(newY),graded,1.+mid*(.045+.048*stageArea-.15*s.earth*smoothstep(.02,.23,c.g-c.r)));
 graded+=shadows*float3(-.004,.0005,.011)*(1.-s.earth);
 graded+=blue*stageArea*float3(-.005,.009,.026);
 // Dense light down the centre aisle previously erased the sides of the advancing procession.
 float aisle=s.procession*exp(-pow((uv.x-.5)/.34,2.))*smoothstep(.35,.67,uv.y);
 graded-=aisle*veil*warm*float3(.045,.033,.017);
 // Protect the campaign signature in the corner, and use a very light treatment on the bookends.
 float signature=(1.-smoothstep(.07,.14,uv.x))*smoothstep(.81,.93,uv.y);
 float gradeAmount=(1.-.91*signature)*(1.-.72*s.head)*(1.-.78*s.coda);
 target.write(float4(clamp(mix(c,graded,gradeAmount),0.,1.),1.),xy);
}
