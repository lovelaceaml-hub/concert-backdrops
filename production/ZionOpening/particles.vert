#version 330
in vec3 source,dest;in vec4 life;
uniform mat4 vp;
uniform float t,form,pix,bright,beat,kind;
out vec3 rgb;out float flare,tilt,soft;
void main(){
 vec3 p=source;
 if(kind<.5){
   float s=smoothstep(.22*life.z,.78+.22*life.z,form);
   p=mix(source,dest,s);
   float transit=sin(3.14159*s);p+=transit*vec3(1.4*sin(life.x*18.+s*5.),2.8*sin(life.y*4.+s*2.),sin(life.w*24.)*3.);
   p.z+=.13*sin(source.x*.61+t*.41)*(1.-s);
 } else if(kind<1.5){
   p.y+=.23*sin(life.z*9.+t*.35);p.x+=.26*cos(life.w*13.+t*.22);
 } else{
   float a=6.28318*fract(life.x+t*(.035+.015*life.w));
   float r=5.+12.*life.y;
   p=vec3(r*cos(a),1.1+7.*life.y+1.8*sin(a-.9)+1.2*life.w,r*.66*sin(a)-2.);
 }
 vec4 v=vp*vec4(p,1.);gl_Position=v;
 float flareSize=pow(life.z,39.);
 float w=(kind<.5?23.:16.)*(.45+.9*life.y)+105.*flareSize;
 gl_PointSize=clamp(pix*w/sqrt(max(v.w,1.))*(1.+.18*beat),1.,pix*30.);
 flare=step(.90,life.z);soft=.0;tilt=.18;
 rgb=mix(vec3(.46,.75,1.),vec3(1.2,.70,.26),life.w*.82+.18)*(.54+.47*bright+.45*beat)*(.7+.28*sin(life.y*40.+t*2.1));
 if(kind<.5){gl_PointSize*=1.42;rgb=mix(vec3(.65,1.35,1.95),vec3(2.5,1.65,.72),life.w)*(.76+.24*sin(t+life.z*22.));}
 if(v.w<.14)gl_Position=vec4(4,4,2,1);
}
