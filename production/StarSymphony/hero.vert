#version 330
in vec3 position,inColor;in float radius,seed;
uniform mat4 vp;uniform float T,scalePx,energy,birth,effect;
out vec3 color;out float crossRay,rot;
void main(){
 vec3 p=position;
 if(effect>2.5){
  float age=max(0.,T-seed*16.);
  float angle=seed*171.+T*.42;
  p=vec3(.032,-.735,.55)+vec3((.11+.26*age)*cos(angle)*min(1.,seed*40.),age*(.12+.33*seed)*min(1.,seed*50.),.03+(.08+.13*age)*sin(angle)*min(1.,seed*40.));
 }else if(effect>1.5){
  float s=fract(seed+T*(.05+.025*seed));p.y+=s*2.;p.x+=.28*sin(s*5.+seed*10.);
 }
 vec4 c=vp*vec4(p,1.); gl_Position=c;
 float lit=smoothstep(-.016,.016,birth-seed);
 color=inColor*lit*(.77+.23*sin(T*(.67+seed*1.3)+seed*86.))*(1.+energy*.45);
 if(effect>2.5)color*=seed<.001?4.2:2.7;
 gl_PointSize=clamp(radius*scalePx*(.65+2.25/sqrt(max(.3,c.w))),1.,180.*scalePx);
 crossRay=1.;rot=.13+.13*sin(T*.11+seed);
 if(c.w<.12||lit<.001)gl_Position=vec4(4.,4.,2.,1.);
}
