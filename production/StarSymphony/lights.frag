#version 330
in vec3 color;in float crossRay,rot;out vec4 outC;
void main(){
 vec2 p=gl_PointCoord*2.-1.;p=mat2(cos(rot),-sin(rot),sin(rot),cos(rot))*p;
 float d=length(p);float k=exp(-d*d*13.)+.11*exp(-d*d*2.5);
 float rays=(exp(-abs(p.x)*35.)*exp(-abs(p.y)*2.9)+exp(-abs(p.y)*41.)*exp(-abs(p.x)*2.8));
 k+=crossRay*.92*rays;
 outC=vec4(color*k*(1.-smoothstep(.72,1.,d)),1.);
}
