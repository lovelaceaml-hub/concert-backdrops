#version 330
in vec2 uv;out vec4 final;
uniform sampler2D frameTex;uniform float T,screenH;
vec3 tap(float lod){
 vec2 t=vec2(1./1.77778,1.)*exp2(lod)/(screenH);
 return (textureLod(frameTex,uv+vec2(t.x,t.y)*.52,lod).rgb+textureLod(frameTex,uv+vec2(-t.x,t.y)*.52,lod).rgb+
 textureLod(frameTex,uv+vec2(t.x,-t.y)*.52,lod).rgb+textureLod(frameTex,uv-vec2(t.x,t.y)*.52,lod).rgb)*.25;
}
void main(){
 vec3 c=textureLod(frameTex,uv,0.).rgb;
 c+=.13*tap(2.)+.135*tap(4.)+.085*tap(6.);
 c*=.97-.17*pow(length((uv-.5)*1.18),2.);
 c=max(c,vec3(0.)); c=c/(c+.73)*1.25;
 c=pow(clamp(c,0.,1.),vec3(.77));
 float g=fract(sin(dot(gl_FragCoord.xy+fract(T)*24.,vec2(12.9898,78.233)))*43758.5453);
 final=vec4(clamp(c+(g-.5)/310.,0.,1.),1.);
}
