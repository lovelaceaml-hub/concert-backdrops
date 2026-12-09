#version 330
in vec3 wp,n,col,localPos;in float mat;
uniform vec3 eye;uniform float t,form,gain,mirror,beat;
out vec4 c;
float hash(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.3)))*43758.5453);}
void main(){
 float threshold=clamp(.58*localPos.y/4.5+.21+.12*sin(localPos.x*1.5+localPos.y)+.22*hash(floor(localPos*105.)),.02,.98);
 float cover=smoothstep(threshold,threshold+.055,(form-.38)*1.8);if(cover<.025)discard;
 vec3 N=normalize(n),V=normalize(eye-wp),L=normalize(vec3(-.48,.75,.46)),H=normalize(V+L);
 float rim=pow(1.-abs(dot(V,N)),2.4),shine=pow(max(0.,dot(H,N)),26.);
 float env=.55+.45*cos(N.x*3.+N.z*4.+.25*t);
 vec3 rgb=col*(.24+.79*abs(dot(N,L)))+vec3(.18,.24,.37)*rim;
 if(mat>.5&&mat<1.5)rgb=col*(.58+.70*env)+vec3(1.8,1.28,.67)*(shine*.85+rim*.76);
 if(mat>2.5&&mat<3.5)rgb=col*(.60+.72*env);
 if(mat>3.5)rgb=col*(.44+.58*env)+vec3(.46,.76,1.05)*rim+shine*vec3(.9,.75,.49);
 rgb*=gain*(1.+beat*.065);if(mirror<0.)rgb*=.22*exp(-.17*abs(wp.y));
 c=vec4(rgb,cover*(mat>3.5?.68:1.));
}
