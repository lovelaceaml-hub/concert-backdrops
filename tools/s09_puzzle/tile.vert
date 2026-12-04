in vec3 position, normal, moveAxis;
in vec4 movement;
in vec2 detail;
out vec3 surface, norm, location;
out vec2 material;
flat out int hue;
out float seated;
void main() {
    float phase=smoothstep(movement.x,movement.y,time);
    vec3 tangent=normalize(cross(moveAxis,vec3(0,1,.001)));
    vec3 lift=normalize(cross(tangent,moveAxis));
    float yieldMove=smoothstep(30.8,33.2,time)*(1.-smoothstep(35.7,37.3,time));
    vec3 drift=moveAxis*(.40+.09*sin(time*.64+movement.z))
              +tangent*(movement.w*.32+.095*cos(time*.48+movement.z))
              +lift*(.22*sin(movement.z)+.055*sin(time*.74+movement.z));
    float displaced=step(.01,movement.x);
    drift*=displaced*(1.-phase);
    drift+=(lift*.32+tangent*.25)*yieldMove*step(8.5,movement.z);
    float tilt=.44*sin(movement.z*.8)*(1.-phase)*displaced;
    mat2 turn=mat2(cos(tilt),sin(tilt),-sin(tilt),cos(tilt));
    vec3 rotated=position;
    rotated.xy=moveAxis.xy+turn*(position.xy-moveAxis.xy);
    vec3 n=normal;
    n.xy=turn*n.xy;
    surface=normalize(position);
    float spin=.25+time*.013;
    mat2 orbit=mat2(cos(spin),sin(spin),-sin(spin),cos(spin));
    rotated.xz=orbit*rotated.xz;
    drift.xz=orbit*drift.xz;
    n.xz=orbit*n.xz;
    location=center+radius*(rotated+drift);
    norm=n;
    material=detail;
    hue=int(mod(movement.z,9.));
    seated=phase;
    gl_Position=project(location);
}
