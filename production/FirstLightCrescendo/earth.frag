#version 330
in vec2 uv;out vec4 c;uniform sampler2D daymap,nightmap;uniform vec3 eye,fw,rt,up;uniform float lens,time,growth;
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

void main(){vec2 s=uv*2.-1.;vec3 r=normalize(fw+lens*(rt*s.x*1.77778+up*s.y));
 float b=dot(-eye,r),d=b*b-dot(eye,eye)+49.;if(d<=0.)discard;float t=b-sqrt(d);if(t<=0.)discard;
 vec3 p=eye+t*r,n=normalize(p);vec2 st=vec2(.5+atan(n.x,n.z)/6.283185,.5-asin(n.y)/3.141593);
 vec3 day=pow(texture(daymap,st).rgb,vec3(1.6));vec3 night=texture(nightmap,st).rgb;vec3 sun=normalize(vec3(.75,.74,-.23));
 float light=max(0.,dot(n,sun)),rim=pow(1.-max(0.,dot(n,-r)),3.2);
 vec3 color=day*(.15+light*.84)*vec3(.78,.93,1.06)+night*vec3(.41,.28,.13)*(.42+.3*growth);
 color+=rim*mix(vec3(.095,.50,.93),vec3(1.1,.66,.31),smoothstep(.10,.92,light))*.91;
 vec3 busan=vec3(.6323,.5762,-.5178);float radius=length(n-normalize(busan));float ring=fract(time*.58)*.041;
 color=color*.64+vec3(1.,.62,.19)*(1.7*exp(-radius*radius*19000.)+.64*exp(-abs(radius-ring)*450.)*(1.-ring/.041));float sw=travellingPulse(clamp(radius*.65,0.,1.));vec3 hue=auroraSpectrum(.43+n.y*.34+n.x*.19);color+=hue*(.12+.50*sw)*rim*(.7+.3*sin(n.y*18.+n.z*5.)) + vec3(.9,.45,.16)*exp(-radius*6.)*sw*.22;c=vec4(color,1.);}
