uniform sampler2D scene, bloom, depthMap;
uniform float focus;
in vec2 uv;
out vec4 outColor;
void main(){
    float z=texture(depthMap,uv).r;
    float depth=.18/(1.006-(2.*z-1.));
    float scatter=clamp(abs(depth-focus)*(6.8-5.2*world),0.,7.);
    if(z>.9999) scatter=2.3;
    vec3 c=texture(scene,uv).rgb*.45;
    for(int i=0;i<6;i++){
        float a=6.2831853*float(i)/6.;
        vec2 delta=vec2(cos(a),sin(a))*scatter/resolution;
        c+=texture(scene,uv+delta).rgb*.0916667;
    }
    c+=texture(bloom,uv).rgb*.57;
    vec2 p=(uv-.5)*vec2(1.,.79);
    c*=1.-dot(p,p)*.62;
    c=c/(1.+.28*c);
    outColor=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1.);
}
