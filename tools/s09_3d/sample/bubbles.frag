in vec2 uv;
in vec3 at;
in float facing;
uniform sampler2D letters;
uniform float word_index;
out vec4 rgba;
void main(){
    vec3 delta=at-eye;
    float d=length(delta);
    vec2 planet=sphere(eye,delta/d,1.008);
    if(planet.x>0.0 && planet.x<d) discard;
    vec2 p=(uv-.5)*vec2(2.9,1.0);
    vec2 q=abs(p-vec2(0.0,.065))-vec2(1.34,.365)+.28;
    float edge=length(max(q,0.0))+min(max(q.x,q.y),0.0)-.28;
    float lip=exp(-pow(edge/.029,2.0));
    float inner=1.0-smoothstep(-.04,.012,edge);
    float tail=max(abs(p.x+.79+(p.y+.25)*.28)-(.13+(p.y+.33)*.51),abs(p.y+.350)-.13);
    float spoke=exp(-pow(tail/.023,2.0))*.47;
    float fade=facing*ramp(13.5+word_index*.55,15.5+word_index*.58,seconds);
    vec3 tint=palette(mod(word_index*2.0+1.0,10.0));
    vec3 hue=mix(tint,vec3(1.0,.78,.46),.46);
    float ink=texture(letters,vec2(uv.x,1.0-uv.y)).r;
    rgba=vec4((hue*(lip*.31+inner*.071+spoke*.25)+vec3(1.0,.91,.69)*ink*.93)*fade,1);
}
