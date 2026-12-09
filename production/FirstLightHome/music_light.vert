#version 330
in vec3 source,dyecolor;in vec4 seed;
uniform mat4 vp;uniform vec3 ages,weights;uniform float t,strength,voice,air,loud,progress;
out vec3 radiance;out float flare,blur;
void main(){
 int band=int(min(2.,floor(seed.x*3.)));
 float age=ages[band]-.17*seed.w, life=1.52+.90*seed.z;
 // A sustained phrase arches from the live section, while individual attacks
 // send brighter accents up the same path.
 bool sustained=seed.x<.42;
 if(sustained)age=fract(t*(.39+.10*seed.y)+seed.y*19.75)*life;
 float u=age/life;
 float env=smoothstep(-.005,.055,age)*(1.-smoothstep(.42,1.,u));
 float section=source.z<7.?voice:mix(loud,air,seed.y);
 float k=max(.0,age), side=sign(source.x+.03);
 vec3 p=source+vec3(side*(.35+2.0*seed.z)*k*k+.33*sin(6.*k+seed.z*21.)*k,
    k*(2.9+3.7*seed.y)+.45*k*k, -k*(.7+3.*seed.w));
 p.x-=source.x*.28*k; p.z-=k*k*1.18;
 p.xz+=k*vec2(cos(seed.y*62.),sin(seed.y*62.))*(.23+seed.z*.62);
 vec4 clip=vp*vec4(p,1.);gl_Position=clip;
 float jewel=pow(seed.z,6.);
 radiance=dyecolor*(.92+2.2*jewel)*env*(.63+1.6*section)*(sustained?.61:.72+weights[band])*strength;
 gl_PointSize=clamp((2.7+5.8*seed.y+17.*jewel)*45./max(12.,clip.w),1.,28.);
 flare=.1+.9*jewel;blur=0.;
}
