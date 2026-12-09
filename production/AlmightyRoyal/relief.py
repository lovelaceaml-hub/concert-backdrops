"""Quiet satin, enamel and pearl beneath the same star particles as the kings."""

import moderngl as gl
from geometry import buffer, setu

VERTEX = """#version 330
uniform mat4 vp;uniform float travel,phase;in vec3 p,normal,hue;in vec2 attributes;in vec4 inst;out vec3 rgb;
void main(){
 vec3 q=p,N=normal;int k=int(attributes.x+.1);
 if(k==1||k==2){float t=travel/.95;mat2 spin=mat2(cos(t),-sin(t),sin(t),cos(t));q.yz=spin*(q.yz-vec2(.98,.68))+vec2(.98,.68);N.yz=spin*N.yz;}
 if(k==3||k==4){float a=(phase+inst.w)*6.283+(k==4?3.14:0.);float w=clamp((1.48-q.y)/1.35,0.,1.);q.z+=.34*w*sin(a);q.y+=.14*w*max(0.,cos(a));}
 float lit=.15+.65*max(0.,dot(normalize(N),normalize(vec3(-.52,.81,-.26))));float rim=pow(1.-abs(dot(normalize(N),normalize(vec3(.52,.17,-.8)))),3.);
 rgb=hue*lit*.50+(.09+.22*rim)*hue;
 gl_Position=vp*vec4(q+inst.xyz+vec3(0.,0.,travel),1.);
}"""
FRAG = """#version 330
uniform float matte;in vec3 rgb;out vec4 col;void main(){col=vec4(mix(rgb,vec3(1),matte),1.);}"""


class Surface:
    def __init__(self, c, m, instances):
        self.c = c
        self.p = c.program(vertex_shader=VERTEX, fragment_shader=FRAG)
        self.va = c.vertex_array(
            self.p,
            [
                (buffer(c, m.v), "3f 3f 3f 2f", "p", "normal", "hue", "attributes"),
                (buffer(c, instances), "4f /i", "inst"),
            ],
        )
        self.count = len(instances)

    def draw(self, vp, travel, phase, matte=0.0):
        setu(self.p, vp=vp, travel=travel, phase=phase, matte=matte)
        self.c.disable(gl.BLEND)
        self.va.render(instances=self.count)
