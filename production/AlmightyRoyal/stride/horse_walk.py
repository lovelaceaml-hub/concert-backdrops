"""Sample the horse's skinned walk in world-distance units for all four traces."""

from pathlib import Path
import numpy as np
from geometry import buffer, vec, setu

assets = Path("/private/tmp/s11-stride")


class Gait:
    def __init__(self):
        self.walk = np.load(assets / "walk.npz")
        self.xyz = xyz = self.walk["xyz"]
        self.length = float(self.walk["stride"])
        self.F = len(xyz)
        self.bit = [
            np.argmin(np.linalg.norm(xyz[0] - [s * 0.09, 1.79, -1.41], axis=1)) for s in (-1, 1)
        ]

    def legs(self, meters, offset):
        return ((meters / self.length + offset) % 1) * self.F

    def pose(self, cycle):
        k = int(cycle)
        return self.xyz[k] * (1 - (cycle - k)) + self.xyz[(k + 1) % self.F] * (cycle - k)


class Team(Gait):
    def __init__(self, c):
        super().__init__()
        o = self.walk
        xyz = self.xyz
        tri = o["tri"]
        F, V, _ = xyz.shape
        normals = []
        for v in xyz:
            a, b, d = v[tri].transpose(1, 0, 2)
            face = np.cross(b - a, d - a)
            n = np.zeros_like(v)
            for k in range(3):
                np.add.at(n, tri[:, k], face)
            n /= np.maximum(1.0e-8, np.linalg.norm(n, axis=1, keepdims=True))
            normals.append(n)
        ns = np.stack(normals)
        # The Blender-to-stage axis swap reverses winding. Orient each smooth normal outward.
        if np.mean(np.sum(ns[0] * (xyz[0] - xyz[0].mean(0)), axis=1)) < 0:
            ns *= -1
        self.coords = c.texture((V, F), 3, xyz.tobytes(), dtype="f4")
        self.norms = c.texture((V, F), 3, vec(ns).tobytes(), dtype="f4")
        pal = {
            "Main": (0.68, 0.67, 0.63),
            "Hair": (0.37, 0.34, 0.33),
            "Muzzle": (0.44, 0.42, 0.43),
            "Hooves": (0.25, 0.25, 0.26),
            "Main_Light": (0.78, 0.76, 0.73),
            "Eye_Black": (0.038, 0.026, 0.028),
            "Eye_White": (0.73, 0.71, 0.66),
        }
        self.p = c.program(vertex_shader=HORSE, fragment_shader=LIT)
        self.va = c.vertex_array(
            self.p,
            [
                (
                    buffer(
                        c,
                        np.c_[
                            tri.ravel(),
                            xyz[0, tri.ravel()],
                            np.repeat([pal[m] for m in o["mat"]], 3, axis=0),
                        ],
                    ),
                    "f 3f 3f",
                    "vi",
                    "bind",
                    "hue",
                )
            ],
        )

    def draw(self, vp, eye, center, yaw, cycle, mirror):
        self.coords.use(0)
        self.norms.use(1)
        setu(
            self.p,
            vp=vp,
            eye=eye,
            center=center,
            yaw=yaw,
            cycle=cycle,
            F=self.F,
            coords=0,
            norms=1,
            mirror=mirror,
        )
        self.va.render()


TRANS = """
uniform mat4 vp;uniform vec3 eye,center;uniform float yaw,mirror;
out vec3 col,N,P,local;out float metallic;
void place(vec3 p,vec3 n){
 mat2 r=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw));p.xz=r*p.xz;n.xz=r*n.xz;
 P=p+center;P.y*=mirror;n.y*=mirror;N=n;gl_Position=vp*vec4(P,1);
}
"""
HORSE = (
    "#version 330\n"
    + TRANS
    + """
uniform sampler2D coords,norms;uniform float cycle;uniform int F;
in float vi;in vec3 bind,hue;
void main(){int i=int(vi),a=int(cycle),b=(a+1)%F;float f=fract(cycle);
 vec3 p=mix(texelFetch(coords,ivec2(i,a),0).rgb,texelFetch(coords,ivec2(i,b),0).rgb,f);
 vec3 n=mix(texelFetch(norms,ivec2(i,a),0).rgb,texelFetch(norms,ivec2(i,b),0).rgb,f);
 local=bind;col=hue;metallic=0.;place(p,n);}
"""
)
LIT = """#version 330
uniform vec3 eye;uniform float mirror;in vec3 col,N,P,local;in float metallic;out vec4 pixel;
float stripe(float d,float w){float f=max(.0025,fwidth(d));return 1.-smoothstep(w-f,w+f,abs(d));}
float noise(vec3 p){return fract(sin(dot(p,vec3(12.57,48.14,71.9)))*43758.54);}
void main(){
 vec3 n=normalize(N),v=normalize(eye-P);if(dot(n,v)<0.)n=-n;
 vec3 l=normalize(vec3(-.42,.80,-.47));float nl=max(dot(n,l),0.),rim=pow(1.-abs(dot(n,v)),2.8);
 vec3 base=col;float metal=metallic;vec3 gold=vec3(.82,.56,.29);
 if(metallic<0.001){
  float cheek=stripe(local.y+1.20*(local.z+1.26)-2.05,.020)*smoothstep(1.7,1.83,local.y)*(1.-smoothstep(-1.10,-.96,local.z));
  float nose=stripe(local.z-.63*(local.y-1.8)+1.37,.024)*smoothstep(1.62,1.75,local.y);
  float collar=stripe(local.z+.27*(local.y-1.05)+.64,.043)*smoothstep(.86,1.12,local.y);
  // Woven saddlecloth bound to the flank follows the shoulders and barrel through the walk.
  float lower=1.07+.11*cos(9.*local.z)+.10*abs(local.z);
  float upper=1.78+.10*cos(2.*local.z);
  float hem=min(min(local.z+.30,.73-local.z),min(local.y-lower,upper-local.y));
  float fabric=smoothstep(-.014,.018,hem)*smoothstep(.11,.20,abs(local.x));
  vec3 silk=mix(vec3(.17,.083,.18),vec3(.33,.14,.19),.5+.5*cos(local.z*13.));
  base=mix(base,mix(silk,gold,1.-smoothstep(.014,.039,hem)),fabric);
  float band=max(cheek,max(nose,collar));base=mix(base,gold,band*.91);metal+=band*.77;
 }
 float spec=pow(max(dot(n,normalize(l+v)),0.),mix(21.,49.,metal))*(.13+.35*metal);
 vec3 rgb=base*(.32+.60*nl)+vec3(.34,.31,.33)*rim+vec3(1.,.88,.68)*spec;
 // Small stars sit in the materials. Their positions stay attached to each moving surface.
 vec3 tile=local*46.;vec3 d=fract(tile)-.5;
 float speck=smoothstep(.25,.04,length(d))*step(.79,noise(floor(tile)));
 vec2 weave=mix(local.zy,local.xy,smoothstep(.40,.69,abs(n.z)))*47.;
 float g=length(fract(weave)-.50),star=(1.-smoothstep(.04,.19,g))*step(.77,noise(vec3(floor(weave),3.)));
 rgb+=vec3(.98,.91,.82)*(speck*.26+star*(.33+.55*rim+.17*metal));
 if(mirror<0.)rgb*=vec3(.43,.39,.50);
 pixel=vec4(rgb,1.);}
""".replace("smoothstep(.25,.04,length(d))", "(1.-smoothstep(.04,.25,length(d)))")
