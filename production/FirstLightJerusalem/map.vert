#version 330
in vec3 p;in vec4 seed;uniform mat4 vp;uniform vec3 eye;uniform float growth,time;out vec3 col;out float nova;
void main(){gl_Position=vp*vec4(p,1.);vec3 n=normalize(p);
 float u=seed.x,start=seed.y;float age=(growth-start)*2.9;float live=smoothstep(u-.045,u+.025,age);
 float pulse=exp(-abs(age-u)*13.);float dotty=seed.z;float visible=smoothstep(-.1,.1,dot(n,normalize(eye-p)));
 col=mix(vec3(.68,.37,.10),vec3(1.5,1.02,.55),dotty)*visible*live*(.53+1.3*pulse+.05*sin(time*2.+u*8.));
 gl_PointSize=clamp((2.+9.*dotty+12.*pulse*dotty)*sqrt(11./max(2.,gl_Position.w)),1.,39.);nova=dotty;}
