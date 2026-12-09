"""Shared camera-space geometry and the production frame writer."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "AlmightyProcession"))
from scene import buffer as buffer, setu as setu, vec as vec
from art import work as work

cast = Path("/private/tmp/almighty-procession")
CASTVS = """#version 330
uniform mat4 vp;uniform sampler2D stride;uniform float phase,travel,height,mirror;uniform int frames;
in float pointId;in vec4 base;in vec3 dye;out vec3 tint;out float sparkle;out vec3 wpos;out float y0;
void main(){int id=int(pointId);float q=fract(phase+base.w)*frames;int j=int(q);
vec3 p=mix(texelFetch(stride,ivec2(id,j),0).xyz,texelFetch(stride,ivec2(id,(j+1)%frames),0).xyz,fract(q));
p.xz=-p.xz;y0=p.y;wpos=base.xyz+p+vec3(0,0,travel); wpos.y*=mirror;vec4 v=vp*vec4(wpos,1);gl_Position=v;
float k=fract(id*.618034);tint=mix(dye,vec3(1.02,.73,.49),smoothstep(1.39,1.50,p.y)*.60)*(.24+.41*k);
tint*=mirror<0.?.10:1.;sparkle=step(.982,k)*.40;gl_PointSize=clamp(height*(.026+.011*k)/max(.25,v.w),1.,19.);if(v.w<.25)gl_Position=vec4(4); }"""

FLAG = """#version 330
in vec2 uv;in vec4 at;uniform mat4 vp;uniform float t,phase,travel,mirror;out vec2 st;flat out float layer;out float lit;
void main(){float u=uv.x,v=uv.y;float a=u*6.-t*2.9+at.w*1.45;float bob=.036*sin(phase*6.283+at.w);
vec3 p=at.xyz+vec3(.26+2.14*u,3.88-1.605*v-.14*u*u+.11*u*sin(a+.75*v)+bob,.13+travel+u*(.36*sin(a+.5*v)+.24));
p.y*=mirror;gl_Position=vp*vec4(p,1);st=uv;layer=at.w;lit=(.71+.21*cos(a+.45*v)+.075*u)*mix(1.,.68,smoothstep(25.,120.,gl_Position.w))*(mirror<0.?.095:1.);}"""


def writer():
    lib = native_library()

    return lib
