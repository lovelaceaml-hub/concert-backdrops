#version 330
in vec3 p;in vec4 seed;uniform mat4 vp,world;uniform float seconds,pixels,accent,air,opacity,starScale;
out vec3 radiance;out float flare,blur;
void main(){
 vec4 clip=vp*world*vec4(p,1.);gl_Position=clip;
 float rad=length(p.xz);float hot=1.-smoothstep(.65,5.8,rad);
 vec3 silver=mix(vec3(.76,.87,1.15),vec3(1.22,1.19,1.05),seed.z);
 vec3 gold=mix(vec3(2.15,.79,.095),vec3(1.85,.99,.19),seed.w);
 float tw=(.72+.28*sin(seed.x*51.+seconds*(.97+seed.z*1.2)))*(.44+.81*seed.y);
 float nova=pow(seed.w,34.);radiance=mix(silver,gold,hot)*tw*opacity*(.77+.95*nova)*(1.+.36*accent*hot+.58*air*nova);
 float depth=max(1.5,clip.w);radiance*=smoothstep(.6,2.8,depth)*mix(1.,.13,smoothstep(37.,155.,depth));
 gl_PointSize=clamp(pixels/1080.*(2.7+5.6*pow(seed.y,4.)+19.*nova)*starScale*sqrt(31./depth),1.,44.);
 flare=smoothstep(.88,.994,seed.w);blur=1.-smoothstep(1.8,5.2,depth);
}
