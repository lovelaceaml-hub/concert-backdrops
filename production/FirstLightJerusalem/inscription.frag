#version 330
in vec2 uv;out vec4 color;uniform sampler2D glyph;uniform vec4 rect;uniform vec3 tint;uniform float opacity;
void main(){
 vec2 p=(uv-rect.xy)/rect.zw;
 if(any(lessThan(p,vec2(0.)))||any(greaterThan(p,vec2(1.))))discard;
 p.y=1.-p.y;
 float ink=texture(glyph,p).a;
 vec2 d=1./vec2(textureSize(glyph,0));
 float shade=texture(glyph,p-vec2(2.,3.)*d).a*.83;
 color=vec4(mix(vec3(.035,.028,.055),tint,ink/max(.00001,ink+shade*(1.-ink))),opacity*(ink+shade*(1.-ink)));
}
