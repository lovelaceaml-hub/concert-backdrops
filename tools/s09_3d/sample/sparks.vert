in vec4 mote;
out vec3 at;
out vec3 style;
void main(){
    float i=mote.x, life=mote.y, hue=mote.z, size=mote.w;
    float t=seconds;
    float u=fract(i+t*(.012+.033*life));
    float x=mix(-1.56,1.53,u);
    float z=.41+.16*sin(u*11.0+.18*t+hue*4.0)+.16*(life-.5);
    if(hue>.72) z-=.89;
    float h=(.042+.145*life+.052*sin(t*(.4+.3*hue)+i*129.0));
    at=normalize(vec3(x,-1,z))*(1.0+h);
    float arrival=embrace(t);
    vec3 hpos=heart(u,hue*8.0);
    hpos*=1.0+(life-.45)*(.22+.35*exp(-pow((t-heart_peak)/1.13,2.0)));
    hpos+=normalize(eye)*(.12*sin(hue*49.0+i*131.0));
    at=mix(at,hpos,arrival*(.66+.34*step(.25,hue)));
    vec3 v=at-eye;
    float d=dot(v,forward);
    vec2 xy=vec2(dot(v,right)/(lens*(res.x/res.y)),dot(v,up)/lens);
    gl_Position=vec4(2.0*xy+(2.0*shift-1.0)*d,d-.012,d);
    float scale=shot>1.5?1.54:1.0;
    gl_PointSize=clamp((2.3+pow(size,2.4)*8.0)*(res.y/1080.0)*scale/(0.32+d*.43),1.0,24.0);
    style=vec3(hue,size,mix(ramp(.0,.10,u)*(1.0-ramp(.9,1.0,u)),1.0,arrival));
}
