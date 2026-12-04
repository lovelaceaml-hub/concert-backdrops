in vec3 shade;
in vec2 style;
out vec4 outColor;
void main() {
    vec2 p=(gl_PointCoord-.5)*2.;
    float d=length(p);
    float jewel=exp(-d*d*13.);
    float halo=exp(-d*d*3.4)*(.22+.32*style.x);
    float crossGlint=exp(-min(abs(p.x),abs(p.y))*37.-d*4.)*style.y;
    float light=(jewel*(1.-style.x*.83)+halo+crossGlint)*smoothstep(1.,.74,d);
    outColor=vec4(shade*light,light);
}
