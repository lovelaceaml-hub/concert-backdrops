#version 330
in vec3 position,normal; in float material;
uniform mat4 vp;uniform float T,energy,mode;
out vec3 wp,nrm,local; flat out int mat;
mat2 turn(float a){return mat2(cos(a),-sin(a),sin(a),cos(a));}
void main(){
 vec3 p=position,n=normal;mat=int(material+.2);local=p;
 if(mode==1.&&mat==8){p.x+=.36*sin(T*2.4);p.y+=.030*sin(T*2.4);}
 if(mode==2.&&mat==3)p.x+=.009*sin(T*26.+p.z*11.)*sin(p.y*2.);
 if(mode==3.){
  float k=p.z*.19+T*.23; float yy=1.5*sin(k)+.36*sin(p.z*.48-T*.26);
  float xx=2.6*sin(p.z*.14+T*.22)+1.4*sin(p.z*.22-T*.11);
  float bank=.45*sin(p.z*.17+T*.17);
  p.xy=turn(bank)*p.xy;n.xy=turn(bank)*n.xy;p+=vec3(xx,yy,0.);
 }
 if(mode==4.){float a=-T*.036+.37;p.xz=turn(a)*p.xz;n.xz=turn(a)*n.xz;p.xy=turn(.22)*p.xy;n.xy=turn(.22)*n.xy;}
 wp=p; nrm=n;gl_Position=vp*vec4(p,1.);
}
