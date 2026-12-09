#version 330
in vec2 uv;out vec4 c;
uniform vec3 fw,rt,up,eye;
uniform float ln,t,bright,room;
float hash(vec2 k){return fract(sin(dot(k,vec2(74.63,151.89)))*44972.17);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
void main(){
 vec2 st=2.*uv-1.;vec3 d=normalize(fw+ln*(rt*st.x*1.777778+up*st.y));
 float h=max(d.y,0.);vec3 warm=vec3(.91,.43,.16);
 float ray=dot(d,normalize(vec3(-.45,.16,-1.)));
 float haze=exp(-4.4*abs(d.y-.03))*(.25+.65*bright);
 float cloud=noise(d.xz*7.+vec2(d.y*4.+t*.013,d.y*9.))*.65+noise(d.xz*24.+d.y*17.+t*.006)*.35;
 vec3 sky=mix(vec3(.054,.105,.225),vec3(.015,.023,.087),smoothstep(.02,.57,h));
 sky+=haze*(vec3(.09,.057,.075)+warm*pow(max(0.,ray),19.)*(.3+cloud))+warm*pow(max(0.,ray),190.)*.33;
 sky+=vec3(.24,.18,.18)*pow(cloud,2.)*exp(-8.*abs(d.y-.10));
 if(room>.5)sky=mix(vec3(.012,.012,.04),vec3(.081,.036,.077),cloud)*(.6+.8*haze);
 if(room<.5){
  float a=atan(d.x,-d.z);float crest=.030+.027*sin(a*11.2)+.024*sin(a*21.1+.7)+.009*sin(a*61.8);
  float ridge=1.-smoothstep(crest-.004,crest+.004,d.y);
  sky=mix(sky,vec3(.044,.055,.10)+.09*cloud+warm*.065*pow(max(ray,0.),11.),ridge*.90);
 }
 if(d.y<-.0001){
  float dist=(-.43-eye.y)/d.y;vec3 p=eye+d*dist;
  vec2 uvw=p.xz;float grain=noise(uvw*.50+t*.008)*.45+.38*noise(uvw*2.);
  vec2 rep=abs(fract(uvw/vec2(3.0,4.5)+.5)-.5);
  float line=exp(-min(rep.x,rep.y)*185.);
  vec3 base=mix(vec3(.034,.047,.082),vec3(.12,.104,.123),grain);
  float x=abs(p.x);float strip=exp(-abs(x-7.)*19.)+exp(-abs(x-7.2)*25.)*.55;
  float beam=exp(-abs(p.x+.8)*.23)*exp(-abs(p.z)*.038);
  base+=vec3(.55,.34,.18)*line*.21+strip*vec3(1.1,.59,.24)+beam*vec3(.16,.095,.07)*grain;
  base*=1.-.37*exp(-pow(p.x/8.,2.)-pow((p.z+1.)/4.6,2.));sky=mix(base,sky,smoothstep(20.,185.,dist)*.91);
 }
 c=vec4(sky,1.);
}
