in vec2 corner;
uniform vec4 layout_box;
uniform float begin, end;
out vec2 uv;
out vec3 at;
void main() {
    float write=ramp(begin,begin+1.2,seconds);
    float leave=ramp(end-.9,end,seconds);
    float distance=0.89+.10*write+.09*leave+.10*shot;
    vec2 center=layout_box.xy+vec2(.019*(1.0-write),-.020*(1.0-write)+.013*leave);
    vec2 place=center+corner*layout_box.zw*.5;
    vec3 ray=forward+lens*(right*(place.x-shift.x)*res.x/res.y+up*(place.y-shift.y));
    at=eye+distance*ray;
    at+=forward*(.04*corner.x*corner.x+.03*corner.x*(1.0-write));
    vec3 v=at-eye;
    float d=dot(v,forward);
    vec2 xy=vec2(dot(v,right)/(lens*res.x/res.y),dot(v,up)/lens);
    gl_Position=vec4(2.0*xy+(2.0*shift-1.0)*d,d-.012,d);
    uv=corner*.5+.5;
}
