#version 330
in vec3 p;in vec4 seed;uniform mat4 vp,world;uniform float seconds,pixels,accent,air,opacity,starScale;
out vec3 radiance;out float flare,blur;
uniform float wide,sizeUnit;
void main(){
 vec4 clip=vp*world*vec4(p,1.);gl_Position=clip;
 float rad=length(p.xz);float hot=1.-smoothstep(.65,5.8,rad);
 vec3 silver=mix(vec3(.76,.87,1.15),vec3(1.22,1.19,1.05),seed.z);
 vec3 gold=mix(vec3(2.15,.79,.095),vec3(1.85,.99,.19),seed.w);
 float tw=(.72+.28*sin(seed.x*51.+seconds*(.97+seed.z*1.2)))*(.44+.81*seed.y);
 float nova=pow(seed.w,34.);radiance=mix(silver,gold,hot)*tw*opacity*(.82+1.15*nova)*mix(1.,1.8,wide)*(1.+.36*accent*hot+.58*air*nova);
 float depth=max(1.5,clip.w);radiance*=smoothstep(.6,2.8,depth)*mix(1.,.30,smoothstep(1.5*sizeUnit,13.*sizeUnit,depth));
 gl_PointSize=clamp(pixels/1080.*(2.6+8.*pow(seed.y,4.)+24.*nova)*starScale*(1.+.68*wide)*sqrt(sizeUnit/depth),1.,44.);
 flare=smoothstep(.88,.994,seed.w);blur=1.-smoothstep(1.8,5.2,depth);
}
