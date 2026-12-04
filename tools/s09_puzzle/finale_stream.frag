in vec2 ribbon;
in vec3 color;
in float strength;
out vec4 outColor;
void main(){
    float d=abs(ribbon.y);
    float thread=.74*exp(-d*d*12.)+.31*exp(-d*d*2.7);
    float silk=.74+.26*cos(ribbon.x*360.+sin(ribbon.x*80.)*2.2);
    outColor=vec4(color*thread*silk*strength*smoothstep(1.,.70,d),0.);
}
