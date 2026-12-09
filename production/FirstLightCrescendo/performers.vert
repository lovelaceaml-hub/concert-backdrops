#version 330
in vec3 p,light,nextP,nextLight;
in float size,nextSize;uniform mat4 vp;uniform float fraction,height,scale;out vec3 glow;
void main(){
 vec4 q=vp*vec4(mix(p,nextP,fraction),1);gl_Position=q;
 float pixel=height/1080.*(mix(size,nextSize,fraction)*1390.+20.)*scale/max(1.,q.w);
 gl_PointSize=clamp(.80+pixel,1.,31.);
 float fill=clamp(pixel+.15,.22,1.0);
 glow=mix(light,nextLight,fraction)*(.69+.08*scale)*fill;
}
