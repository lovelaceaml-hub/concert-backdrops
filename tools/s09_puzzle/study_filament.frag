in vec2 ribbon;
in vec3 color;
in float strength;
out vec4 outColor;
void main(){
    float x=abs(ribbon.y);
    float shape=exp(-x*x*8.)*.63+exp(-x*x*2.9)*.31;
    float grain=.72+.28*cos(ribbon.x*270.+sin(ribbon.x*92.)*2.6);
    outColor=vec4(color*shape*grain*strength*smoothstep(1.,.64,x),0.);
}
