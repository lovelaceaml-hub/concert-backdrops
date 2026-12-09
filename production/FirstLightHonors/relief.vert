#version 330
in vec3 pos;in vec2 tc;in float edge;
uniform mat4 vp,model;out vec3 wp;out vec2 uv;out float metal;
void main(){vec4 w=model*vec4(pos,1);wp=w.xyz;uv=tc;metal=edge;gl_Position=vp*w;}
