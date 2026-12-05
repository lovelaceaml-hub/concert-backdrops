"""Song 11 foreground actors. Pose and choreography are sampled on the score clock."""

import math

import numpy as np

import kit


# In bone space +Y runs from a joint to its child, +Z is the front of the form.
UP = np.array([0.0, 1.0, 0.0])
FRONT = np.array([0.0, 0.0, 1.0])
SKIN, SKIN_LIGHT, HAIR, COAT, DRESS, SHIRT, EYE, IRIS = range(18, 26)
(
    TORSO,
    HEAD,
    LEFT_ARM,
    LEFT_FOREARM,
    LEFT_PALM,
    RIGHT_ARM,
    RIGHT_FOREARM,
    RIGHT_PALM,
    LEFT_THIGH,
    LEFT_SHIN,
    LEFT_SHOE,
    RIGHT_THIGH,
    RIGHT_SHIN,
    RIGHT_SHOE,
) = range(14)


VERTEX = """#version 330
in vec3 pos, nrm;
in vec2 st;
in float mat, joint;
uniform mat4 vp, bones[14];
uniform vec3 eye, fw;
uniform float mirror;
out vec3 p,n;
out vec2 uv;
out float depth;
flat out int material;
void main(){
    mat4 transform=bones[int(joint+.5)];
    p=(transform*vec4(pos,1.)).xyz;
    n=mat3(transform)*nrm;
    uv=st;
    material=int(mat+.5);
    vec3 q=p*vec3(1.,mirror,1.);
    gl_Position=vp*vec4(q,1.);
    depth=max(.05,dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw));
}
"""


def ellipse(center, scale, mat, around=32, rings=20):
    a, b = np.meshgrid(
        np.linspace(0.002, np.pi - 0.002, rings),
        np.linspace(0, 2 * np.pi, around + 1),
        indexing="ij",
    )
    dr = np.stack((np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)), axis=-1)
    p = dr * np.array(scale) + np.array(center)
    v, i = kit.sheet(p, mat)
    normals = dr.reshape(-1, 3) / np.array(scale)
    v[:, 3:6] = normals / np.linalg.norm(normals, axis=1, keepdims=True)
    return v, i


def fabric(profile, depth, material, ripple=0.022):
    theta = np.linspace(0, math.tau, 49)
    r, y, front = np.array(profile).T
    folds = r[:, None] * (
        1
        + ripple
        * (
            np.sin(13 * theta + 4 * y[:, None])
            + 0.45 * np.sin(21 * theta - 7 * y[:, None])
        )
    )
    grid = np.stack(
        np.broadcast_arrays(
            folds * np.cos(theta),
            y[:, None],
            depth * folds * np.sin(theta) + front[:, None],
        ),
        axis=-1,
    )
    vertices, indices = kit.sheet(grid, material)
    out = grid.copy()
    out[:, :, 1] = 0
    out[:, :, 2] -= front[:, None]
    outward = (vertices[:, 3:6] * out.reshape(-1, 3)).sum(axis=1)
    vertices[:, 3:6] *= np.where(outward < 0, -1, 1)[:, None]
    return vertices, indices


def rounded_sleeve(length, mat, upper):
    r0, r1 = (0.095, 0.073) if upper else (0.072, 0.044)
    profile = [
        (
            max(0.022, (1 - q) * r0 + q * r1) * (0.85 + 0.15 * math.sin(math.pi * q)),
            -0.044 + q * (length + 0.070),
            0.0,
        )
        for q in np.linspace(0, 1, 13)
    ]
    pieces = [fabric(profile, 0.89, mat)]
    if not upper:
        pieces.append(
            fabric(
                [
                    (r1 + 0.003, length - 0.036, 0),
                    (r1 + 0.002, length - 0.016, 0),
                    (r1 - 0.004, length + 0.002, 0),
                ],
                0.90,
                SHIRT,
            )
        )
        pieces.append(
            kit.box((0.042, length - 0.037, 0.012), (0.014, 0.012, 0.015), 11)
        )
    return kit.join(pieces)


def face(skin, variant):
    # The facial profile has a chin, cheek planes, nose and brows rather than a sphere.
    profile = [
        (0.004, -0.016, 0.033),
        (0.044, -0.006, 0.042),
        (0.077, 0.025, 0.032),
        (0.091, 0.066, 0.008),
        (0.097, 0.113, 0.003),
        (0.099, 0.155, 0),
        (0.094, 0.193, -0.010),
        (0.079, 0.224, -0.011),
        (0.047, 0.249, -0.009),
        (0.004, 0.257, -0.010),
    ]
    pieces = [
        fabric(profile, 1.04, skin, 0),
        ellipse((0, -0.031, -0.005), (0.049, 0.065, 0.049), skin),
    ]
    hair = ellipse(
        (0, 0.166, -0.028), (0.108 if variant == 1 else 0.104, 0.104, 0.098), HAIR
    )
    hv, ht = hair
    threshold = 0.118 + 0.06 * np.clip(hv[:, 2] / 0.071, 0, 1)
    hv[:, 1] = np.maximum(hv[:, 1], threshold - 0.012 * np.sin(hv[:, 0] * 38))
    pieces.append((hv, ht))
    if variant == 1:
        pieces.append(
            ellipse((0.017, 0.118, -0.108), (0.070, 0.061, 0.063), HAIR, 24, 16)
        )
    for side in (-1, 1):
        pieces.extend(
            [
                ellipse(
                    (side * 0.094, 0.076, -0.006), (0.016, 0.033, 0.019), skin, 18, 14
                ),
                ellipse(
                    (side * 0.038, 0.111, 0.091), (0.022, 0.0065, 0.010), EYE, 20, 12
                ),
                ellipse(
                    (side * 0.036, 0.111, 0.101), (0.010, 0.010, 0.006), IRIS, 18, 12
                ),
                kit.tube(
                    [
                        (side * 0.062, 0.133, 0.088),
                        (side * 0.044, 0.140, 0.100),
                        (side * 0.021, 0.137, 0.105),
                    ],
                    0.0035,
                    8,
                    HAIR,
                ),
                kit.tube(
                    [
                        (side * 0.062, 0.115, 0.093),
                        (side * 0.039, 0.122, 0.103),
                        (side * 0.018, 0.115, 0.102),
                    ],
                    0.0028,
                    7,
                    skin,
                ),
            ]
        )
    pieces.append(ellipse((0, 0.093, 0.110), (0.019, 0.030, 0.023), skin, 22, 16))
    pieces.append(
        kit.tube(
            [(-0.025, 0.054, 0.103), (0, 0.049, 0.118), (0.025, 0.056, 0.103)],
            0.0028,
            8,
            26,
        )
    )
    return kit.join(pieces)


def hand(side, skin, baton=False):
    pieces = [ellipse((0, 0.041, 0), (0.044, 0.054, 0.024), skin, 22, 16)]
    for x, length in ((-0.029, 0.056), (-0.009, 0.075), (0.011, 0.079), (0.029, 0.065)):
        pieces.append(
            kit.tube(
                [
                    (x, 0.064, 0),
                    (x * 1.10, 0.090, -0.002),
                    (x * 1.18, 0.064 + length, 0.015 if baton else 0.005),
                ],
                [0.012, 0.010, 0.007],
                10,
                skin,
            )
        )
    thumb = np.array([-side * 0.035, 0.033, 0.004])
    pieces.append(
        kit.tube(
            [
                thumb,
                thumb + [-side * 0.021, 0.030, 0.014],
                thumb + [-side * 0.014, 0.053, 0.025],
            ],
            [0.017, 0.013, 0.009],
            11,
            skin,
        )
    )
    if baton:
        pieces.append(
            kit.tube(
                [(-0.035, 0.055, 0.023), (0.014, 0.079, 0.029), (0.25, 0.292, 0.047)],
                [0.010, 0.005, 0.0015],
                11,
                9,
            )
        )
    return kit.join(pieces)


def mesh_for(kind):
    variant = {"host": 0, "guest": 1, "conductor": 2}[kind]
    full_dress = kind == "guest"
    cloth = DRESS if full_dress else COAT
    skin = SKIN_LIGHT if full_dress else SKIN
    torso = fabric(
        [
            (0.004, -0.287, 0),
            (0.214, -0.276, 0),
            (0.230, -0.216, 0),
            (0.219, -0.10, 0),
            (0.180, 0.02, -0.005),
            (0.171, 0.133, -0.005),
            (0.190, 0.254, 0),
            (0.214, 0.358, 0),
            (0.230, 0.426, 0),
            (0.185, 0.475, 0),
            (0.115, 0.517, 0),
            (0.067, 0.524, 0),
            (0.002, 0.526, 0),
        ],
        0.73,
        cloth,
    )
    details = [torso]
    for side in (-1, 1):
        offset = side * (0.017 if full_dress else 0.025)
        points = [
            (offset, 0.30, 0.146),
            (offset + side * 0.087, 0.477, 0.116),
            (offset + side * 0.048, 0.506, 0.084),
            (offset + side * 0.018, 0.448, 0.116),
        ]
        details.append(kit.quad(*points, SHIRT, facing=(0, 0.45, 1)))
        if kind == "conductor":
            details.append(kit.tube(points[:2], 0.006, 8, 11))
    for y in (0.025, 0.143, 0.259):
        details.append(ellipse((0.015, y, 0.135), (0.011, 0.011, 0.006), 11, 14, 10))
    if full_dress:
        details.append(
            fabric(
                [
                    (0.010, -0.616, 0),
                    (0.248, -0.61, 0),
                    (0.222, -0.52, 0),
                    (0.198, -0.37, 0),
                    (0.192, -0.21, 0),
                    (0.185, -0.05, 0),
                    (0.178, 0.023, 0),
                ],
                0.78,
                DRESS,
                0.057,
            )
        )
    bones = {TORSO: kit.join(details), HEAD: face(skin, variant)}
    for side, arm, forearm, palm, thigh, shin, shoe in [
        (-1, LEFT_ARM, LEFT_FOREARM, LEFT_PALM, LEFT_THIGH, LEFT_SHIN, LEFT_SHOE),
        (1, RIGHT_ARM, RIGHT_FOREARM, RIGHT_PALM, RIGHT_THIGH, RIGHT_SHIN, RIGHT_SHOE),
    ]:
        bones[arm] = rounded_sleeve(0.303, cloth, True)
        bones[forearm] = rounded_sleeve(0.270, cloth, False)
        bones[palm] = hand(side, skin, kind == "conductor" and side == 1)
        bones[thigh] = fabric(
            [
                (0.075, -0.058, 0),
                (0.082, 0.04, 0),
                (0.075, 0.18, 0),
                (0.063, 0.355, 0),
                (0.057, 0.443, 0),
            ],
            0.86,
            cloth,
        )
        bones[shin] = fabric(
            [
                (0.057, -0.05, 0),
                (0.057, 0.037, 0),
                (0.051, 0.173, 0),
                (0.040, 0.331, 0),
                (0.039, 0.400, 0),
            ],
            0.91,
            cloth,
        )
        bones[shoe] = ellipse((0, -0.037, 0.069), (0.057, 0.047, 0.126), HAIR, 25, 14)
    return kit.join(
        [
            (np.column_stack((mesh, np.full(len(mesh), joint))), ids)
            for joint, (mesh, ids) in bones.items()
        ]
    )


def unit(v):
    return v / max(1e-7, np.linalg.norm(v))


def orientation(y, reference):
    y = unit(y)
    x = np.cross(y, reference)
    if np.linalg.norm(x) < 0.003:
        x = np.cross(y, UP)
    x = unit(x)
    return np.column_stack((x, y, np.cross(x, y)))


def turn(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def matrix(origin, axes):
    m = np.eye(4)
    m[:3, :3] = axes
    m[:3, 3] = origin
    return m


def hinge(a, end, l1, l2, pole):
    d = end - a
    forward = unit(d)
    distance = np.clip(np.linalg.norm(d), abs(l1 - l2) + 0.012, l1 + l2 - 0.006)
    alongside = (l1 * l1 - l2 * l2 + distance * distance) / (2 * distance)
    sideways = math.sqrt(max(0.0, l1 * l1 - alongside * alongside))
    return a + forward * alongside + unit(
        pole - forward * (pole @ forward)
    ) * sideways, a + forward * distance


def pose(root, yaw, height, gaze, wrists, boots, bow, palms, stance=0.0):
    axes = turn(yaw)
    pelvis = np.array(root) + UP * (0.944 + stance) * height
    body = axes @ np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, math.cos(bow), -math.sin(bow)],
            [0.0, math.sin(bow), math.cos(bow)],
        ]
    )
    result = np.empty((14, 4, 4))
    result[TORSO] = matrix(pelvis, body * height)
    neck = pelvis + body @ np.array([0, 0.520, 0]) * height
    face_dir = unit(np.array(gaze) - neck)
    if face_dir @ axes[:, 2] < 0.36:
        face_dir = unit(face_dir + axes[:, 2] * 0.83)
    right = unit(np.cross(UP, face_dir))
    result[HEAD] = matrix(
        neck, np.column_stack((right, np.cross(face_dir, right), face_dir)) * height
    )
    for index, side in enumerate((-1, 1)):
        shoulder = pelvis + body @ np.array([side * 0.192, 0.392, 0.006]) * height
        wrist = np.array(root) + axes @ np.asarray(wrists[index]) * height
        elbow, wrist = hinge(
            shoulder,
            wrist,
            0.303 * height,
            0.270 * height,
            body @ np.array([side * 0.9, -0.68, 0.22]),
        )
        for joint, start, end in (
            (LEFT_ARM + index * 3, shoulder, elbow),
            (LEFT_FOREARM + index * 3, elbow, wrist),
        ):
            result[joint] = matrix(start, orientation(end - start, axes[:, 2]) * height)
        fingers = (
            unit(wrist - elbow)
            if palms[index] is None
            else unit(axes @ np.asarray(palms[index]))
        )
        result[LEFT_PALM + index * 3] = matrix(
            wrist, orientation(fingers, axes[:, 2]) * height
        )
        hip = pelvis + body @ np.array([side * 0.093, -0.034, 0]) * height
        foot = np.array(root) + axes @ np.asarray(boots[index]) * height
        knee, ankle = hinge(hip, foot, 0.443 * height, 0.400 * height, axes[:, 2])
        for joint, start, end in (
            (LEFT_THIGH + index * 3, hip, knee),
            (LEFT_SHIN + index * 3, knee, ankle),
        ):
            result[joint] = matrix(start, orientation(end - start, axes[:, 2]) * height)
        result[LEFT_SHOE + index * 3] = matrix(ankle, axes * height)
    return result.astype("f4").transpose(0, 2, 1).tobytes()


def blend(a, b, t):
    return np.array(a) * (1 - t) + np.array(b) * t


def window(t, begin, settle, end, gone):
    return kit.smooth(begin, settle, t) * (1 - kit.smooth(end, gone, t))


def meeting(t, plan, host):
    root = np.array(plan["host" if host else "guest"])
    other = np.array(plan["guest" if host else "host"])
    start = plan["at"]
    dt = t - start
    toward = math.atan2(other[0] - root[0], other[2] - root[2])
    side = 1 if host else -1
    yaw = toward - 0.31 * side
    hello = window(dt, 0.25, 1.32, 2.85, 4.12)
    reply = window(dt, 1.45, 2.62, 3.42, 4.62)
    leave = kit.smooth(3.55, 5.74, dt)
    if plan.get("lead"):
        yaw = (1 - leave) * yaw + leave * (2.95 if host else -3.07)
        root[2] -= (1.33 if host else 0.72) * leave
        if host:
            root[1] += 0.225 * kit.smooth(0.72, 0.98, leave)
    breath = math.sin(t * 2.08 + side) * 0.007
    bow = (0.13 * reply if not host else 0.055 * reply) + breath
    greet = [0.310, 1.235, 0.412] if not plan.get("lead") else [0.42, 1.30, 0.340]
    action = hello if host else reply
    left = blend(
        [-0.22, 0.80, 0.075],
        [-0.064, 1.292, 0.133],
        reply if not host else 0.13 * hello,
    )
    right = blend(
        [0.215, 0.80, 0.092], greet if host else [0.091, 1.263, 0.190], action
    )
    walk = (
        0.15 * math.sin((dt - 3.65) * 7.7) * window(dt, 3.63, 4.22, 5.40, 5.78)
        if plan.get("lead")
        else 0.0
    )
    feet = [
        [-0.110, 0.085 + max(0.0, walk * 0.44), 0.017 + walk],
        [0.110, 0.085 + max(0.0, -walk * 0.44), 0.073 - walk],
    ]
    head_target = blend(
        other + [0, 1.50, 0],
        root + [0.05, 1.61, -2.1],
        leave if plan.get("lead") else 0.0,
    )
    head_target[1] -= 0.29 * reply if not host else 0.09 * reply
    return pose(
        root,
        yaw,
        1.055 if host else 1.0,
        head_target,
        [left, right],
        feet,
        bow,
        (
            [0.24, 0.72, 0.35] if not host and reply > 0.05 else None,
            [0.35, 0.71, 0.76] if host else [0, 0.88, 0.28],
        ),
        stance=0.015 * reply + breath,
    )


def conducting(t, root, pulse):
    prep = sum(
        window(t, x - 0.87, x - 0.22, x + 0.16, x + 1.02)
        for x in (21.60, 82.18, 162.96, 201.83, 249.27)
    )
    phrase = 0.5 + 0.5 * math.sin(t * 2.26)
    impulse = math.sin(t * 5.49 + 0.24)
    raise_hand = 0.14 + 0.32 * prep + 0.074 * impulse * (0.35 + pulse)
    support = 0.20 + 0.19 * phrase + 0.12 * prep
    return pose(
        root,
        math.pi,
        1.06,
        np.asarray(root) + [0.06, 1.61, -4.7],
        [
            [-0.31 - support * 0.26, 1.12 + support, 0.353 + support * 0.05],
            [
                0.328 + 0.11 * math.cos(t * 1.93),
                1.11 + raise_hand,
                0.366 + 0.065 * math.sin(t * 2.26),
            ],
        ],
        [[-0.135, 0.085, 0.032], [0.132, 0.085, -0.035]],
        0.038 + prep * 0.048,
        ([-0.40, 0.57, 0.68], [0.47, 0.62 + 0.38 * prep, 0.47]),
        stance=0.014 * phrase,
    )


class Ensemble:
    def __init__(self, stage, fragment, cues, root):
        self.program = stage.ctx.program(vertex_shader=VERTEX, fragment_shader=fragment)
        self.depth_program = stage.ctx.program(
            vertex_shader=VERTEX, fragment_shader="#version 330\nvoid main(){}"
        )
        self.cues = cues
        self.root = root
        self.actors = {}
        self.depth_actors = {}
        for kind in ("host", "guest", "conductor"):
            points, ids = mesh_for(kind)
            mesh = [
                (
                    stage.ctx.buffer(points.astype("f4").tobytes()),
                    "3f 3f 2f 1f 1f",
                    "pos",
                    "nrm",
                    "st",
                    "mat",
                    "joint",
                )
            ]
            indices = stage.ctx.buffer(ids.astype("i4").tobytes())
            self.actors[kind] = stage.ctx.vertex_array(
                self.program, mesh, index_buffer=indices, skip_errors=True
            )
            self.depth_actors[kind] = stage.ctx.vertex_array(
                self.depth_program, mesh, index_buffer=indices, skip_errors=True
            )

    def draw(self, values, view, choir, depth=False):
        t = values["t"]
        active = []
        if choir and view in ("performance", "zion", "path", "welcome"):
            active.append(("conductor", conducting(t, self.root, values["pulse"])))
        if self.cues and view in ("path", "welcome"):
            cue = self.cues[int(t >= 125.92)]
            active.extend(
                (kind, meeting(t, cue, kind == "host")) for kind in ("host", "guest")
            )
        if active:
            program = self.depth_program if depth else self.program
            meshes = self.depth_actors if depth else self.actors
            kit.put(program, **values)
            for name, matrices in active:
                program["bones"].write(matrices)
                meshes[name].render()
