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
 float crest=travellingPulse(fract((wp.z+.22*wp.x)*.021));
 vec3 jewel=auroraSpectrum(wp.z*.003+seconds*.002+.15*seed.z);
 radiance*=mix(vec3(1.),.35+1.85*jewel,.31+.20*crescendo+.26*crest);radiance*=1.+crest*(1.4+1.7*crescendo);
 blur=1.-smoothstep(1.7,4.6,z);
 float diameter=1.+(1.55+2.9*seed.w+13.*rare)*sqrt(6./max(1.4,z));
 gl_PointSize=clamp(diameter*(pixelHeight/1080.)*(1.+.62*blur),1.,32.);
 gl_PointSize*=1.+.27*wave*high+.22*rare*drive;flare=rare;
}
