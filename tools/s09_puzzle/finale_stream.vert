in vec3 detail;
in vec2 outline;
out vec2 ribbon;
out vec3 color;
out float strength;
uniform float convergence, sealed, pastel;
void main(){
    float u=detail.x;
    float side=detail.z;
    float dir=side<.5?1.:-1.;
    float a=TAU*u+dir*(.35*time+.68);
    float tilt=side<.5?.29:-.30;
    vec3 ring=vec3(cos(a)*1.64,
                   tilt*cos(a)+.57*sin(a)+.045*sin(a*2.+side),
                   sin(a)*1.38);
    vec3 gathered=vec3(outline,-.32+.046*cos(TAU*u*4.+side));
    float settled=convergence;
    vec3 path=mix(ring,gathered,settled);
    float wave=pow(.5+.5*cos(a*2.-time*.8),6.);
    float sway=(1.-settled)*.026*sin(a*3.4-time*.61);
    float breadth=detail.y*(.042+wave*.026)*(1.-.21*settled);
    vec3 p=center+facing((path+vec3(.013*sin(a)*detail.y,breadth+sway,.014*detail.y))*radius);
    gl_Position=project(p);
    ribbon=vec2(u,detail.y);
    color=mix(vec3(1.0,.58,.15),vec3(1.11,.22,.40),side);
    float chord=.47*exp(-pow((time-1.54)/.47,2.))+.37*exp(-pow((time-3.79)/.61,2.));
    float flicker=.94+.06*sin(a*46.+time*3.7);
    strength=((.34+.49*wave+chord)*flicker)*(1.-sealed)*(.92+.24*piano)*(1.-pastel*.73);
}
