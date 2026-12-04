in vec3 position, normal;
in float surfaceType;
out vec3 location, norm;
out float kind;
uniform bool mirror;
uniform float floorLevel;
void main(){
    vec3 p=position;
    vec3 n=normal;
    if(surfaceType>1.5) {
        float turn=-.20+.48*smoothstep(10.8,22.8,time)+.035*sin(time*.24);
        mat2 orbit=mat2(cos(turn),sin(turn),-sin(turn),cos(turn));
        p.xz=orbit*p.xz;
        n.xz=orbit*n.xz;
    }
    location=p;
    norm=n;
    kind=surfaceType;
    if(mirror) p.y=2.*floorLevel-p.y-.007;
    gl_Position=project(p);
}
