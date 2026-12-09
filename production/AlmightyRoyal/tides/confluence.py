"""Separate incoming parties gather along curved routes. Light travels on the moving bodies."""

from pathlib import Path
import sys
import moderngl as gl
import numpy as np
import waves
from geometry import cast, vec, setu

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_tools import tides_release

# By path: stride/release.py has the same module name.
release = tides_release()

work = Path("/private/tmp/s11-rivers")
edition = "Rivers of Starlight"


def companies():
    rng = np.random.default_rng(3741)
    groups = []
    # Each party has its own leading edge, trailing families and gaps. The
    # paths share a destination on the hill, but arrive at different bearings.
    for side, centres in [(-1, [12, 32, 59, 101, 160, 227]), (1, [10, 37, 76, 107, 148, 211, 253])]:
        for j, c in enumerate(centres):
            phi, psi = rng.uniform(0, 6.28, 2)
            z0 = -243.0 + rng.uniform(-14, 15)
            while z0 < 255:
                length = rng.uniform(13, 49)
                width = rng.uniform(3.2, 8.7) + j * 0.9
                count = int(length * width * rng.uniform(0.95, 1.5))
                along = rng.uniform(-1, 1, count)
                across = rng.uniform(-1, 1, count)
                keep = along**2 + abs(across) ** 2.7 < 1
                along, across = along[keep], across[keep]
                z = z0 + length * (0.5 + 0.5 * along) + across * 6.7
                fan = 0.27 + 0.89 / (1 + np.exp(-(z + 75) / 42))
                bend = (5 + j * 1.45) * np.sin(z * 0.031 + phi) + 2.3 * np.sin(z * 0.072 + psi)
                lateral = rng.uniform(-0.44, 0.44) * width
                x = side * (6 + fan * (c + 0.90 * width * across) + bend + lateral)
                slope = side * (
                    (c + 0.90 * width * across) * 0.89 / (42 * (2 + 2 * np.cosh((z + 75) / 42)))
                    + (5 + j * 1.45) * 0.031 * np.cos(z * 0.031 + phi)
                    + 0.1656 * np.cos(z * 0.072 + psi)
                )
                # Keep the royal route open; turn a tributary parallel when it joins.
                edge = np.abs(x) < 5
                x[edge] = side * (4.5 + 0.4 * across[edge])
                slope[edge] = 0
                groupcolor = waves.palette[rng.integers(len(waves.palette))]
                color = np.broadcast_to(
                    0.47 * groupcolor + 0.53 * np.array([0.93, 0.96, 1.0]), (len(x), 3)
                ) * rng.uniform(0.74, 1.09, (len(x), 1))
                groups.append(
                    np.c_[
                        x,
                        z,
                        slope,
                        rng.uniform(0, 1, len(x)),
                        rng.uniform(0.98, 1.27, len(x)),
                        color,
                        rng.random(len(x)),
                    ]
                )
                z0 += length * rng.uniform(0.82, 1.12) + rng.uniform(0.5, 4)
    # Smaller gatherings occupy the space between the principal streams. Their
    # local density and direction vary with the place where they join the march.
    for side in (-1, 1):
        for _ in range(410):
            zc = rng.uniform(-236, 239)
            outward = rng.uniform(11, 205) * (0.55 + 0.47 / (1 + np.exp(-(zc + 80) / 42)))
            bearing = side * (0.05 + outward / 250 + rng.uniform(-0.28, 0.45))
            length = rng.uniform(5, 19)
            width = rng.uniform(1.8, 6.3)
            n = int(length * width * rng.uniform(1.35, 2.4))
            radius = np.sqrt(rng.uniform(0, 1, n))
            theta = rng.uniform(0, 2 * np.pi, n)
            dz = radius * np.cos(theta) * length
            dx = radius * np.sin(theta) * width
            x = side * outward + dx + bearing * dz
            z = zc + dz
            slope = bearing + 0.12 * dz / length
            keep = (side * x > 8) & (side * (x - 32 * slope) > 6)
            x, z, slope = x[keep], z[keep], slope[keep]
            tint = (
                rng.uniform(0.43, 0.80)
                * np.array([0.78, 0.87, 1.0])
                * waves.palette[rng.integers(6)]
            )
            colors = tint * rng.uniform(0.77, 1.20, (len(x), 1))
            groups.append(
                np.c_[
                    x,
                    z,
                    slope,
                    rng.uniform(0, 1, len(x)),
                    rng.uniform(0.94, 1.20, len(x)),
                    colors,
                    rng.random(len(x)),
                ]
            )
    # Two inner files of crowned kings follow the central approach in short escorts.
    kings = []
    for side in (-1, 1):
        z = -208.0
        while z < 164:
            outer = rng.uniform(1.3, 1.85)
            for row in range(rng.integers(4, 11)):
                for rank in range(1 + int(row % 4 != 2)):
                    kings.append(
                        [
                            side * (2.0 + outer * rank + 0.42 * np.sin(z * 0.071)),
                            z + rank * 0.53,
                            0.026 * side * np.cos(z * 0.071),
                            rng.random(),
                            rng.uniform(1.17, 1.31),
                            1.16,
                            0.96,
                            0.77,
                            rng.random(),
                        ]
                    )
                z += rng.uniform(1.8, 2.65)
            z += rng.uniform(2.3, 5.8)
    return vec(np.vstack(groups)), vec(kings)


STAR_VS = """#version 330
uniform mat4 vp;uniform sampler2D poses;uniform vec3 eye;uniform float phase,travel,time,royal,lowCourt,arrival,swell;
in vec4 path;in float scale;in vec3 color;in float cohort;
out vec3 tint;out float ray;out float invDepth;
void main(){
 int k=gl_VertexID,variant=int(cohort*7.99);
 int column=k+32*variant;
 float f=fract(phase+path.w)*17.;
 vec3 v=mix(texelFetch(poses,ivec2(column,int(f)),0).xyz,texelFetch(poses,ivec2(column,(int(f)+1)%17),0).xyz,fract(f));
 float yaw=atan(path.z);v.xz=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw))*v.xz;
 vec3 root=vec3(path.x+path.z*travel,0,path.y+travel),p=root+scale*v;
 gl_Position=vp*vec4(p,1);
 float d=distance(eye,p),depth=gl_Position.w;
 invDepth=1./(1.+max(depth,0.)*.025);
 float seed=fract(cohort*17.256+float(k)*.61803+path.w*2.331);
 float count=mix(32.,5.,smoothstep(13.,88.,d));
 count=mix(count,1.2,smoothstep(90.,235.,d));
 float energy=pow(.5+.5*sin(time*(2.5+seed*2.4)+6.283*(seed+cohort)),5.);
 float wave=pow(.5+.5*cos(phase*4.2+root.z*.045+cohort*.5),3.);
 float nearMask=smoothstep(mix(6.,18.,lowCourt),mix(10.,24.,lowCourt),d);
 if(arrival>.5)nearMask*=smoothstep(13.,22.,d)*(1.-smoothstep(47.,74.,d));
 if(lowCourt>.5)nearMask*=mix(smoothstep(9.,20.,abs(root.x)),smoothstep(32.,42.,d),royal);
 float strength=nearMask*(.16+1.08*energy+.16*wave*swell)*mix(1.,.30,smoothstep(46.,200.,d));
 vec3 pearl=mix(vec3(.75,.86,1.),vec3(1.,.91,.77),seed);
 tint=mix(pearl,vec3(1.,.78,.43),royal*.85)*color*strength;
 ray=smoothstep(.64,1.,energy)*(.45+.55*swell);
 gl_PointSize=clamp(1.9+30./max(3.,depth)+2.3*energy+.65*swell*wave,2.,9.);
 if(float(k)>=count||depth<2.||nearMask<.005)gl_Position=vec4(4,4,4,1);
}"""
STAR_FS = """#version 330
uniform sampler2D cover;in vec3 tint;in float ray;in float invDepth;out vec4 pixel;
void main(){vec2 p=gl_PointCoord*2.-1.;float q=dot(p,p);if(q>1.)discard;
 float core=exp(-q*8.);float crossLight=exp(-min(abs(p.x),abs(p.y))*13.)*exp(-q*3.);
 vec4 mask=texelFetch(cover,ivec2(gl_FragCoord.xy),0);
 float blocked=smoothstep(.012,.065,mask.r/max(.004,mask.a)-invDepth)*smoothstep(.12,.70,mask.a);
 pixel=vec4(tint*(1.-blocked)*(core+ray*.52*crossLight),0.);
}"""


class BodyStars:
    def __init__(self, c, passes):
        self.c = c
        self.shader = c.program(vertex_shader=STAR_VS, fragment_shader=STAR_FS)
        self.actors = []
        for i, (_, _, buf, _) in enumerate(passes):
            raw = np.load(cast / (("king" if i else "pilgrim") + ".npz"))
            xyz = raw["xyz"].copy()
            xyz[:, :, [0, 2]] *= -1
            rng = np.random.default_rng(173 + i)
            y = xyz[0, :, 1]
            batches = []
            for variant in range(8):
                # Keep selected vertices through every gait pose. The first four
                # bright points describe a head, a shoulder and the two robe edges.
                ids = []
                for lo, hi in [(1.53, 1.70), (1.16, 1.43), (0.67, 1.0), (0.21, 0.61)] * 8:
                    ix = np.flatnonzero((y > lo) & (y < hi))
                    ids.append(rng.choice(ix))
                batches.extend(ids)
            pixels = np.ascontiguousarray(xyz[:, batches, :], dtype="f4")
            tex = c.texture((len(batches), len(xyz)), 3, pixels.tobytes(), dtype="f4")
            va = c.vertex_array(
                self.shader, [(buf, "4f 1f 3f 1f /i", "path", "scale", "color", "cohort")]
            )
            self.actors.append((tex, va))

    def draw(self, cam, vp, t, phase, tr, counts, royalshot, arrival):
        c = self.c
        c.enable(gl.PROGRAM_POINT_SIZE)
        c.blend_func = gl.ONE, gl.ONE
        swell = float(
            np.interp(
                t,
                [130, 136, 142, 144.3, 146, 148.45, 151, 155],
                [0.35, 0.65, 0.38, 0.38, 0.70, 1.0, 0.85, 0.70],
            )
        )
        for i, (tex, va) in enumerate(self.actors):
            if counts[i]:
                tex.use(4)
                setu(
                    self.shader,
                    vp=vp,
                    poses=4,
                    cover=5,
                    eye=cam.pos,
                    phase=phase,
                    travel=tr,
                    time=t,
                    royal=float(i),
                    lowCourt=royalshot,
                    arrival=float(arrival),
                    swell=swell,
                )
                va.render(gl.POINTS, vertices=32, instances=counts[i])
        c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA


if __name__ == "__main__":
    work.mkdir(exist_ok=True)
    if "--release" in sys.argv:
        release.work = work
        release.conform(
            "--phone" in sys.argv,
            edition,
            "Song 11 - Rivers of Starlight - Procession Preview.mp4",
            fine_detail=True,
        )
    else:
        waves.work = work
        scene = waves.Waves(companies, BodyStars)
        if "--proof" in sys.argv:
            scene.proof()
        else:
            scene.render()
