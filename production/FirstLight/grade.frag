#version 330
in vec2 uv;out vec4 result;uniform sampler2D frameTex;uniform float T,screenH,dawn,energy,day,card;
void main(){
 vec3 c=textureLod(frameTex,uv,0.).rgb;vec3 b=textureLod(frameTex,uv,2.7).rgb*.12+textureLod(frameTex,uv,4.8).rgb*.16+textureLod(frameTex,uv,6.7).rgb*.10;
 c+=b*(.72+.77*dawn);c*=mix(.74,1.65,dawn)*(.94+.12*energy)*(1.-.21*card);
 c*=1.-.17*pow(length((uv-.5)*1.25),2.);
 c=max(c,vec3(0.));c=c/(c+.70)*1.18;c=pow(clamp(c,0.,1.),vec3(.76));
 float lum=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(lum),c,1.13);
 c=mix(c,mix(vec3(.97,.87,.84),vec3(.69,.86,.99),smoothstep(.10,.95,uv.y)),day*.69);
 result=vec4(clamp(c,0.,1.),1.);
}
