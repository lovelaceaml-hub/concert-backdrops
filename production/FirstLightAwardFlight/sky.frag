#version 330
in vec2 uv;out vec4 c; uniform vec3 eye,fw,rt,up;uniform float ln,t,br,beat;
float H(vec3 a){return fract(sin(dot(a,vec3(14.73,61.73,37.22)))*43758.53);}
float N(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
return mix(mix(mix(H(i),H(i+vec3(1,0,0)),f.x),mix(H(i+vec3(0,1,0)),H(i+vec3(1,1,0)),f.x),f.y),mix(mix(H(i+vec3(0,0,1)),H(i+vec3(1,0,1)),f.x),mix(H(i+vec3(0,1,1)),H(i+1.),f.x),f.y),f.z);}
void main(){vec2 q=uv*2.-1.;vec3 r=normalize(fw+rt*q.x*ln*1.77778+up*q.y*ln);
 vec3 p=r*4.8+eye*.018+vec3(t*.01,0,0);float g=.54*N(p)+.26*N(p*2.1)+.14*N(p*4.4)+.06*N(p*9.);
 float band=exp(-5.*abs(r.y+.31*r.x-.11+.12*sin(r.z*3.+g*4.)));
 vec3 s=vec3(.005,.008,.026)+vec3(.060,.042,.115)*smoothstep(.17,.81,g)+band*pow(g,2.2)*mix(vec3(.11,.18,.42),vec3(.63,.27,.12),br);
 float horizon=exp(-abs(r.y+.038)*16.);s+=horizon*vec3(.055,.044,.068);
 if(r.y<-.004){float z=(-.045-eye.y)/r.y;vec2 hit=eye.xz+r.xz*z;float b=.45*N(vec3(hit*.16,t*.012))+.20*N(vec3(hit*.61,t*.026));
 s=mix(vec3(.008,.014,.034)+vec3(.07,.08,.14)*b,s,.30+.50*smoothstep(14.,110.,z));}
 c=vec4(s,1);}
