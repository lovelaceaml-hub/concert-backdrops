"""Two travellers on the lower terrace: the first turns and waits for the second."""

import math
import numpy as np

import kit

VERTEX = """#version 330
in vec3 pos,nrm;
in float mat;
uniform vec3 anchor, eye, fw;
uniform mat4 vp;
uniform float yaw, glance, stride, offer, lean, stature, mirror;
out vec3 normal, local, world;
out float finish, depth;
vec2 turn(vec2 v, float a) {
    float c=cos(a),s=sin(a);
    return vec2(c*v.x+s*v.y,-s*v.x+c*v.y);
}
void main() {
    vec3 p=pos, n=nrm;
    int part=int(mat+.1)/10;
    finish=mod(mat,10.);
    if(part==1) { p.xz=turn(p.xz,glance); n.xz=turn(n.xz,glance); }
    if(part==2 || part==3) {
        float lift=part==2 ? offer*.81 : .08*stride;
        vec2 shoulder=vec2(1.53,.022);
        p.yz=shoulder+turn(p.yz-shoulder,lift);
        n.yz=turn(n.yz,lift);
    }
    if(part==4 || part==5) {
        float swing=(part==4 ? 1. : -1.)*stride*.27;
        p.yz=vec2(.89,0.)+turn(p.yz-vec2(.89,0.),swing);
        n.yz=turn(n.yz,swing);
    }
    float bow=lean*smoothstep(.85,1.82,p.y);
    p.z+=bow*.145;
    p.y-=bow*.057;
    p.xz=turn(p.xz,yaw);
    n.xz=turn(n.xz,yaw);
    local=pos;
    world=anchor+stature*p;
    normal=n;
    vec3 q=world*vec3(1.,mirror,1.);
    gl_Position=vp*vec4(q,1.);
    depth=max(.05,dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw));
}
"""

FRAGMENT = """#version 330
in vec3 normal, local, world;
in float finish,depth;
uniform vec3 eye, thread, undercoat;
uniform float t,level;
out vec4 pixel;
void main(){
    vec3 n=normal*inversesqrt(max(dot(normal,normal),1.e-8));
    vec3 v=normalize(eye-world);
    float key=.5+.5*dot(n,normalize(vec3(-.46,.76,.48)));
    float rim=pow(1.-abs(dot(n,v)),2.);
    float wave=.5+.5*cos(8.8*local.y+3.*local.x-t*.92);
    vec3 c=undercoat*(.32+.65*key)+thread*rim*.14;
    float weave=.5+.5*cos(local.y*71.+sin(local.x*36.)*.48);
    c*=.92+.11*weave;
    if(finish>.5) c=thread*(.37+.46*key+.28*rim+.12*wave);
    if(finish>1.5) c=mix(thread,vec3(1.3,1.05,.8),.48)*(.85+.42*wave);
    pixel=vec4(clamp(c*(.67+.22*level),0.,24.),depth);
}
"""


def traveller():
    pieces = []

    def shell(profile, depth, part=0, offset=(0, 0, 0)):
        mesh = kit.lathe([profile], around=28, mat=part * 10)
        mesh[0][:, 2] *= depth
        mesh[0][:, 5] /= depth
        pieces.append(kit.move(mesh, offset))

    def seam(points, width, part, highlight=1):
        pieces.append(kit.tube(np.asarray(points), width, 7, part * 10 + highlight))

    def contour(profile, depth, count, part, offset=(0, 0, 0)):
        for j, angle in enumerate(np.linspace(0, 2 * np.pi, count, endpoint=False)):
            path = []
            for radius, height in profile:
                a = angle + 0.13 * math.sin(2.4 * height)
                path.append(
                    np.array(
                        (radius * math.cos(a), height, radius * depth * math.sin(a))
                    )
                    + offset
                )
            seam(path, 0.007 if j % 3 else 0.011, part)
            # A few set beads along helical seams interrupt the continuous strand.
            if j % 2 == 0:
                bead = kit.lathe(
                    [[(0.001, -0.018), (0.017, 0.0), (0.001, 0.019)]],
                    around=6,
                    mat=part * 10 + 2,
                )
                pieces.append(kit.move(bead, path[2 + j % 3]))

    coat = [
        (0.02, 0.92),
        (0.232, 0.94),
        (0.202, 1.10),
        (0.217, 1.29),
        (0.286, 1.48),
        (0.252, 1.54),
        (0.094, 1.61),
    ]
    shell(coat, 0.60)
    contour(coat[1:], 0.60, 16, 0)
    head = [
        (0.072, 1.64),
        (0.114, 1.67),
        (0.149, 1.76),
        (0.151, 1.87),
        (0.123, 1.95),
        (0.070, 1.985),
        (0.015, 1.978),
    ]
    shell(head, 0.87, 1)
    contour(head, 0.87, 7, 1)
    seam(
        [
            (0, 1.90, 0.118),
            (0, 1.83, 0.144),
            (0, 1.789, 0.179),
            (0, 1.775, 0.149),
            (0, 1.729, 0.135),
            (0, 1.685, 0.105),
        ],
        0.014,
        1,
        2,
    )
    for sign in (-1, 1):
        seam(
            [
                (sign * 0.119, 1.82, 0.055),
                (sign * 0.084, 1.861, 0.107),
                (sign * 0.04, 1.866, 0.123),
            ],
            0.009,
            1,
        )
        seam(
            [
                (sign * 0.127, 1.756, 0.041),
                (sign * 0.097, 1.706, 0.073),
                (sign * 0.044, 1.671, 0.090),
            ],
            0.009,
            1,
        )

        # A diagonal breast seam catches light when the guide turns.
        seam(
            [
                (sign * 0.21, 1.52, 0.069),
                (sign * 0.108, 1.415, 0.114),
                (sign * 0.038, 1.32, 0.121),
            ],
            0.014,
            0,
            2,
        )
        part = 2 if sign < 0 else 3
        arm = np.array(
            [
                (sign * 0.239, 1.502, 0.022),
                (sign * 0.326, 1.21, 0.075),
                (sign * 0.32, 1.135, 0.119),
                (sign * 0.289, 1.025, 0.225),
                (sign * 0.268, 0.992, 0.269),
            ]
        )
        seam(arm, 0.06, part, 0)
        for offset in ((0.067, 0.0, 0.011), (-0.046, 0.0, 0.049), (0.0, -0.012, 0.061)):
            seam(arm + offset, 0.011, part)
        seam(arm[-2:] + [0, 0.016, 0.012], 0.025, part, 2)
        palm = arm[-1]
        for f in (-1, 0, 1):
            seam(
                [
                    palm + [f * 0.020, 0, 0],
                    palm + [f * 0.026, -0.045, 0.063],
                    palm + [f * 0.026, -0.045, 0.114],
                ],
                0.011,
                part,
                2,
            )
        part = 4 if sign < 0 else 5
        leg = np.array(
            [
                (sign * 0.119, 0.959, 0.0),
                (sign * 0.133, 0.58, 0.022),
                (sign * 0.14, 0.469, 0.019),
                (sign * 0.158, 0.163, -0.022),
                (sign * 0.158, 0.069, -0.005),
                (sign * 0.16, 0.050, 0.121),
            ]
        )
        seam(leg, 0.084, part, 0)
        for offset in (
            (0.087, 0.0, 0.011),
            (-0.066, 0.003, 0.061),
            (0.018, 0.0, 0.086),
        ):
            seam(leg + offset, 0.011, part)
    return kit.join(pieces)


class Companions:
    def __init__(self, stage):
        self.program = stage.ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.mesh = stage.mesh(self.program, traveller())

    @staticmethod
    def cast(t):
        if not 105.0 < t < 152.0:
            return [], 0.
        move = kit.smooth
        meet = move(116.8, 125.5, t)
        beside = move(126.0, 142.0, t)
        on = move(105.0, 109.0, t) * (1.0 - move(146.0, 152.0, t))
        turn = move(113.4, 116.9, t) * (1.0 - move(125.0, 129.7, t))
        chin = move(112.0, 114.6, t) * (1.0 - move(126.2, 129.5, t))
        reach = move(117.0, 119.5, t) * (1.0 - move(125.4, 128.0, t))
        walk = 1.0 - move(112.3, 115.0, t) + move(126.0, 129.0, t)
        late = 1.0 - move(122.0, 125.6, t) + move(126.0, 129.0, t)
        guide_x = -2.6 + 3.4 * move(107.0, 114.7, t) + 3.9 * beside
        friend_x = -6.1 + 2.6 * move(108.0, 118.0, t) + 3.5 * meet + 4.17 * beside
        z = -12.75 - 5.0 * move(134.0, 148.0, t)
        # Climb the stair together after both have turned toward the sanctuary.
        y = 0.58 + 0.55 * move(134.0, 148.0, t)
        bearing = math.pi * 0.5 + 1.30 * move(132.0, 143.0, t)
        people = [
            (
                (guide_x, y, z),
                bearing - 2.66 * turn,
                -0.65 * (chin - turn),
                walk,
                reach,
                0.0,
                1.16,
                (1.21, 0.49, 0.12),
                (0.115, 0.040, 0.016),
            ),
            (
                (friend_x, y, z + 0.28),
                bearing - 0.10,
                0.22 * turn,
                late,
                0.34 * reach,
                0.91 * (1.0 - meet),
                1.05,
                (0.23, 0.59, 1.13),
                (0.025, 0.068, 0.128),
            ),
        ]
        return people, on

    def draw(self, base, t, people, on):
        for i, (anchor, yaw, glance, step, offer, lean, size, yarn, coat) in enumerate(
            people
        ):
            kit.put(
                self.program,
                **base,
                anchor=anchor,
                yaw=yaw,
                glance=glance,
                stride=math.sin(t * 3.7 + 0.82 * i) * step,
                offer=offer,
                lean=lean,
                stature=size * on,
                thread=yarn,
                undercoat=coat,
            )
            self.mesh.render()
