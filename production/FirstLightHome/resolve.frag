#version 330
uniform sampler2D rendered;out vec4 color;
void main(){
 ivec2 p=2*ivec2(gl_FragCoord.xy);
 vec3 a=texelFetch(rendered,p,0).rgb,b=texelFetch(rendered,p+ivec2(1,0),0).rgb;
 vec3 c=texelFetch(rendered,p+ivec2(0,1),0).rgb,d=texelFetch(rendered,p+ivec2(1,1),0).rgb;
 color=vec4(sqrt(.25*(a*a+b*b+c*c+d*d)),1.);
}
