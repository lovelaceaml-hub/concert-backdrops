#version 330
in vec3 pos; in vec4 seed;
uniform mat4 vp,world;
uniform vec3 bandColor,rimColor;uniform float coloring;
uniform float seconds,pixelHeight,pulse,gather,glow,solid,farPlane;
out vec3 radiance;out float flare,blur;
void main(){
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
 float zone=.5+.5*sin((world*vec4(p,1.)).z*.19+(world*vec4(p,1.)).y*.52);
 vec3 stained=mix(bandColor,rimColor,zone)*1.8;
 tint=mix(tint,mix(stained,vec3(1.),rare*.61),coloring);
 float grit=.45+.9*seed.w+rare*2.6;
 float nearFade=smoothstep(.34,1.8,z);
 float distant=1.-smoothstep(28.,farPlane,z)*.78;
 radiance=tint*glow*grit*twinkle*nearFade*distant*(1.+pulse*(.1+.3*rare))*(1.-solid*.88);
 blur=1.-smoothstep(1.7,4.6,z);
 float diameter=1.+(1.55+2.9*seed.w+13.*rare)*sqrt(6./max(1.4,z));
 gl_PointSize=clamp(diameter*(pixelHeight/1080.)*(1.+.62*blur),1.,32.);
 flare=rare;
}
