#version 330
in vec3 p;in vec4 seed;uniform mat4 vp;uniform vec3 eye;uniform float time,power,finale,pixels,kind,accent,vis;out vec3 col;out float nova;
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
 gl_PointSize=clamp(pixels/1080.*sz*(1.4+3.4*pow(seed.w,4.)+15.*nova)*(1.+.89*lit)*clamp(sqrt(42./max(1.,dist)),.69,2.2),1.,43.);}
