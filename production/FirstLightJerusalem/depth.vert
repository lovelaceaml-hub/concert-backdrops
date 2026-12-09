#version 330
in vec3 p;in vec4 r0,r1,r2;uniform mat4 lamp;
void main(){vec4 q=vec4(p,1.);gl_Position=lamp*vec4(dot(r0,q),dot(r1,q),dot(r2,q),1.);}
