#version 330
in vec3 pos;in vec4 seed;
uniform mat4 vp;uniform float t,group,level,wake,px,spread,visible,cityLight;
uniform vec3 eye,bandColor,rimColor;uniform float coloring,waveAge,energy;
out vec3 radiance;out float flare,blur;
void main(){
 vec3 p=pos;float radius=length(p.xz),z=length(eye-p);
 float wave=1.-smoothstep(wake-.75,wake+.75,radius);
 float crest=exp(-pow((radius-wake)*1.2,2.));
 float tw=.82+.18*sin(t*(.8+seed.y)+seed.z*57.);
 float nova=pow(seed.w,30.);
 vec3 pearl=mix(vec3(.74,.83,1.05),vec3(1.04,.88,.66),seed.z);
 vec3 gold=vec3(1.65,.77,.19);vec3 hue=pearl;
 float intensity=.42+.74*seed.y+1.5*nova;
 float size=(1.5+3.*seed.y+13.*nova)*clamp(sqrt(17./max(.04,z)),.57,2.8);
 if(group<.5){
    float core=1.-smoothstep(.1,5.3,radius);
    hue=mix(pearl,gold,core*.88);
    hue=mix(hue,gold,(.48+.24*seed.y)*wave);
    intensity*=(.43+.70*core+1.05*wave+1.4*crest)*mix(1.,.30+.70*smoothstep(2.8,6.3,radius),cityLight*(1.-.87*smoothstep(198.,204.,t)));
 }else if(group<1.5){
    hue=mix(vec3(.60,.75,1.08),vec3(1.,.91,.78),seed.x);
    intensity*=.30;size=(1.2+2.8*seed.y+10.*nova);
 }else if(group<2.5){
    hue=mix(vec3(.78,.77,1.05),vec3(1.37,.94,.50),smoothstep(.34,.78,seed.z));
    float near=1.-smoothstep(4.,18.,z);
    size=(1.15+1.8*seed.y+8.*nova)*clamp(sqrt(2.5/max(.10,z)),.60,1.9);
    intensity*=(.18+.78*near)*smoothstep(.13,.62,z);
 }else{
    float k=seed.x;
    hue=k<.5?vec3(1.13,.78,.39):(k<1.5?vec3(.59,.73,1.0):(k<2.5?vec3(1.00,.91,.86):(k<3.5?vec3(.22,.76,.94):vec3(.67,.59,.94))));
    if(k>5.8)hue=vec3(.94,.80,.60);
    size=(1.05+1.8*seed.y+6.4*nova)*clamp(sqrt(5./max(.24,z)),.48,2.25);
    intensity=(.17+.55*seed.y+1.1*nova)*tw;
    intensity*=1.+cityLight*(.17*wave+.40*crest);
    // Only the widely spaced lights of the river and inner galleries still resolve in the wide.
    float silhouette=1.-smoothstep(2.,6.8,radius);
    intensity*=mix(1.,.065+.46*silhouette,cityLight*smoothstep(194.5,202.,t));
    hue=mix(hue,vec3(1.47,.88,.37),.47*cityLight*wave);
    if(k>2.5&&k<3.5){p.y+=.005*sin(t*1.7+pos.z*4.);intensity*=.72+.35*sin(t*1.15+pos.z*2.+seed.y);}
 }
 if(coloring>.5){
    float seam=.5+.5*sin(radius*.83+pos.y*2.1+atan(pos.z,pos.x)*2.);
    vec3 jewel=mix(bandColor,rimColor,smoothstep(.08,.90,seam));
    if(group<.5){
        float core=1.-smoothstep(.9,4.2,radius);
        hue=mix(mix(jewel*1.47,pearl,.09+.26*nova),gold,core*.94);
        float front=exp(-pow((radius-(15.-waveAge*7.))*1.8,2.))*exp(-waveAge*1.6);
        intensity*=.77+.43*energy+.92*front;
    }else if(group<2.5){
        hue=mix(jewel*1.60,pearl,.18+.26*nova);
        if(group>1.5)intensity*=1.27;
    }else{
        if(seed.x>2.5 && seed.x<3.5)hue=mix(vec3(.008,.49,.62),vec3(.15,1.05,.80),seam);
        else if(seed.x<1.5)hue=mix(vec3(.22,.066,.69),vec3(.6,.89,1.1),seed.y);
        else if(seed.x<2.5)hue=mix(vec3(.84,.42,.61),vec3(1.,.93,.78),seed.z);
    }
 }
 radiance=hue*intensity*tw*level*visible;flare=nova;blur=0.;
 gl_Position=vp*vec4(p,1.);gl_PointSize=clamp(size*px,1.,40.);
}
