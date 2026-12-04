in vec3 radiance;
in float scale;
out vec4 outColor;
void main(){
    vec2 p=(gl_PointCoord-.5)*2.;
    float r=dot(p,p);
    float light=exp(-r*8.)+scale*.29*exp(-r*3.);
    outColor=vec4(light*radiance*smoothstep(1.,.78,r),0.);
}
