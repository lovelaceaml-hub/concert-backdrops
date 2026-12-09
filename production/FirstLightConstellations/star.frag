#version 330
in vec3 radiance;in float flare,blur;out vec4 color;
void main(){
 vec2 p=2.*(gl_PointCoord-.5);float q=dot(p,p);
 float core=exp(-q*(12.-5.*blur)),halo=.13*exp(-q*4.6);
 float rays=exp(-abs(p.x)*29.-abs(p.y)*6.)+exp(-abs(p.y)*34.-abs(p.x)*5.);
 color=vec4(radiance*(core+halo+flare*.42*rays)*(1.-smoothstep(.55,1.,q)),1.);
}
