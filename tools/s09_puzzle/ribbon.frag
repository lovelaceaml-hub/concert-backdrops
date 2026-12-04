in vec2 path;
flat in int lane;
out vec4 outColor;
void main() {
    int hues[4]=int[4](0,1,4,7);
    float direction=lane%2==0?1.:-1.;
    float head=fract(path.x-direction*time*.068+float(lane)*.21);
    float shape=pow(max(0.,1.-abs(path.y)),1.4);
    float dust=.66+.34*sin(path.x*172.+sin(path.x*25.+time*.7));
    float ribbon=(.11+.87*pow(head,5.))*dust*shape;
    float rise=smoothstep(8.9,13.7,time);
    float late=smoothstep(33.0,38.0,time);
    vec3 tint=mix(campaign(hues[lane]),lane%2==0?vec3(1.,.13,.36):vec3(1.,.52,.12),late);
    outColor=vec4(tint*ribbon*rise*(.65+.58*peak+late*.40)*(1.-finale),0.);
}
