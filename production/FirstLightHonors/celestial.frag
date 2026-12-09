#version 330
in vec2 uv;out vec4 outColor;
uniform vec3 eye,fw,rt,up;
uniform float lens,time,intensity,growth,beat,azimuth;
uniform vec3 bandColor,rimColor;uniform float coloring,earthFade;
uniform sampler2D worldMap,nightMap;
float hash3(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.545);}
float fieldnoise(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+1.),f.x),f.y),f.z);}
float fb(vec3 p){return .53*fieldnoise(p)+.27*fieldnoise(2.05*p)+.14*fieldnoise(4.3*p)+.06*fieldnoise(p*9.1);}
void main(){
 vec2 xy=uv*2.-1.;vec3 r=normalize(fw+lens*(rt*xy.x*1.77778+up*xy.y));
 vec3 p=r*4.4+vec3(.2+time*.0014,.1,2.);float f=fb(p);
 float cloud=exp(-abs(r.y+.25*r.x+.08*sin(r.x*5.+f*5.))*(4.1-1.1*growth));
 vec3 c=vec3(.004,.008,.025)+f*f*vec3(.042,.035,.094);
 c+=cloud*(.13+.66*growth)*pow(f,2.)*mix(vec3(.11,.24,.70),vec3(1.04,.40,.25),smoothstep(.42,.74,f));
 float aur=r.y-.39-.09*sin(r.x*7.+time*.009);c+=vec3(.045,.17,.22)*growth*exp(-abs(aur)*13.)*pow(f,1.6);
 float ridge=pow(f,1.35)*cloud;
 vec3 illuminated=vec3(.0015,.003,.010)+bandColor*(.055+.79*ridge)+rimColor*(.014+.59*cloud*pow(smoothstep(.32,.77,f),2.));
 illuminated+=rimColor*(.14+.20*growth+.11*beat)*exp(-abs(aur)*11.)*pow(f,1.35);
 c=mix(c,illuminated,coloring);
 vec3 pc=vec3(18.*sin(azimuth),-38.+4.*cos(azimuth),-48.+8.*sin(azimuth*.7));float radius=32.0;vec3 u=eye-pc;float proj=dot(r,u);float disc=proj*proj-dot(u,u)+radius*radius;
 float halo=exp(-max(0.,-disc)*.11)*step(proj,0.);
 vec3 sun=normalize(vec3(-.50,.18,-.37));float H=pow(max(dot(r,sun),0.),12.);
 vec3 spaceOnly=c;
 c+=halo*vec3(.045,.12,.31)*(.60+growth);
 if(disc>0. && proj<0.){vec3 n=normalize(u+r*(-proj-sqrt(disc)));float lon=atan(n.x,n.z)+time*.009;
 vec2 st=vec2(.50+lon/6.283185,.50-asin(n.y)/3.14159);vec3 d=pow(texture(worldMap,st).rgb,vec3(1.7));float light=dot(n,normalize(vec3(-.7,.55,-.25)));
 float rim=pow(max(0.,1.-abs(dot(n,-r))),3.5);float clouds=smoothstep(.56,.72,fb(n*8.+vec3(time*.006,2.,0.)));d=mix(d*vec3(.67,.80,1.06),vec3(.90,.87,.82),clouds*.67);c=d*(.085+.63*max(light,0.))+texture(nightMap,st).rgb*vec3(.78,.48,.17)*(1.-smoothstep(-.20,.25,light))+rim*vec3(.10,.38,.88)*(.52+.66*growth);}
 c=mix(c,spaceOnly,earthFade);
 c+=pow(max(dot(r,normalize(vec3(-.29,.01,-1.))),0.),38.)*vec3(.27,.10,.041)*growth;
 outColor=vec4(c*(.77+.52*intensity),1);}
