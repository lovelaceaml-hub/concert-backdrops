#version 330
in vec3 pos; in vec4 seed;
uniform mat4 vp,world;
uniform float seconds,pixelHeight,pulse,gather,glow,solid,farPlane;
uniform float high,drive,front,velocity,macro,galaxyMode;
out vec3 radiance;out float flare,blur;

uniform float radius0,angle0;
vec3 bend(vec3 v){
 float r=max(14.,radius0+v.z/length(vec2(1.,2.05)));
 float theta=angle0+2.05*log((r+13.05)/(radius0+13.05));vec2 radial=vec2(cos(theta),sin(theta));
 vec2 back=normalize(radial+2.05*r/(r+13.05)*vec2(-radial.y,radial.x));
 vec2 xz=r*radial+v.x*vec2(back.y,-back.x);return vec3(xz.x,v.y,xz.y);
}
uniform float bent;
uniform float engraved;
void main(){
 if(engraved>.5){
 vec3 p=pos;
 float lag=(1.-smoothstep(seed.y*.32,.77+.22*seed.y,gather));
 float a=seed.w*6.283+lag*3.4;
 p+=lag*lag*vec3(cos(a)*(.8+seed.y*2.3),sin(a)*(.8+seed.x*1.8),1.8+2.3*seed.z);
 vec4 clip=vp*world*vec4(p,1.);gl_Position=clip;
 float z=max(.1,clip.w);
 float twinkle=.75+.25*sin(seconds*(1.8+3.*seed.y)+seed.w*94.);
 float rare=smoothstep(.945,1.,seed.x);
 float warm=smoothstep(.36,.78,seed.z);
 vec3 tint=mix(vec3(.82,.84,1.0),vec3(1.48,.92,.43),warm);
 float grit=.45+.9*seed.w+rare*2.6;
 float nearFade=smoothstep(.34,1.8,z);
 float distant=1.-smoothstep(28.,farPlane,z)*.78;
 radiance=tint*glow*grit*twinkle*nearFade*distant*(1.+pulse*(.1+.3*rare))*(1.-solid*.88);
 blur=1.-smoothstep(1.7,4.6,z);
 float diameter=1.+(1.55+2.9*seed.w+13.*rare)*sqrt(6./max(1.4,z));
 gl_PointSize=clamp(diameter*(pixelHeight/1080.)*(1.+.62*blur),1.,32.);
 flare=rare;
return;
}
 vec3 p=pos;
 float lag=(1.-smoothstep(seed.y*.32,.77+.22*seed.y,gather));
 float a=seed.w*6.283+lag*3.4;
 p+=lag*lag*vec3(cos(a)*(.8+seed.y*2.3),sin(a)*(.8+seed.x*1.8),1.8+2.3*seed.z);
 vec4 wp=world*vec4(p,1.);vec4 clip=vp*vec4(bent>.5?bend(wp.xyz):wp.xyz,1.);gl_Position=clip;
 float z=max(.1,clip.w);
 float twinkle=.75+.25*sin(seconds*(1.8+3.*seed.y)+seed.w*94.);
 float rare=smoothstep(.945,1.,seed.x);
 float warm=smoothstep(.36,.78,seed.z);
 vec3 tint=mix(vec3(.86,.93,1.04),vec3(1.43,1.13,.75),warm);
 float tide=.5+.5*sin(wp.z*.075+seconds*.47+seed.z*.6);
 vec3 chroma=mix(vec3(.16,.88,.91),vec3(.98,.37,.70),smoothstep(.24,.77,tide));
 tint=mix(tint,chroma,(.11+.24*high+.22*drive)*smoothstep(.52,.89,seed.z));
 float grit=.45+.9*seed.w+rare*2.6;
 float nearFade=smoothstep(.34,1.8,z);
 float distant=1.-smoothstep(28.,farPlane,z)*.78;
 distant*=mix(1.,mix(.24,.90,macro),smoothstep(17.,88.,z));
 distant*=mix(1.,.08+.92/(1.+.0015*z*z),galaxyMode);
 radiance=tint*glow*grit*twinkle*nearFade*distant*(1.+pulse*(.1+.3*rare))*(1.-solid*.88);
 float wave=exp(-abs(wp.z-front)*.26);radiance*=.74+.40*drive+wave*(.60+drive*.92)+rare*high*1.55;
 blur=1.-smoothstep(1.7,4.6,z);
 float diameter=1.+(1.55+2.9*seed.w+13.*rare)*sqrt(6./max(1.4,z));
 gl_PointSize=clamp(diameter*(pixelHeight/1080.)*(1.+.62*blur),1.,32.);
 gl_PointSize*=1.+.27*wave*high+.22*rare*drive;flare=rare;
}
