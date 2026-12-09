#version 330
in vec4 shape,details;in vec4 root;in vec3 act;
uniform mat4 vp;uniform vec3 eye;uniform float T,energy,scalePx;
out vec3 color;out float crossRay,rot;
mat2 turn(float a){return mat2(cos(a),-sin(a),sin(a),cos(a));}
void main(){
 vec3 p=shape.xyz;float s=details.x,mat=details.y,limb=details.z,seed=details.w,phase=root.w*.86;
 float beat=T*3.07+phase;
 if(limb>.5&&limb<2.5){
  vec3 joint=vec3(limb<1.5?.24:-.24,1.40,.08);
  p.yz=joint.yz+turn((limb<1.5?.46:-.34)*sin(beat)+.14*sin(beat*.5))*(p.yz-joint.yz);
 }else if(limb>2.5&&limb<3.5)p+=vec3(.61,.05,.53)*.12*sin(beat+.38);
 else if(limb>3.5)p.x+=.004*sin(T*32.+p.z*6.);
 p.x+=.024*sin(beat*.26)*p.y;p.y+=.007*sin(beat*.72)*smoothstep(.65,1.4,p.y);
 float voice=1.;if(mat>3.5){
  float life=fract(T*(.20+.09*s)+seed);p+=vec3(.10*life*sin(s*45.+life*6.),life*(.36+.8*energy),.10*life*cos(s*32.));
  voice=.54*(1.-life)*energy;
 }
 p.xz=turn(act.y)*p.xz;p=p*act.x+root.xyz;
 vec4 cl=vp*vec4(p,1.);gl_Position=cl;
 float highlight=pow(.5+.5*sin(s*311.+seed*36.+T*.75),12.);
 vec3 coat=mix(vec3(.18,.39,.78),vec3(.77,.69,.70),s*.69);
 if(act.z>.5&&act.z<1.5)coat=mix(vec3(.24,.35,.57),vec3(.81,.73,.63),s*.63);
 if(shape.y>1.46&&mat<.5)coat=mix(vec3(.54,.30,.24),vec3(.95,.73,.50),s);
 color=mat<.5?coat:(mat>3.5?vec3(1.,.80,.57):mix(vec3(1.,.45,.15),vec3(1.,.88,.64),s));
 color*=voice*(.57+.83*s+highlight*1.28)*(.86+.25*energy);
 float size=shape.w*(scalePx*1040.)/max(.1,cl.w)*act.x;
 gl_PointSize=clamp(size*(1.28+.9*highlight),1.,18.*scalePx);
 crossRay=step(.981,s);rot=.23;
 if(cl.w<.1)gl_Position=vec4(5.,5.,3.,1.);
}
