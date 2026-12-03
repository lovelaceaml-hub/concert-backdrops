in vec2 uv;
in vec3 at;
uniform sampler2D letters;
uniform float begin, end;
out vec4 rgba;
void main(){
    vec3 v=at-eye;
    float dist=length(v);
    vec2 earth=sphere(eye,v/dist,1.0);
    if(earth.x>0.0 && earth.x<dist) discard;
    vec2 ink=texture(letters,vec2(uv.x,1.0-uv.y)).rg;
    float tip=mix(-.11,1.15,ramp(begin,begin+1.20,seconds));
    float leave=1.0-ramp(end-.65,end,seconds);
    float written=ramp(-.08,.10,tip-uv.x+.013*sin(uv.y*40.0));
    float flare=exp(-pow((uv.x-tip)/.064,2.0));
    vec2 grid=floor(uv*vec2(176.0,91.0));
    vec2 cell=fract(uv*vec2(176.0,91.0))-.5;
    float dust=exp(-dot(cell,cell)*34.0)*pow(hash(grid),14.0)*ink.g;
    vec3 core=vec3(1.43,1.23,.88)*ink.r*written;
    vec3 spill=vec3(.53,.23,.075)*ink.g*(written+1.95*flare);
    float tail=exp(-pow((uv.y-(.30+.072*sin(uv.x*6.6+seconds*.43)))/.031,2.0));
    float train=tail*exp(-pow((uv.x-tip+.12)/.19,2.0))*ramp(.04,.11,uv.x)*(1.0-ramp(.91,.98,uv.x));
    vec3 winner=vec3(.85,.53,.17)*train*(.22+.22*attack)*ramp(begin,begin+.2,seconds);
    rgba=vec4((core+spill+winner+vec3(2.1,1.65,.62)*dust*flare*(.62+attack))*leave,1);
}
