in vec3 radiance;
in vec2 appearance;
out vec4 outColor;
void main(){
    vec2 p=(gl_PointCoord-.5)*2.;
    float r=length(p);
    float core=exp(-r*r*16.);
    float halo=exp(-r*r*4.)*(.25+.28*appearance.y);
    float spokes=exp(-min(abs(p.x),abs(p.y))*47.-r*4.4)*appearance.x*.84;
    outColor=vec4(radiance*(core+halo+spokes)*smoothstep(1.,.74,r),0.);
}
