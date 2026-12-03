in vec3 at;
in vec3 style;
out vec4 rgba;
void main(){
    vec3 dir=at-eye;
    float d=length(dir);
    vec2 planet=sphere(eye,dir/d,1.004);
    if(planet.x>0.0 && planet.x<d) discard;
    vec2 q=(gl_PointCoord-0.5)*2.0;
    float bead=exp(-dot(q,q)*9.5);
    float star=exp(-abs(q.x)*3.5-abs(q.y)*29.0)+exp(-abs(q.x)*29.0-abs(q.y)*3.5);
    float wave=pow(0.5+0.5*sin(seconds*(1.5+style.x*4.0)+style.y*733.0),2.9);
    vec3 tint=palette(floor(style.x*10.0));
    tint=mix(tint,vec3(1.0,.78,.41),.16);
    float triangle=ramp(.04,.22,1.0-(abs(q.x)*1.25+abs(q.y+.24)*1.2));
    float chip=step(.58,style.y)*step(.74,style.x)*triangle*.33;
    bead+=chip;
    float growth=ramp(8.9+style.x*3.4,13.0+style.x*3.0,seconds);
    rgba=vec4(tint*(bead+star*style.y*.55)*wave*style.z*growth*(.55+.96*attack)*1.51,1);
}
