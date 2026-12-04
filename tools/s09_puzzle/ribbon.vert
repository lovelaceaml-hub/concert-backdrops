in vec3 strip;
out vec2 path;
flat out int lane;
void main() {
    path=strip.xy;
    lane=int(strip.z);
    float angle=TAU*strip.x;
    float offset=strip.z*.52;
    float direction=lane%2==0?1.:-1.;
    float span=angle+time*.085*direction;
    vec3 trail=vec3(cos(span),sin(span)*.44,sin(span)*.86);
    float incline=.33+offset*.31;
    mat2 lean=mat2(cos(incline),sin(incline),-sin(incline),cos(incline));
    trail.xy=lean*trail.xy;
    trail*=1.13+strip.z*.056;
    float c=cos(angle), s=sin(angle);
    vec3 heart=vec3(.98*s*s*s, (13.*c-5.*cos(2.*angle)-2.*cos(3.*angle)-cos(4.*angle))*.059+.18,
                    -.15+.41*cos(angle+offset));
    heart.x+=(direction*.50);
    vec3 shape=mix(trail,heart,smoothstep(35.7,40.5,time));
    shape+=strip.y*vec3(.005,.035+.007*sin(span*8.+time*.5+offset),.010);
    gl_Position=project(center+facing(shape)*radius);
}
