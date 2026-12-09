#version 330
in vec3 pos,norm,tint;in float material;
uniform mat4 vp,model;uniform float form,mirror;
out vec3 wp,n,col,localPos;out float mat;
void main(){localPos=pos;vec4 x=model*vec4(pos,1);x.y*=mirror;wp=x.xyz;n=normalize(mat3(model)*norm);n.y*=mirror;col=tint;mat=material;gl_Position=vp*x;}
