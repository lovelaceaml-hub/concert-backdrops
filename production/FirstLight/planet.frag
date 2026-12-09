#version 330
in vec3 wp,normal;out vec4 c;uniform sampler2D earthDay,earthNight;uniform sampler3D vol;
uniform vec3 eye,center;uniform float t,dawn,pulse,resolve;
void main(){
 vec3 n=normalize(normal);float a=t*.033+1.36;vec3 q=n;q.xy=mat2(.982,-.189,.189,.982)*q.xy;q.xz=mat2(cos(a),-sin(a),sin(a),cos(a))*q.xz;
 vec2 uv=vec2(.5+atan(q.x,q.z)/6.2831853,.5-asin(clamp(q.y,-1.,1.))/3.14159);
 vec3 albedo=texture(earthDay,uv).rgb;vec3 cities=texture(earthNight,uv).rgb;
 vec3 sun=normalize(vec3(-.83,.36,mix(-.47,.22,dawn)));vec3 v=normalize(eye-wp);
 float sunDot=dot(n,sun),day=max(sunDot,0.),rim=pow(1.-max(0.,dot(n,v)),3.25);
 vec3 pos=q*1.64+vec3(.18*t*.013,.024*t*.013,t*.0015);pos.x+=.15*sin(q.y*8.+q.z*2.);
 float cl=texture(vol,pos*.26).r*.49+texture(vol,pos*.79).r*.28+texture(vol,pos*2.4).r*.16+texture(vol,pos*5.6).r*.07;
 float clouds=smoothstep(.45,.68,cl+.045*sin(q.y*17.+q.x*3.));
 vec3 surface=pow(albedo,vec3(1.55))*(vec3(.13,.22,.46)+day*vec3(2.,1.56,1.00));
 surface=mix(surface,vec3(.044,.082,.15)+day*vec3(1.48,1.25,1.02),clouds*.8);
 surface+=cities*vec3(1.81,.97,.39)*(1.-smoothstep(-.21,.31,sunDot))*(1.-.76*clouds);
 surface+=mix(vec3(.12,.43,1.30),vec3(1.8,.71,.18),smoothstep(-.03,.31,sunDot))*rim*(.54+.58*dawn);
 c=vec4(surface,1.);
}
