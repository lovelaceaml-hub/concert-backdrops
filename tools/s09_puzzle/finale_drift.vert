in vec4 seed;
out vec4 tint;
uniform float pastel;
void main(){
    float side=seed.x<.5?-1.:1.;
    float sway=sin(seed.w*TAU+time*.21);
    float west=(.25+.29*seed.y)*side;
    float slide=sin(seed.z*TAU+time*(.042+.013*seed.w))*.085;
    float lift=.05+.14*seed.z+.04*sway;
    float depth=2.2+5.2*seed.w;
    vec3 p=eye+forward*depth+(right*(west+slide)+up*(lift-.15))*depth;
    gl_Position=project(p);
    gl_PointSize=(6.+20.*pow(seed.z,3.))*resolution.y/1080.*4./depth;
    tint=vec4(campaign(int(seed.y*9.)),pastel*(.19+.30*seed.w));
}
