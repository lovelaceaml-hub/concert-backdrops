#version 330
in vec3 pos; in vec4 seed;
uniform mat4 vp,world;
uniform float seconds,pixelHeight,pulse,gather,glow,solid,farPlane;
uniform float high,drive,front,velocity,macro,galaxyMode;
out vec3 radiance;out float flare,blur;
void main(){
 vec3 p=pos;
 float lag=(1.-smoothstep(seed.y*.32,.77+.22*seed.y,gather));
 float a=seed.w*6.283+lag*3.4;
 p+=lag*lag*vec3(cos(a)*(.8+seed.y*2.3),sin(a)*(.8+seed.x*1.8),1.8+2.3*seed.z);
 vec4 wp=world*vec4(p,1.);vec4 clip=vp*wp;gl_Position=clip;
 float z=max(.1,clip.w);
 float twinkle=.75+.25*sin(seconds*(1.8+3.*seed.y)+seed.w*94.);
 float rare=smoothstep(.945,1.,seed.x);
 float warm=smoothstep(.36,.78,seed.z);
 vec3 tint=mix(vec3(.82,.84,1.0),vec3(1.48,.92,.43),warm);
 float grit=.45+.9*seed.w+rare*2.6;
 float nearFade=smoothstep(.34,1.8,z);
 float distant=1.-smoothstep(28.,farPlane,z)*.78;
 distant*=mix(1.,mix(.15,.68,macro),smoothstep(17.,88.,z));
 distant*=mix(1.,.08+.92/(1.+.0015*z*z),galaxyMode);
 radiance=tint*glow*grit*twinkle*nearFade*distant*(1.+pulse*(.1+.3*rare))*(1.-solid*.88);
 float wave=exp(-abs(wp.z-front)*.26);radiance*=.74+.40*drive+wave*(.94+drive*1.5)+rare*high*1.55;
 blur=1.-smoothstep(1.7,4.6,z);
 float diameter=1.+(1.55+2.9*seed.w+13.*rare)*sqrt(6./max(1.4,z));
 gl_PointSize=clamp(diameter*(pixelHeight/1080.)*(1.+.62*blur),1.,32.);
 gl_PointSize*=1.+.27*wave*high+.22*rare*drive;flare=rare;
}
