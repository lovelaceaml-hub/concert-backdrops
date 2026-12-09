#version 330
in vec3 p;in vec4 seed;uniform mat4 vp,world;uniform float seconds,pixels,accent,air,opacity,starScale;
out vec3 radiance;out float flare,blur;
uniform float wide,sizeUnit;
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

void main(){
 vec4 clip=vp*world*vec4(p,1.);gl_Position=clip;
 float rad=length(p.xz);float hot=1.-smoothstep(.65,5.8,rad);
 vec3 silver=mix(vec3(.76,.87,1.15),vec3(1.22,1.19,1.05),seed.z);
 vec3 gold=mix(vec3(2.15,.79,.095),vec3(1.85,.99,.19),seed.w);
 float tw=(.72+.28*sin(seed.x*51.+seconds*(.97+seed.z*1.2)))*(.44+.81*seed.y);
 float nova=pow(seed.w,34.);radiance=mix(silver,gold,hot)*tw*opacity*(.82+1.15*nova)*mix(1.,1.8,wide)*(1.+.36*accent*hot+.58*air*nova);
 float depth=max(1.5,clip.w);radiance*=smoothstep(.6,2.8,depth)*mix(1.,.30,smoothstep(1.5*sizeUnit,13.*sizeUnit,depth));
 gl_PointSize=clamp(pixels/1080.*(2.6+8.*pow(seed.y,4.)+24.*nova)*starScale*(1.+.68*wide)*sqrt(sizeUnit/depth),1.,44.);
 float front=travellingPulse(fract(rad*.050+seed.x*.02));
 vec3 tint=auroraSpectrum(.61+.16*atan(p.z,p.x)+.035*rad+seconds*.002);
 radiance*=mix(vec3(1.),.22+tint*2.18,(1.-hot)*(.42+.26*crescendo));
 radiance*=1.+front*(1.2+1.9*crescendo);
 flare=smoothstep(.88,.994,seed.w);blur=1.-smoothstep(1.8,5.2,depth);
}
