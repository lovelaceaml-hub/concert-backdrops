#version 330
in vec2 uv;out vec4 c;uniform sampler2D daymap,nightmap;uniform vec3 eye,fw,rt,up;uniform float lens,time,growth;
void main(){vec2 s=uv*2.-1.;vec3 r=normalize(fw+lens*(rt*s.x*1.77778+up*s.y));
 float b=dot(-eye,r),d=b*b-dot(eye,eye)+49.;if(d<=0.)discard;float t=b-sqrt(d);if(t<=0.)discard;
 vec3 p=eye+t*r,n=normalize(p);vec2 st=vec2(.5+atan(n.x,n.z)/6.283185,.5-asin(n.y)/3.141593);
 vec3 day=pow(texture(daymap,st).rgb,vec3(1.6));vec3 night=texture(nightmap,st).rgb;vec3 sun=normalize(vec3(.75,.74,-.23));
 float light=max(0.,dot(n,sun)),rim=pow(1.-max(0.,dot(n,-r)),3.2);
 vec3 color=day*(.15+light*.84)*vec3(.78,.93,1.06)+night*vec3(.41,.28,.13)*(.42+.3*growth);
 color+=rim*mix(vec3(.095,.50,.93),vec3(1.1,.66,.31),smoothstep(.10,.92,light))*.91;
 vec3 busan=vec3(.6323,.5762,-.5178);float radius=length(n-normalize(busan));float ring=fract(time*.58)*.041;
 color=color*.64+vec3(1.,.62,.19)*(1.7*exp(-radius*radius*19000.)+.64*exp(-abs(radius-ring)*450.)*(1.-ring/.041));c=vec4(color,1.);}
