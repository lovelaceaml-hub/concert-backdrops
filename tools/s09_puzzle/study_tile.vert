in vec3 position, normal, moveAxis;
in vec4 movement;
in vec2 detail;
out vec3 surface, norm, location;
out vec2 material;
flat out int hue;
out float seated;
uniform bool mirror;
uniform float floorLevel;
void main(){
    float place=smoothstep(6.4,11.58,time);
    float yieldMove=smoothstep(3.15,6.65,time)*(1.-smoothstep(10.70,12.70,time));
    vec3 side=normalize(cross(vec3(0.,1.,0.),moveAxis));
    vec3 drift=moveAxis*(.31+.06*sin(.75*time)) - side*(.43-.10*sin(time*.43))
              +vec3(0.,.45+.05*cos(time*.7),.34);
    float hover=step(20.5,movement.z);
    float yielding=step(19.5,movement.z)*(1.-hover);
    float turn=.42*hover*(1.-place);
    mat2 angle=mat2(cos(turn),sin(turn),-sin(turn),cos(turn));
    vec3 model=position;
    model.xy=moveAxis.xy+angle*(position.xy-moveAxis.xy);
    model+=drift*hover*(1.-place);
    model+=yieldMove*(.26*side+moveAxis*.17+vec3(0.,.25,.12))*yielding;
    location=center+radius*model;
    norm=normal;
    norm.xy=angle*norm.xy;
    surface=normalize(position);
    material=detail;
    hue=int(mod(movement.z,9.));
    seated=1.-hover*(1.-place)-.64*yielding*yieldMove;
    vec3 target=location;
    if(mirror) target.y=2.*floorLevel-location.y;
    gl_Position=project(target);
    if(mirror) gl_Position.y+=.0025*sin(target.z*5.+time*.55)*gl_Position.w;
}
