#version 330
uniform mat4 vp;uniform vec3 eye;uniform float time,pixels,power,accent,gather,finale;
in vec3 p;in float kind;in vec3 seeds;
out vec3 radiance;out float flare,blur;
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

uniform float terrace;
void main(){
 vec3 q=p;float s=seeds.x,t=seeds.y,r=seeds.z;
 float water=1.-step(.3,abs(kind-3.));float streamer=step(5.9,kind);
 float phase=6.283185*t+.10*p.z+.21*p.x;
 float lag=(1.-smoothstep(.04,.97,gather+.17*s));float loose=lag*lag;
 q+=loose*vec3(5.*sin(phase+.19*time)+.10*p.z,3.4*cos(phase*.7+.18*time),6.*sin(t*11.+phase));
 q.y+=water*(.07*sin(.70*p.z+time*1.7+s)+.07*cos(p.x*2.+time));
 q.x+=streamer*.36*sin(.29*time+p.z*.15+phase);
 q.y+=streamer*.19*cos(.43*time+phase);
 vec4 pos=vp*vec4(q,1.);gl_Position=pos;float dist=length(eye-q);
 float nova=pow(r,28.);flare=nova;blur=clamp(dist/300.,0.,.35);
 vec3 champagne=mix(vec3(.83,.47,.18),vec3(1.10,.91,.69),s);
 vec3 moon=mix(vec3(.48,.66,1.1),vec3(1.,.95,1.04),s);
 vec3 pearl=mix(vec3(.72,.84,1.1),vec3(1.10,.85,.86),.5+.5*sin(phase+q.y*.42));
 vec3 hue=champagne;
 if(kind>.5&&kind<1.5)hue=mix(vec3(.32,.71,.79),moon,s*.74);
 if(kind>1.5&&kind<2.5)hue=pearl;
 if(water>.5)hue=mix(vec3(.065,.50,1.00),vec3(.37,1.00,1.02),s);
 if(kind>=4.&&kind<5.5)hue=mix(.52+.42*cos(vec3(.5,2.6,4.4)+18.*kind),moon,.49);
 if(streamer>.5)hue=mix(champagne,moon,.28);
 float glimmer=.71+.29*sin(phase+time*(.95+1.8*r));
 float wave=exp(-pow(sin(.16*p.z-time*1.05+.25*p.x)*2.8,2.))*water;
 float passage=exp(-pow(sin(.045*length(q-vec3(0,5,-29))-time*.33)*3.1,2.));
 float l=(.39+.57*s+1.37*nova)*glimmer*(.68+.27*power)*(1.+.55*wave+.22*accent+passage*accent*.63);
 float detail=1./(1.+.012*max(0.,dist-21.));
 l*=mix(.20,1.,detail)*(1.+.34*finale);
 if(abs(kind-2.)<.1)l*=1.14;
 if(water>.5)l*=.90+.33*wave;
 if(streamer>.5)l*=.54;
 if(kind>=4.&&kind<5.5)l*=.49;
 float band=travellingPulse(clamp(.13+length(q-vec3(0.,6.,-38.))*.008,.0,1.18));
 vec3 jewel=auroraSpectrum(.64+q.x*.006+q.z*.0035+seeds.y*.17+time*.002);
 hue=mix(hue,jewel*(1.1+.7*s),water>.5?.18:(kind>1.5&&kind<2.5?.25:.55));
 radiance=hue*l*(1.+band*(1.7+2.1*finale)+.22*accent);
 if(terrace>.5){radiance=mix(jewel,champagne,.26)*(.27+.70*s+2.0*nova)*(1.+3.4*band+.47*accent); }
 gl_PointSize=clamp((pixels/1080.)*(1.55+1.95*t+10.2*nova+.4*wave)*(clamp(sqrt(41./max(dist,1.)),.67,2.55)),1.,32.);
}
