in vec3 radiance;
in float crossLight;
out vec4 outColor;
void main(){
    vec2 p=(gl_PointCoord-.5)*2.;
    float d=dot(p,p);
    float gem=exp(-d*9.)+.19*exp(-d*3.5);
    float streak=exp(-min(abs(p.x),abs(p.y))*37.-d*4.)*crossLight;
    outColor=vec4(radiance*(gem+streak)*smoothstep(1.,.78,d),0.);
}
