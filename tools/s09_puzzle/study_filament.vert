in vec3 strip;
out vec2 ribbon;
out vec3 color;
out float strength;
void main(){
    float lane=strip.z;
    float halfIndex=step(1.5,lane);
    float side=2.*halfIndex-1.;
    float segment=strip.x;
    float angle=segment*TAU;
    vec3 heart=heartPath(angle,halfIndex);
    vec3 tangent=normalize(heartPath(angle+.002,halfIndex)-heartPath(angle-.002,halfIndex));
    vec3 across=normalize(cross(tangent,normalize(eye)));
    float drawn=clamp((time-21.8-halfIndex*.47)/4.36,0.,1.);
    float reveal=1.-smoothstep(drawn-.10,drawn+.025,fract(segment+.57));
    float wave=pow(.5+.5*cos(angle*2.0-time*.91*side),5.);
    float strand=mod(lane,2.);
    float width=strip.y*(.026+.015*wave)*(1.+strand*.78);
    vec3 p=center+heart+across*(width+strand*.037*sin(angle*9.+time*.62));
    p.z+=strand*.045*sin(angle*11.-time*.42);
    if(mirror) p.y=2.*floorLevel-p.y;
    gl_Position=project(p);
    ribbon=vec2(segment,strip.y);
    color=goldRose(halfIndex);
    float climax=exp(-pow((time-26.2)/1.3,2.));
    strength=reveal*smoothstep(21.8,23.2,time)*(1.-.54*smoothstep(28.2,35.8,time))*(.40+.53*wave+.53*climax)*
             (1.-.38*strand)*(mirror?.24:1.);
}
