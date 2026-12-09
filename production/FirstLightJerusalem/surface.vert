#version 330
in vec3 p,normal;in vec4 r0,r1,r2;in vec3 tint;in float material;
uniform mat4 vp;out vec3 wp,nrm,albedo,local;flat out int mat;
void main(){mat3 rot=transpose(mat3(r0.xyz,r1.xyz,r2.xyz));wp=rot*p+vec3(r0.w,r1.w,r2.w);
 nrm=normalize(transpose(inverse(rot))*normal);mat=int(material+.1);albedo=tint;local=p;gl_Position=vp*vec4(wp,1);}
