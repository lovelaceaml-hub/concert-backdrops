uniform sampler2D paint;
uniform float build, layer, pastel;
in vec2 uv;
out vec4 outColor;
void main(){
    vec4 ink=texture(paint,vec2(uv.x,1.-uv.y));
    if(ink.a<.006) discard;
    float order=layer<.5?(.72*(1.-uv.y)+.28*abs(uv.x-.5)):
                 layer<1.5?length((uv-vec2(.50,.66))*vec2(.94,1.19)):
                 .62*(1.-uv.y)+.36*abs(uv.x-.5);
    float write=smoothstep(order-.076,order+.10,build);
    float glow=exp(-pow((order-build)*13.,2.));
    vec3 gold=mix(vec3(.92,.37,.12),vec3(.82,.15,.31),smoothstep(.45,.65,uv.x));
    vec3 color=srgb(ink.rgb)*(1.+.12*(1.-pastel))+
               gold*glow*(1.-pastel)*.35;
    outColor=vec4(color,ink.a*write);
}
