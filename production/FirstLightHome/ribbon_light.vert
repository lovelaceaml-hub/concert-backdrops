#version 330
in vec3 source,dyecolor;in vec4 seed;
uniform mat4 vp;uniform vec3 ages,weights;uniform float t,strength,voice,air,loud;
out vec3 radiance;out float flare,blur;
void main(){
 float choir=1.-smoothstep(6.,9.,source.z);
 float family=floor(seed.x*7.), f=family*.89+source.x*.034;
 float phase=t*(.090+.026*seed.z)+seed.y+source.z*.023;
 float u=fract(phase);
 float variation=sin(f+4.4*u+.32*t);
 float reach=.72+seed.w*.56;
 vec3 arc=vec3((sin(f*.94+.9)*21.*u+sin(u*5.6+f)*5.5*u-source.x*.73*u),
   (10.+5.5*choir)*sin(1.72*u)+8.*u*u+3.5*u*variation,
   -u*(20.+11.*seed.z)+4.*u*sin(f+u*5.));
 vec3 p=source+reach*arc;
 p+=u*(.45+u*1.4)*vec3(sin(18.*u+6.*seed.z+f),cos(16.*u+6.*seed.z+f),sin(f+9.*u));
 // A delayed glint chases the length of each ribbon without restarting its curve.
 int k=int(mod(family,3.));float chase=exp(-pow((u-ages[k]*.47)*8.,2.))*weights[k];
 float envelope=smoothstep(.0,.035,u)*(1.-smoothstep(.79,1.,u));
 float power=mix(loud,voice,choir);
 float jewel=pow(seed.w,8.);
 vec4 q=vp*vec4(p,1.);gl_Position=q;
 gl_PointSize=clamp((2.8+4.*seed.z+9.*jewel+5.*chase)*43./max(12.,q.w),1.,26.);
 radiance=mix(dyecolor,vec3(1.4,1.14,.78),.24*jewel)*envelope*(.38+.65*power+.8*air+1.35*chase)*strength*(.45+1.6*jewel);
 flare=.20+.8*jewel;blur=.03;
}
