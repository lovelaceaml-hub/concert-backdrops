in vec4 tint;
out vec4 outColor;
void main(){
    vec2 uv=vec2(gl_PointCoord.x-.5,.48-gl_PointCoord.y)*2.3;
    uv.x=abs(uv.x);
    float heart;
    if(uv.y+uv.x>1.) heart=length(uv-vec2(.25,.75))-.3535;
    else heart=sqrt(.5*min(dot(uv-vec2(0.,1.),uv-vec2(0.,1.)),dot(uv-uv.x*.5-uv.y*.5,uv-uv.x*.5-uv.y*.5)))*sign(uv.x-uv.y);
    float a=1.-smoothstep(-.13,.065,heart);
    outColor=vec4(tint.rgb,tint.a*a);
}
