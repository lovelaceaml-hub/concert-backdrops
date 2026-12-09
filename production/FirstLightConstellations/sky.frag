#version 330
in vec2 uv;out vec4 color;uniform vec3 fw,rt,up;uniform float lens,seconds,pulse,power,finale;uniform sampler2D earth;
float h(vec3 s){return fract(sin(dot(s,vec3(41.7,81.31,126.9)))*43218.17);}
float noise(vec3 v){vec3 i=floor(v),a=fract(v);a=a*a*(3.-2.*a);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),a.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),a.x),a.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),a.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),a.x),a.y),a.z);}
float fb(vec3 v){return noise(v)*.54+noise(v*2.09+1.)*.26+noise(v*4.21+3.)*.13+noise(v*8.71)*.07;}
void main(){
 vec2 p=uv*2.-1.;vec3 r=normalize(fw+lens*(p.x*1.77778*rt+p.y*up));vec3 s=r*3.3+vec3(2.+seconds*.0012,.9,1.);
 float d=fb(s),striae=fb(s*1.8+vec3(d,1.4*d,1.)),band=exp(-abs(r.y+.14*r.x+(.50-d)*.80)*2.6);
 vec3 neb=vec3(.010,.009,.031)+(.44+.56*band)*(.52+.48*power)*pow(max(.01,d),1.7)*vec3(.16,.115,.32);
 neb+=band*pow(striae,3.5)*vec3(.19,.115,.18);
 float sun=pow(max(0.,dot(r,normalize(vec3(-.3,-.04,-1.)))),35.);
 neb+=sun*(.06+.13*power)*vec3(.38,.20,.24);
 if(finale>.001){vec3 cc=vec3(.15,-1.03,-2.85);float rr=1.08;float b=dot(cc,r);float disc=b*b-dot(cc,cc)+rr*rr;
 if(disc>0.){vec3 n=normalize(r*(b-sqrt(disc))-cc);vec2 st=vec2(.5+atan(n.x,n.z)/6.283+seconds*.0007,.50-asin(clamp(n.y,-1.,1.))/3.14159);float rim=pow(max(0.,1.-abs(dot(n,r))),3.8);
 vec3 surface=pow(texture(earth,st).rgb,vec3(1.6))*(.09+.27*max(0.,dot(n,normalize(vec3(-.6,.8,.3)))))+rim*vec3(.19,.27,.51);neb=mix(neb,surface,finale);}
 }
 color=vec4(neb,1.);
}
