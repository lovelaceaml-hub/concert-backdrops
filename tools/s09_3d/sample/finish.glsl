uniform sampler2D scene, glow;
in vec2 uv;
out vec4 rgba;
void main(){
    vec3 c=texture(scene,uv).rgb+.60*texture(glow,uv).rgb;
    float emerge=ramp(9.3,12.1,seconds)*(1.0-ramp(18.3,19.5,seconds));
    float beam=.46+.029*sin(3.5*uv.x+.14*seconds);
    float wake=exp(-pow((uv.y-beam)/.071,2.0))*ramp(.012,.14,uv.x)*(1.0-ramp(.32,.53,uv.x));
    c+=vec3(.037,.022,.008)*wake*emerge;
    float light=1.02-.13*dot((uv-.5)*1.42,(uv-.5)*1.42);
    c=max(c,0.0)*light;
    if (any(isnan(c)) || any(isinf(c))) c=vec3(0.009,0.014,0.028);
    c=pow(1.0-exp(-c*1.19),vec3(1.0/2.2));
    c+=(hash(gl_FragCoord.xy+floor(seconds*60.0))-.5)*.0045;
    rgba=vec4(c,1);
}
