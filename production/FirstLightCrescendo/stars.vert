#version 330
in vec3 p;in vec4 seed;uniform mat4 vp;uniform vec3 eye;uniform float time,power,finale,pixels,kind,accent,vis;out vec3 col;out float nova;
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

void main(){vec3 q=p;vec4 clip;float br=1.,sz=1.,dist;
 if(kind<.5){q=eye+p;dist=length(p);br=.56;sz=1.1;}
 else if(kind<1.5){q=eye+p;dist=length(p);br=.40;sz=1.25;}
 else if(kind<2.5){float age=fract(seed.x+time*(.034+.035*seed.w));q.y+=age*(.9+seed.y*3.);dist=length(eye-q);br=.39*sin(age*3.14159);sz=1.23;}
 else{float age=fract(seed.x+time*.065);float reach=age*(10.+finale*85.);
 q=vec3(0,5.4,-7)+normalize(p)*reach;dist=length(eye-q);br=sin(age*3.14159)*finale*1.4;sz=1.4;}
 clip=vp*vec4(q,1);gl_Position=clip;nova=pow(seed.z,21.);float blink=.77+.23*sin(seed.w*51.+time*(.9+seed.y));
 float lit=kind<1.5?smoothstep(seed.x*.73,seed.x*.73+.27,finale):0.;
 vec3 tint=mix(vec3(.43,.66,1.02),vec3(1.08,.77,.47),seed.y);if(kind>2.5)tint=mix(vec3(1.,.52,.22),vec3(.65,.86,1.),seed.y);
 col=tint*br*vis*blink*(.40+.77*seed.z+1.65*nova)*(1.+lit*3.6+.42*power+.42*nova*accent);
 float across=.48+.45*(q.x-eye.x)/max(1.,length(q-eye));float crest=travellingPulse(across);
 vec3 spectrum=auroraSpectrum(.60+seed.y*.53+seed.x*.11+.002*time);
 col*=mix(vec3(1.),spectrum*2.05+.17,.49+.26*crescendo)*(.85+.54*crescendo+1.85*crest);
 gl_PointSize=clamp(pixels/1080.*sz*(1.4+3.4*pow(seed.w,4.)+15.*nova)*(1.+.89*lit)*clamp(sqrt(42./max(1.,dist)),.69,2.2),1.,43.);}
