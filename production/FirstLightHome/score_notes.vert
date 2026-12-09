#version 330
in vec3 mark;in vec4 event;in vec3 tint;in float seed;
uniform mat4 vp;uniform float t;out vec3 radiance;out float flare,blur;
void main(){
 float age=t-event.x;float delay=mark.z*(1.1+1.75*event.w);float u=(age-delay)/(7.3+2.8*event.w);
 float side=event.z>.52?1.:-1.;float family=event.y;
 vec3 source=vec3(side*(2.+8.*event.w),2.+2.*event.z,5.+5.*event.w);
 float bend=.8+2.7*event.z;
 vec3 p=source+vec3(side*(19.*u+3.*sin(4.1*u+bend)-3.*sin(bend)),
       (7.+3.*event.w)*sin(2.85*u)+9.*u*u, -16.*u+4.*sin(3.2*u+family)*u);
 vec4 q=vp*vec4(p,1.);
 float angle=side*(.18+.34*sin(bend+u*5.));vec2 off=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*mark.xy;
 q.xy+=off*vec2(.5625,1.)*(1.8+1.1*event.z);gl_Position=q;
 if(u<0.||u>1.)gl_Position=vec4(3.,3.,3.,1.);
 gl_PointSize=clamp((1.6+1.7*seed)*48./max(12.,q.w),1.,4.);
 float fade=smoothstep(0.,.12,u)*(1.-smoothstep(.67,1.,u));
 float wake=mark.z>0.?.67*pow(1.-mark.z,1.25):1.;radiance=tint*(.36+.87*seed)*fade*wake;flare=.40;blur=.02;
}
