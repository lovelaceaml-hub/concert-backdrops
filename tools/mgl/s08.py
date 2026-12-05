"""Out of Heaven, Favor From God. A garden fed by a single thread of light."""
import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np

import kit
import lettering

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
from p3d import brand

STONE, GOLD, WATER, SOIL, WALL, LEAF, PETAL, POLLEN, CYPRESS, CHANNEL, LAPIS, LIMESTONE, MOUNTAIN = range(13)
STRIDE = 16

GLASS_COLOURS = ("#FFAF4C", "#304D9B", "#A768FF")
PHRASES = {
    "gratitude": ("Thank you.", "It's all thanks to you.", "You've worked hard."),
    "compliment": ("You’re amazing.", "You’re doing great!"),
    "encouragement": ("I'll pray (or root) for you.", "Everything will go well."),
}
MEANINGS = {
    "gratitude": ("Express gratitude even for small", "efforts and acts of kindness."),
    "compliment": ("Warm compliments bring", "happiness to both sides"),
    "encouragement": ("Offer sincere support", "and encouragement"),
}
EXPLANATIONS = {
    "gratitude": (
        ("Express your gratitude for the hands",
         "that prepared a warm meal for you",
         "and the kindness that drove you",
         "safely to your destination."),
        ("As warm hearts come and go,",
         "happiness blooms in your familiar",
         "daily life."),
    ),
    "compliment": (
        ("Affirm others’ efforts and growth",
         "with heartfelt praise. Sometimes one",
         "kind word is enough to warm",
         "two hearts at once."),
    ),
    "encouragement": (
        ("Knowing that there are people who",
         "support and cheer me on gives me",
         "strength in any situation."),
        ("Please send your heartfelt support",
         "and encouragement to those who",
         "are going through a difficult situation."),
    ),
}
CLOSING_LINE = "Today, achieve peace through the ‘Words of Mother's Love.'"


def linear(hex_colour):
    return tuple((int(hex_colour[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


def tagged(mesh, basin):
    v, triangles = mesh
    v = v.copy()
    v[:, 8] += (basin + 1) * STRIDE
    return v, triangles


def basin_form(around):
    """Hollow fluted stone, two beaten-gold bands and a deep cupped foot."""
    rib = lambda a, y, r: r * (1 + .031 * np.cos(18 * a) * kit.smooth(-.68, -.23, y)
                               * (1 - kit.smooth(-.16, -.065, y)))
    shell = kit.lathe([
        kit.curve([(.34, -.88), (.44, -.85), (.45, -.80), (.33, -.75), (.29, -.65)], 10),
        kit.curve([(.29, -.65), (.37, -.48), (.62, -.42), (.82, -.28), (.99, -.11)], 13),
        kit.curve([(.99, -.11), (1.025, -.083), (1.025, .005), (.995, .054), (.942, .065)], 9),
        kit.curve([(.942, .065), (.890, .032), (.864, -.066), (.78, -.22), (.58, -.365),
                   (.31, -.402), (.002, -.402)], 17),
    ], around=around, mat=STONE, bump=rib)
    gilding = kit.lathe([
        [(1.021, -.084), (1.027, -.070), (1.029, -.052), (1.026, -.043)],
        [(.981, .062), (.966, .070), (.944, .069), (.932, .066)],
        [(.446, -.839), (.452, -.827), (.447, -.815)],
    ], around=around, mat=GOLD)
    disk = kit.lathe([[(.001, 0), (.45, 0), (.891, 0)]], around=around, mat=WATER, outward=False)
    return kit.join([shell, gilding]), disk


def petal_mesh():
    """Two whorls of spoon-shaped petals with ridges, a calyx and a pollen crown."""
    parts = []
    for count, extent, width, lift, offset in ((8, 1, .22, .24, 0), (6, .61, .17, .38, .19)):
        for i in range(count):
            a = i * math.tau / count + offset
            r, x = np.meshgrid(np.linspace(0, 1, 14), np.linspace(-1, 1, 7), indexing="ij")
            spread = width * np.sin(np.pi * r) ** .55 * (1.04 - .23 * r)
            forward = (.055 + r * extent * (.95 + .045 * math.sin(3.6 * i))) * (1 - .23 * x * x)
            sideways = x * spread
            ly = lift * r ** 1.48 + .13 * x * x * np.sin(np.pi * r) - .07 * r + .025 * x * r
            p = np.stack([np.cos(a) * forward - np.sin(a) * sideways, ly,
                          np.sin(a) * forward + np.cos(a) * sideways], axis=-1)
            parts.append(kit.sheet(p, PETAL, uv=np.stack([r, x], axis=-1), facing=(0, 2, 0)))
    parts.append(kit.lathe([kit.curve([(.06, -.035), (.17, .017), (.15, .07), (.001, .107)], 8)],
                           around=16, mat=POLLEN))
    for i in range(12):
        a = i * math.tau / 12
        x, z = .095 * math.cos(a), .095 * math.sin(a)
        parts.append(kit.tube([(x * .6, .035, z * .6), (x, .125, z)], .016, sides=5, mat=POLLEN))
    parts.append(kit.tube([(0, -.42, -.16), (0, -.21, -.09), (0, 0, 0)], .028, sides=6, mat=LEAF))
    return kit.join(parts)


def earth_height(z, tiers, edges):
    return float(np.select([z > edges[0], z > edges[1]], np.asarray(tiers[:2]) - 1.38,
                           default=tiers[2] - 1.28))


def garden_mesh(cfg, rng):
    tiers, edges = cfg["levels"], cfg["boundaries"]
    garden = []
    x = np.linspace(-32, 32, 67)
    bands = [(-56, edges[1] - .03), (edges[1], edges[0] - .03), (edges[0], 25)]
    for j, (lo, hi) in enumerate(bands):
        base = tiers[2 - j] - (1.28 if j == 0 else 1.38)
        zz = np.linspace(lo, hi, max(7, round((hi - lo) * 1.3)))
        px, pz = np.meshgrid(x, zz, indexing="ij")
        edge_curve = .34 * np.cos(px * .28) + .15 * np.sin(px * .7)
        relief = .06 * np.sin(px * 2.6 + pz * .9) * np.cos(pz * 1.5)
        relief += .68 * kit.smooth(8, 18, abs(px)) * (1 + np.cos(px * .65 + pz * .9))
        py = base + relief
        garden.append(kit.sheet(np.stack([px, py, pz + edge_curve], -1), SOIL, facing=(0, 20, 0)))
        if j:
            zz = lo + .34 * np.cos(x * .28) + .15 * np.sin(x * .7)
            low = tiers[3 - j] - 1.45
            p = np.stack([np.stack([x, np.full_like(x, h), zz], -1) for h in (low, base + .06)], axis=1)
            garden.append(kit.sheet(p, WALL, facing=(0, base, -50)))
            for xx, z in zip(x, zz):
                garden.append(kit.box((xx, base + .018, z), (1.0, .18, .37), STONE))
    # Dark orchard silhouettes, with the middle garden kept open for the view from above.
    tree = kit.lathe([kit.curve([(.11, -.1), (.13, .34), (.33, .74), (.59, 1.38),
                               (.48, 2.1), (.37, 2.75), (.18, 3.33), (.015, 4.05)], 21)],
                     around=13, mat=CYPRESS,
                     bump=lambda a, y, r: r * (1 + .17 * np.sin(5 * a + y * 2.7) + .08 * np.sin(9 * a - y)))
    trees = []
    for side in (-1, 1):
        for i in range(43):
            z = rng.uniform(-43, 13)
            xx = side * rng.uniform(8.8, 27)
            sc = rng.uniform(.48, 1.37)
            trees.append(kit.move(tree, (xx, earth_height(z, tiers, edges), z), rng.uniform(0, 360), sc))
    for i in range(180):
        xx, z = rng.uniform(-13.4, 13.4), rng.uniform(-22, 13)
        if abs(xx) < 8 and -19 < z < -9:
            continue
        y = earth_height(z, tiers, edges) + .02
        a = rng.uniform(0, math.tau)
        tip = rng.uniform(.16, .52)
        side = np.array([math.cos(a), 0, math.sin(a)])
        root = np.array([xx, y, z])
        for f in (-1, 0, 1):
            p = [root, root + side * (.051 * f + .032) + [0, tip * .42, 0],
                 root + side * (.16 * f + .07) + [0, tip, 0]]
            garden.append(kit.sheet(np.stack([p, np.asarray(p) + np.outer([.052, .035, .001], side[::-1])], 1),
                                    LEAF, facing=(xx, y + 3, z + 1)))
    # Broken slate, low borders and little rock gardens introduce near-field relief.
    rock = kit.lathe([kit.curve([(.08, 0), (.68, .05), (.92, .31), (.76, .64),
                               (.44, .83), (.12, .93)], 12)], around=9, mat=STONE,
                     bump=lambda a, y, r: r * (1 + .24 * np.sin(a * 3 + y * 5)))
    for i in range(140):
        z = rng.uniform(-31, 17)
        side = 1 if i % 2 else -1
        xx = side * rng.uniform(5.0, 20)
        if -19 < z < -10 and abs(xx) < 9:
            continue
        y = earth_height(z, tiers, edges)
        sc = rng.uniform(.2, .62) * (1.7 if abs(xx) > 10 else 1.0)
        garden.append(kit.move(rock, (xx, y - .06, z), rng.uniform(0, 360), sc))
    # Each path is laid stone by stone, gently curving away from the water.
    for side in (-1, 1):
        for i, z in enumerate(np.linspace(-23, 14, 47)):
            xx = side * (7.3 + .45 * np.cos(z * .25) + .4 * np.sin(z * .48))
            if -19 < z < -10:
                xx += side * 1.4
            y = earth_height(z, tiers, edges) + .047
            for j in range(2):
                slab = kit.box((0, 0, 0), (.56 + rng.uniform(-.10, .13), .11, .68), CHANNEL)
                garden.append(kit.move(slab, (xx + .62 * j, y, z + .19 * j), rng.uniform(-10, 10)))
    return kit.join(garden), kit.join(trees)


def pillar():
    """Fluted lapis shafts with limestone capitals and chased bronze collars."""
    shaft = kit.lathe([
        kit.curve([(.51, 0), (.59, .11), (.57, .22), (.38, .32)], 9),
        kit.curve([(.38, .32), (.34, .58), (.31, 3.15), (.35, 3.56)], 21),
        kit.curve([(.35, 3.56), (.42, 3.65), (.58, 3.76), (.59, 3.91)], 11),
    ], around=62, mat=LAPIS,
        bump=lambda a, y, r: r - .034 * (0.5 + .5 * np.cos(15 * a)) ** 3
        * kit.smooth(.40, .65, y) * (1 - kit.smooth(3.0, 3.5, y)))
    collars = kit.lathe([
        [(.56, .17), (.597, .185), (.60, .22), (.555, .24)],
        [(.34, 3.51), (.381, 3.55), (.381, 3.595), (.37, 3.61)],
        [(.56, 3.79), (.607, 3.82), (.607, 3.86), (.588, 3.88)]
    ], around=48, mat=GOLD)
    return kit.join([shaft, collars,
                     kit.box((0, .06, 0), (1.28, .18, 1.28), LIMESTONE),
                     kit.box((0, 3.91, 0), (1.29, .17, 1.12), LIMESTONE)])


def arcade():
    """Open colonnades. The joints and archivolt have separate profiles and materials."""
    span, spring, ring = 3.46, 3.99, 1.73
    post = pillar()
    parts = [kit.move(post, (s * span * .5, 0, 0)) for s in (-1, 1)]
    angle = np.linspace(0, np.pi, 44)
    rx, ry = np.cos(angle), np.sin(angle)
    path = np.stack([ring * rx, spring + ring * ry, np.zeros_like(rx)], axis=-1)
    normal = np.stack([rx, ry, np.zeros_like(rx)], axis=-1)
    z = np.tile([0., 0., 1.], (len(rx), 1))
    profile = [[(-.16, -.43), (-.23, -.35), (-.23, .34), (-.16, .43)],
               [(-.16, .43), (.18, .43), (.31, .34), (.33, .24)],
               [(.33, .24), (.33, -.24), (.31, -.34), (.18, -.43), (-.16, -.43)]]
    parts.append(kit.sweep(path, normal, z, profile, LIMESTONE))
    for dz in (-.43, .43):
        gold_path = path + normal * .10 + z * dz
        parts.append(kit.tube(gold_path, .028, 7, GOLD))
    for a in np.linspace(.08, math.pi - .08, 16):
        xx, yy = math.cos(a), math.sin(a)
        face = kit.box((0, 0, 0), (.065, .29, .018), GOLD)
        v, tris = face
        v = v.copy()
        rot = np.array([[yy, xx], [-xx, yy]])
        for k in (0, 3):
            v[:, k:k+2] = v[:, k:k+2] @ rot.T
        for side in (-1, 1):
            v1 = v.copy()
            v1[:, :3] += [xx * (ring + .11), spring + yy * (ring + .11), side * .438]
            parts.append((v1, tris))
    return kit.join(parts)


def sanctuary(cfg, rng):
    """Terraces carved into a ravine, with arches, inlaid stairs and layered mountain ridges."""
    parts, arches = [], []
    tiers, edges = cfg["levels"], cfg["boundaries"]
    arch = arcade()
    for side in (-1, 1):
        for z, heft, rot in [(8.8, 1.18, -23), (2.65, .98, -52), (-5.15, .93, -52),
                             (-14.7, 1.30, -60), (-21.8, 1.17, -38)]:
            x = side * (7.9 + .22 * math.sin(z * .29))
            y = earth_height(z, tiers, edges) - .10
            t = kit.move(arch, (x, y, z), side * rot, heft)
            arches.append(t)
            parts.append(kit.box((x, y - .05, z), (3.55, .21, 2.15), LIMESTONE))
    # A distant alabaster pavilion reveals itself between the two banks as the lens rises.
    for x in (-7.0, -3.5, 0.0, 3.5, 7.0):
        z = -24.7 + .042 * x * x
        arches.append(kit.move(arch, (x, -4.18, z), x * 4.5, .84))
    for step in range(5):
        for j in range(-11, 12):
            y = -4.74 + .11 * step
            z = -20.7 - .44 * step + .038 * j * j
            parts.append(kit.box((j * .74, y, z), (.73, .22, .50), LIMESTONE))
    # Shallower pearl inset ledges and upright rough ledgestone set a scale under the pools.
    for xoff, z0, y0, n in [(0, 4.2, -1.35, 30), (0, -1.04, -3.01, 40), (0, -20.85, -4.60, 36)]:
        for k in range(n):
            x = (k - (n - 1) / 2) * .61 + xoff
            z = z0 + .39 * math.cos(x * .5)
            if abs(x) < (1.5 if z0 > 0 else .75):
                continue
            parts.append(kit.box((x, y0 + .06, z), (.59, .14, .35), LIMESTONE))
            parts.append(kit.box((x, y0 + .021, z - .18), (.58, .058, .045), GOLD))
    # Rift walls rise behind the architecture, followed by two distant silhouettes.
    for j, (r, height, base) in enumerate(((49, 10, -13), (78, 17, -15), (129, 25, -23))):
        a = np.linspace(-1.66, 1.66, 106)
        hardness = .44 + .35 * np.sin(a * 6.1 + j) ** 2 + .21 * np.sin(a * 17.4 - j) ** 2
        raw = rng.uniform(.33, 1., len(a) + 10)
        rough = np.convolve(raw, np.hanning(12) / np.hanning(12).sum(), mode="valid")
        rough = np.pad(rough, (0, len(a) - len(rough)), mode="edge")
        ridge = height * (hardness * .81 + rough * .19)
        X = r * np.sin(a)
        Z = -r * np.cos(a) - 15
        rows = []
        for v in np.linspace(0, 1, 12):
            y = base * (1 - v) + ridge * v
            rows.append(np.stack([X * (1.0 - .09 * v), y, Z + 6 * v + .7 * np.sin(a * 51) * v], -1))
        parts.append(kit.sheet(np.asarray(rows), MOUNTAIN, facing=(0, 8, 0)))
    return kit.join(parts), kit.join(arches)


def ornament():
    """Eight-point leaf engraving inset into the exterior belly of each feature basin."""
    out = []
    for i in range(24):
        a = i * math.tau / 24
        v = np.linspace(0, 1, 9)
        r = .60 + .29 * v
        h = -.477 + .322 * v
        for k in (-1, 1):
            d = a + k * .060 * np.sin(np.pi * v)
            out.append(kit.tube(np.stack([r * np.cos(d), h, r * np.sin(d)], -1), .010, 4, GOLD))
    return kit.join(out)


def fern():
    """Pinnate fronds with bent leaflets, pointed tips and an actual raised midrib."""
    parts = []
    for a in np.linspace(0, math.tau, 7, endpoint=False):
        forward = np.array([math.cos(a), 0, math.sin(a)])
        across = np.array([-math.sin(a), 0, math.cos(a)])
        lift = 1.04 + .24 * math.sin(a * 3.0)
        stretch = 1.19 + .23 * math.cos(a * 3.0)

        def mid(v):
            return forward * stretch * v + [0, lift * math.sin(v * 1.74), 0]

        parts.append(kit.tube([mid(v) for v in np.linspace(0, 1, 15)], .016, 5, LIMESTONE))
        for v in np.linspace(.15, .96, 10):
            length = .36 * (math.sin(math.pi * v) ** .88) * (1.2 - .30 * v)
            for side in (-1, 1):
                u, w = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 3), indexing="ij")
                base = mid(v)
                leaf = base + across * (side * length * u[..., None])
                leaf += forward * (length * (.19 * u + .46 * u * u
                                            + w * np.sin(np.pi * u) ** .7 * .25)[..., None])
                leaf[:, :, 1] += .077 * np.sin(np.pi * u) - .13 * u * u - .045 * abs(w) * u
                parts.append(kit.sheet(leaf, LEAF, facing=(base[0], base[1] + 3, base[2])))
    return kit.join(parts)


def botanical_border(cfg, rng):
    # Leave the approach and the diagonal crane path open. Large ferns frame the lens at a few key depths.
    moss = fern()
    meshes = []
    entries = [(-4.7, 8.6, 1.25), (4.85, 7.58, .96), (-5.64, 1.94, .98), (3.4, 3.15, .62),
               (-6.65, -4.55, 1.23), (5.28, -6.94, .67), (7.15, -13.5, 1.09), (-7.31, -12.45, 1.12)]
    for side in (-1, 1):
        for z in np.linspace(-22.4, 12, 27):
            x = side * rng.uniform(7.0, 8.25)
            entries.append((x, float(z + rng.uniform(-.43, .43)), rng.uniform(.28, .62)))
    for x, z, sc in entries:
        y = earth_height(z, cfg["levels"], cfg["boundaries"]) - .03
        meshes.append(kit.move(moss, (x, y, z), rng.uniform(0, 360), sc))
    return kit.join(meshes)


def shadow_view():
    """World-space orthographic projection for the stonework's fixed directional key."""
    direction = kit.unit([-.46, .31, -.83])
    centre = np.array([0., -2.1, -8.])
    eye = centre + 54 * direction
    f = -direction
    r = kit.unit(np.cross(f, [0, 1, 0]))
    u = np.cross(r, f)
    view = np.array([[*r, -r @ eye], [*u, -u @ eye], [*-f, f @ eye], [0, 0, 0, 1]])
    near, far = 10, 110
    project = np.diag([1 / 29, 1 / 22, -2 / (far - near), 1.])
    project[2, 3] = -(far + near) / (far - near)
    return (project @ view).T.astype("f4").tobytes()


SHADOW_VERT = """#version 330
in vec3 pos;
uniform mat4 lightVP;
void main(){gl_Position=lightVP*vec4(pos,1.);}
"""

SHADOW_FRAG = """#version 330
void main(){}
"""


def even_loop(points, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    u = np.linspace(0, d[-1], n, endpoint=False)
    return np.column_stack([np.interp(u, d, col) for col in points.T])


def place_basins(cfg):
    sh = cfg["shapes"]
    p = list(cfg["cascade"])
    heart = brand.heart_shape(220)
    loop = even_loop(heart * sh["heart_scale"], sh["heart_bowls"])
    groups = []
    for j, x in enumerate(sh["heart_centres"]):
        groups.append(list(range(len(p), len(p) + len(loop))))
        for i, (dx, dy) in enumerate(loop):
            p.append([x + dx, sh["centre"][1], sh["centre"][2] - dy, .39 + .06 * (i % 3),
                      sh["heart_at"][j] + (.74 + .12 * j) * i, 2 if j else 0])
    # Feed both outline loops from their uphill ends.
    edges = [(i, i + 1) for i in range(len(cfg["cascade"]) - 1)]
    # Each heart starts at the tip. Its right/left arms approach from separate spillways.
    for group in groups:
        nearest = min(group, key=lambda i: (p[i][0] - p[5][0]) ** 2 + (p[i][2] - p[5][2]) ** 2)
        edges.append((5, nearest))
        edges.extend(zip(group, group[1:] + group[:1]))
    return np.array(p, dtype="f4"), edges


SKY = """
uniform float dawn, level, t;
vec3 sunDir(){return normalize(vec3(-.46,.31,-.83));}
vec3 safeNormal(vec3 v){return v*inversesqrt(max(dot(v,v),1e-10));}
vec3 skyGradient(vec3 r){
    float up=max(r.y,0.0);
    vec3 horizon=mix(vec3(.050,.078,.149),vec3(.82,.47,.50),dawn);
    vec3 zenith=mix(vec3(.004,.012,.041),vec3(.24,.40,.77),dawn);
    vec3 c=mix(horizon,zenith,pow(up,.43));
    float gold=max(dot(r,sunDir()),0.0);
    return c+mix(vec3(.02,.04,.11),vec3(.83,.40,.14),dawn)
             *pow(gold,15.)*(.13+.61*level);
}
"""

SKY_FRAG = "#version 330\n" + SKY + kit.NOISE + """
in vec2 uv; out vec4 o;
uniform vec3 fw,rt,up; uniform float tanfov,aspect,reflection;
void main(){
    vec2 q=uv*2.-1.;
    vec3 ray=normalize(fw+tanfov*(q.x*aspect*rt+q.y*up));
    if(reflection>.5) ray.y=-ray.y;
    vec3 litSky=skyGradient(ray);
    float d=dot(ray,sunDir());
    float h=smoothstep(.9984,.99895,d);
    float halo=pow(max(d,0.),75.);
    float deck=max(.089,ray.y+.12);
    vec2 p=ray.xz/deck;
    float broad=fbm2(p*1.83+vec2(14.7,.007*t));
    float streak=fbm2(p*vec2(7.1,3.8)+vec2(t*.004,7.1));
    float veil=smoothstep(.38,.73,broad*.72+streak*.28)*smoothstep(-.04,.155,ray.y);
    vec3 cloud=mix(vec3(.012,.026,.067),vec3(.84,.51,.54),dawn)
               +(halo*.85+.22*streak)*mix(vec3(.068,.129,.25),vec3(.79,.51,.32),dawn);
    vec3 sky=mix(litSky,cloud,.84*veil);
    sky+=mix(vec3(.29,.48,.87),vec3(1.0,.68,.37),dawn)
         *(h*(.40+2.6*dawn)+halo*(.13+.32*dawn))*(1.-.75*veil);
    vec2 grid=(ray.xy+ray.z*vec2(.813,.717))*500.;
    float star=step(.9986,hash2(floor(grid)))*(1.-smoothstep(.04,.45,length(fract(grid)-.5)));
    sky+=vec3(.22,.42,.85)*star*(1.-dawn)*(1.-veil)*smoothstep(.045,.23,ray.y);
    o=vec4(sky,1e4);
}
"""

AIR_FRAG = "#version 330\n" + SKY + """
in vec2 uv; out vec4 o;
uniform sampler2D scene;
uniform vec3 eye,fw,rt,up,beam;
uniform float tanfov,aspect,thread,descent,opening;
float column(vec3 p, vec3 base, vec3 axis, float lo, float hi, float radius){
    vec3 delta=p-base;
    float along=dot(delta,axis);
    float rim=length(delta-axis*along);
    float r=radius*(.55+max(0.,along)*.075);
    return exp(-1.55*rim*rim/(r*r))*smoothstep(lo,lo+.80,along)*(1.-smoothstep(hi-4.,hi,along));
}
void main(){
    vec2 q=uv*2.-1.;
    vec3 ray=normalize(fw+tanfov*(q.x*aspect*rt+q.y*up));
    float window=min(65.,texture(scene,uv).a/max(.34,dot(ray,fw)));
    vec3 aurora=vec3(0.);
    vec3 sun=sunDir();
    // Eight world-space samples angle with the lens. Surfaces end each ray at their depth.
    for(int i=0;i<8;i++){
        float w=(float(i)+.49)/8.;
        float d=window*w*w;
        vec3 p=eye+d*ray;
        float bend=.78+.22*sin(p.x*.6+p.z*.37-t*.21);
        float fog=exp(-max(0.,p.y+4.)*.32)*exp(-abs(p.z+9.)*.022);
        vec3 colour=mix(vec3(.016,.031,.071),vec3(.129,.100,.116),dawn);
        vec3 warm=vec3(1.,.64,.35);
        float one=column(p,beam,normalize(vec3(-.066,1.,.024)),0.,24.,.84)*thread;
        float veil=0.;
        if(descent>.001){
            veil=column(p,vec3(-4.,-3.45,-14.1),sun,0.,38.,3.2);
            veil+=column(p,vec3(4.,-3.45,-14.3),sun,0.,32.,2.7)*.75;
        }
        float arch=column(p,vec3(-8.8,-3.,-10.9),sun,-.5,28.,1.74)*opening;
        aurora+=(fog*bend*colour*(.014+.007*level)
            +warm*(one*.127+descent*veil*.047+arch*.051)*bend)*window*(2.*w/8.);
    }
    o=vec4(aurora,0.);
}
"""

WORLD_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform vec3 eye;
uniform float reflecting, plane;
out vec3 p,N; out vec2 uv; out float depth;
flat out int material, basin;
void main(){
    int tag=int(mat+.5);
    material=tag%16; basin=tag/16-1;
    p=pos; N=nrm; uv=st;
    vec3 q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
    depth=max(gl_Position.w,0.);
}
"""

FLOWER_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
in vec3 root; in vec4 settings;
uniform mat4 vp;
uniform float t,reflecting,plane,morph;
out vec3 p,N; out vec2 uv; out float depth;
flat out int material, basin;
void main(){
    material=int(mat+.5); basin=int(settings.z+.5); uv=st;
    float u=smoothstep(0.,2.5,t-settings.y)*(1.-.91*morph);
    float a=settings.x+.055*sin(t*1.35+settings.x*7.);
    mat2 turn=mat2(cos(a),sin(a),-sin(a),cos(a));
    vec3 q=pos*settings.w;
    if(material==6){
        q.xz*=mix(.30,1.,u);
        q.y+=.83*(1.-u)*length(pos.xz);
    }
    p=root+q;
    p.y-=.30*(1.-smoothstep(-1.2,.55,t-settings.y))+.32*morph;
    p.xz=root.xz+turn*q.xz;
    N=normalize(vec3((turn*nrm.xz).x,nrm.y,(turn*nrm.xz).y));
    if(material==6) N=normalize(N+vec3(pos.x*(1.-u),0.,pos.z*(1.-u)));
    q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.); depth=max(gl_Position.w,0.);
}
"""

WORLD_FRAG = "#version 330\n" + SKY + kit.NOISE + """
in vec3 p,N; in vec2 uv; in float depth; flat in int material,basin;
out vec4 o;
uniform sampler2D mirrorTop,mirrorMid,mirrorLow;
uniform vec3 eye; uniform vec2 res;
uniform float reflecting,plane,morph;
uniform mat4 lightVP; uniform sampler2D shadow;
uniform vec4 lamps[POOL_COUNT], pools[POOL_COUNT];
uniform vec2 landings[POOL_COUNT];
uniform vec3 flowerColours[3];
uniform vec4 expressionLight, heartLight;
uniform vec3 expressionTint;

vec3 expressionBounce(vec3 normal){
    vec3 glow=vec3(0.);
    if(expressionLight.w>0.){
        vec3 q=expressionLight.xyz-p;
        float relief=max(0.,dot(normal,safeNormal(q)));
        glow=expressionTint*expressionLight.w*(.18+.82*relief)/(1.+.6*dot(q,q));
    }
    if(heartLight.w>0.){
        vec3 q=heartLight.xyz-p;
        float relief=max(0.,dot(normal,safeNormal(q)));
        glow+=vec3(1.,.62,.41)*heartLight.w*(.12+.88*relief)/(1.+2.7*dot(q,q));
    }
    return glow;
}
vec3 distant(vec3 c){
    float f=1.-exp(-depth*(.017+.013*dawn));
    vec3 air=skyGradient(safeNormal(p-eye));
    float groundMist=exp(-max(p.y+4.25,0.)*.75);
    air+=vec3(.16,.17,.28)*level*groundMist*.11;
    return mix(c,air,f*(.84+.12*dawn));
}
vec3 mirrored(int tier,vec2 q,float lod){
    vec3 c=tier==0?textureLod(mirrorTop,q,lod).rgb:(tier==1?textureLod(mirrorMid,q,lod).rgb:textureLod(mirrorLow,q,lod).rgb);
    return (any(isnan(c))||any(isinf(c)))?vec3(-1.):clamp(c,0.,64.);      // a broken texel spreads to a block in the soft levels: leave it out
}
float shadeAt(vec3 q,vec3 normal){
    vec4 pos=lightVP*vec4(q,1.);
    vec3 uvw=pos.xyz*.5+.5;
    if(any(lessThan(uvw,vec3(.001)))||any(greaterThan(uvw,vec3(.999)))) return 1.;
    float bias=.0008+.0015*(1.-max(dot(normal,sunDir()),0.));
    float s=0.;
    for(int j=0;j<2;j++) for(int i=0;i<2;i++){
        vec2 delta=(vec2(i,j)-.5)*.0028;
        s+=step(uvw.z-bias,texture(shadow,uvw.xy+delta).r);
    }
    return s*.25;
}
void main(){
    if(reflecting>.5 && p.y < plane+.019) discard;
    vec3 n=safeNormal(N), view=safeNormal(eye-p);
    if(material==2){
        vec4 vessel=pools[basin];
        vec4 light=lamps[basin];
        vec2 d=(p.xz-vessel.xz)/vessel.w;
        float rr=length(d);
        float a=t-light.w;
        vec2 impact=landings[basin]/vessel.w;
        float c0=length(d-impact), c1=length(d-vec2(-.49,.24));
        float rings=sin(29.*c0-6.1*t)*exp(-.9*c0)+.41*sin(44.*c1-7.8*t)*exp(-1.4*c1);
        float w=.006+ .019*light.r*exp(-.52*c0);
        vec2 rough=w*((d+vec2(.0101,.0097))*inversesqrt(max(dot(d+vec2(.0101,.0097),d+vec2(.0101,.0097)),1e-9))*rings+vec2(sin(p.z*8.+t),sin(p.x*9.-t*1.5))*.38);
        vec3 waterN=normalize(vec3(rough.x,1.,rough.y));
        float fresnel=.13+.86*pow(clamp(1.-dot(waterN,view),0.,1.),4.);
        vec3 ray=reflect(-view,waterN);
        int tier=p.y>-.8?0:(p.y>-2.5?1:2);
        vec2 q=gl_FragCoord.xy/res + rough*.14;
        vec3 reflection=mirrored(tier,clamp(q,.002,.998),.30+1.45*rr);
        vec3 skyRay=skyGradient(ray);
        reflection=mix(reflection.r<0.?skyRay:reflection,skyRay,.27);
        vec3 tint=flowerColours[int(light.g+.5)];
        vec3 body=mix(vec3(.008,.036,.065),vec3(.11,.20,.25),dawn);
        float lattice=noise3(vec3(p.xz*6.,.14*t));
        float caustic=pow(clamp(1.-abs(2.*lattice-1.),0.,1.),10.);
        body+=vec3(.024,.057,.12)*caustic*(.10+.17*light.r);
        float ripple=(.5+.5*rings/1.44)*light.r;
        float edge=smoothstep(.72,.89,rr);
        float ringAt=c0-max(a,0.)*.60, travelAt=d.y-(.83-fract(a*.24)*1.65);      // squared by hand: pow() of a negative number is not defined
        float pulse=exp(-30.*ringAt*ringAt)*(1.-smoothstep(1.5,3.5,a));
        float reflectionTravel=exp(-5.*travelAt*travelAt)*.06;
        float rippleSpark=pow(max(dot(ray,normalize(vec3(-.25,.7,.40))),0.),42.)*(.74+.26*rings);
        float crown=exp(-42.*c0*c0)*light.r*(.68+.32*sin(4.7*t));
        float sheen=pow(max(dot(ray,sunDir()),0.),80.)*(.23+.55*dawn);
        vec3 textLight=expressionBounce(waterN)*(.42+.19*rings);
        vec3 poolLight=distant(body*(1.-.52*fresnel)+reflection*fresnel+textLight+
                        (tint*.67+vec3(.34,.22,.085))*(.034*ripple+.051*edge*light.r+
                        pulse*.29*light.r+reflectionTravel*light.r)+sheen*vec3(1.,.77,.55)
                        +rippleSpark*vec3(.43,.61,.95)*(.11+.48*light.r)+vec3(.40,.56,.73)*crown*.19);
        if(any(isnan(poolLight))||any(isinf(poolLight))) poolLight=distant(skyRay*.25);
        o=vec4(mix(poolLight,vec3(.28,.222,.209),.57*morph),depth);
        return;
    }
    vec3 warm=vec3(1.0,.59,.28);
    vec3 moon=normalize(vec3(-.32,.78,.54));
    vec3 sky=mix(vec3(.125,.218,.457)*(.45+.66*level),vec3(.65,.72,.80),dawn);
    float f=dot(n,moon)*.5+.5;
    float direct=max(dot(n,sunDir()),0.);
    float shadowed=shadeAt(p,n);
    vec3 key=sky*(.10+.59*f)*(.72+.28*shadowed)
             +warm*direct*shadowed*(.07+.62*dawn+.27*level);
    float far_light=exp(-.045*abs(p.x))*exp(-.030*abs(p.z+10.));
    vec3 local=far_light*vec3(.50,.24,.11)*pow(max(level,0.),1.35)*.43+expressionBounce(n);
    if(basin>=0){
        vec3 hit=pools[basin].xyz+vec3(-.10,.26,.25)-p;
        vec3 tint=flowerColours[int(lamps[basin].g+.5)];
        local+=(tint*.76+warm*.54)*lamps[basin].r*(.19+.81*abs(dot(safeNormal(hit),n)))
               /(1.+.8*dot(hit,hit));
    }
    float g=noise3(p*7.), detail=noise3(p*34.);
    vec3 base=vec3(.17,.113,.183);
    float polish=0.;
    if(material==0){
        float veins=smoothstep(.60,.88,noise3(p*vec3(2.4,13.,2.4)+g*.7));
        float chisel=.8+.2*sin(uv.x*113.1+uv.y*11.+3.3*g);
        if(basin>=0) veins*=chisel;
        base=(vec3(.095,.155,.243)*(.60+.56*g)+vec3(.24,.31,.36)*veins*.70)*(.76+detail*.36);
        n=normalize(n+.09*vec3(noise3(p.zxy*18.)-.5,detail-.5,g-.5));
        float moss=smoothstep(.51,.78,noise3(p*5.+17.))*(1.-smoothstep(-.68,-.18,p.y-pools[max(basin,0)].y));
        base=mix(base,vec3(.070,.102,.059),moss*.65);
        polish=.57;
    }else if(material==1){
        float chased=smoothstep(.28,.69,noise3(p*27.)*.62+g*.38);
        base=mix(vec3(.44,.235,.062),vec3(.83,.56,.24),chased);
        float dormant=basin>=6 ? (.18+.82*smoothstep(-.4,1.4,t-lamps[basin].w)) : 1.;
        base*=dormant*(1.-.54*morph);
        polish=.83*dormant;
    }else if(material==3){
        base=mix(vec3(.025,.041,.058),vec3(.050,.104,.077),noise3(p*2.1))*(.68+.53*detail);
        float walk=smoothstep(.48,.58,abs(fract(p.x*.69+g*.075)-.5));
        base*=1.-walk*.21;
        float cobbleLine=abs(fract(p.x*.62+.04*g)-.5)+.35*abs(fract(p.z*.95+.028*g)-.5);
        float gardenPath=1.-smoothstep(7.15,7.9,abs(p.x));
        base*=1.-.10*gardenPath*smoothstep(.39,.63,cobbleLine);
    }else if(material==4){
        vec2 block=vec2(p.x*.85+.5*floor(p.y*3.15),p.y*3.15)+.05*g;
        vec2 seam=abs(fract(block)-.5);
        float grout=smoothstep(.425,.493,max(seam.x,seam.y));
        base=mix(vec3(.14,.107,.16)*(.70+.46*g+.13*detail),vec3(.029,.024,.046),grout);
    }else if(material==5 || material==8){
        base=mix(vec3(.013,.067,.050),vec3(.075,.166,.051),g)*(.63+.46*detail);
        float back=pow(max(0.,dot(-n,sunDir())),2.);
        key+=vec3(.34,.48,.108)*back*shadowed*(.12+.36*level);
        polish=material==5?.39:.14;
    }else if(material==6){
        vec3 tint=flowerColours[int(lamps[basin].g+.5)];
        float rib=exp(-abs(uv.y)*14.)*.25+ .08*cos(uv.y*26.+uv.x*8.);
        float margin=smoothstep(.47,1.,abs(uv.y))*uv.x;
        base=mix(tint*1.35+vec3(.043,.036,.07),vec3(.48,.28,.35)+tint*.32,margin* .65+rib);
        key+=vec3(.42,.32,.52)*pow(max(1.-abs(dot(n,view)),0.),2.)+local*.36;
        polish=.15;
    }else if(material==7){
        base=vec3(.56,.31,.060); polish=.33;
    }else if(material==10 || material==11){
        float veins=smoothstep(.54,.82,noise3(p*vec3(2.1,5.3,2.1)+noise3(p*1.4)*.77));
        float band=.72+.28*noise3(p*4.3+3.);
        base=material==10?vec3(.055,.124,.219)*band:vec3(.29,.28,.22)*band;
        base+=veins*(material==10?vec3(.14,.24,.30):vec3(.23,.24,.21));
        n=normalize(n+.075*vec3(detail-.5,g-.5,noise3(p.yxz*9.)-.5));
        polish=material==10?.71:.43;
    }else if(material==12){
        base=vec3(.029,.047,.070)*(g*.56+.64);
        polish=.02;
    }else{
        base=vec3(.106,.142,.160)*(g*.43+.68);
        polish=.28;
    }
    vec3 halfV=safeNormal(sunDir()+view);
    float shiny=pow(max(dot(n,halfV),0.),mix(18.,70.,polish));
    float carved=pow(max(dot(reflect(-view,n),normalize(vec3(-.32,.56,.72))),0.),31.);
    float reflectedMoon=pow(max(dot(reflect(-view,n),moon),0.),mix(9.,56.,polish));
    float grazing=pow(max(1.-abs(dot(n,view)),0.),3.);
    vec3 col=base*(key+local)+shiny*warm*polish*shadowed*(.16+.66*dawn+.65*level)
             +grazing*polish*(sky*.12+local*.30)
             +sky*reflectedMoon*polish*(.22+.38*level);
    if(material==1) col+=reflectedMoon*vec3(.53,.28,.077)*(.24+.34*level)
                           +carved*vec3(.99,.66,.30)*(.33+.96*level);
    if(basin>=6){
        float unlit=1.-smoothstep(-.4,1.7,t-lamps[basin].w);
        col*=mix(1.,.43,unlit*(1.-dawn));
    }
    col=distant(col);
    if(material==9 || basin>=0){
        float morningFog=morph*(.66+.17*noise3(p*.3));
        col=mix(col,vec3(.27,.211,.196),morningFog);
    }
    if(any(isnan(col))||any(isinf(col))) col=skyGradient(safeNormal(p-eye))*.25;
    o=vec4(clamp(col,0.,24.),depth);
}
"""


def stream_mesh(pools, edges, cfg):
    channels, streams, sprays = [], [], []
    paths = []
    landings = np.zeros((len(pools), 2), dtype="f4")
    landings[0] = [.06, -.09]
    for i, (a, b) in enumerate(edges):
        start, finish = pools[a, :3].astype(float), pools[b, :3].astype(float)
        d = finish - start
        d[1] = 0
        forward = kit.unit(d)
        p0 = start + pools[a, 3] * .92 * forward + [0, .02, 0]
        p3 = finish - pools[b, 3] * .52 * forward - [0, .035, 0]
        landings[b] = (p3 - finish)[[0, 2]]
        step = np.linalg.norm(d)
        angle = math.atan2(forward[2], forward[0])
        if abs(start[1] - finish[1]) < .1:
            # A spill lip feeds a recessed cut in the stone between equal-height basins.
            path = kit.curve([p0, p0 + .13 * d + [0, -.17, 0],
                              p3 - .15 * d + [0, -.19, 0], p3], 17)
            channels.append(kit.tube(path - [0, .07, 0], .113 if a < 6 else .078, 7, CHANNEL))
        else:
            # Between terraces the ribbon leaves a stone spout and falls into the next pool.
            p1 = p0 + d * .15 + [0, .025, 0]
            p2 = p0 + d * .47 + [0, -.30, 0]
            u = np.linspace(0, 1, 25)[:, None]
            path = (1-u)**3*p0 + 3*(1-u)**2*u*p1 + 3*(1-u)*u**2*p2 + u**3*p3
            channels.append(kit.tube([p0 - .10 * forward - [0, .055, 0],
                                      p0 + .10 * forward - [0, .055, 0]], .126, 9, CHANNEL))
        width = .046 if a < 6 else .026
        paths.append((path, max(pools[a, 4], pools[b, 4] - min(1.4, step * .30)),
                      int(pools[b, 5]), width))
        sprays.append((p3 + [0, .065, 0], angle, len(paths) - 1, 92 if a < 6 else 11))
    start = pools[0, :3].astype(float)
    end = start + [.06, -.033, -.09]
    source = end + [-.46, cfg["garden"]["light_height"], .15]
    paths.append((kit.curve([source, source + [.18, -1.6, -.04], end + [.02, .80, 0], end], 25),
                  float(pools[0, 4] - .75), 0, .021))
    sprays.append((end + [0, .056, 0], 0, len(paths) - 1, 142))
    for i, pool in enumerate(pools[6:]):
        end = pool[:3] - [0, .031, 0]
        source = end + [-.40, 6.5 + .17 * (i % 7), .11]
        paths.append((kit.curve([source, source + [.18, -2.4, -.07], end + [.02, 1.2, 0], end], 16),
                      cfg["shapes"]["reveal"] + 12.2 + .12 * (i % 9), int(pool[5]), .017))
        sprays.append((end + [0, .055, 0], i * .87, len(paths) - 1, 11))
    for i, (path, when, colour, width) in enumerate(paths):
        u = np.linspace(0, 1, len(path))
        radii = width * (1 + .25 * np.sin(11.3 * u + .7 * i)) * (1.04 - .28 * u)
        verts, faces = kit.tube(path, radii, 12)
        verts[:, 6] /= len(path) - 1
        verts[:, 8] = i
        streams.append((verts, faces))
    params = np.array([(when, colour, width, 0) for _, when, colour, width in paths], "f4")
    return kit.join(channels), kit.join(streams), params, sprays, landings


STREAM_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp; uniform float plane,reflecting,t;
out vec3 p,N; out vec2 uv; out float depth; flat out int idx;
void main(){
    p=pos; N=nrm; uv=st; idx=int(mat+.5);
    float belly=sin(3.14159*uv.x);
    p.xz+=belly*.019*vec2(sin(6.5*t-25.*uv.x+mat),cos(4.4*t-21.*uv.x+mat));
    vec3 q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
    depth=gl_Position.w;
}
"""

STREAM_FRAG = "#version 330\n" + SKY + """
in vec3 p,N; in vec2 uv; in float depth; flat in int idx;
out vec4 o;
uniform float plane,reflecting,morph;
uniform int sourceIndex;
uniform vec3 eye; uniform vec4 flow[FLOW_COUNT]; uniform vec3 flowerColours[3];
void main(){
    if(reflecting>.5 && p.y<plane+.015) discard;
    vec4 f=flow[idx];
    float age=t-f.x;
    float onset=smoothstep(uv.x-.12,uv.x+.20,age*.67);
    float energy=onset*(1.-morph);
    if(energy<.008) discard;
    vec3 normal=safeNormal(N), view=safeNormal(eye-p);
    float ndot=dot(normal,view);
    if(ndot<-.04) discard;
    float rim=pow(clamp(1.-ndot,0.,1.),2.65);
    float strain=.60+.28*sin(uv.x*63.-t*14.2+uv.y*3.)+.12*sin(uv.x*173.-t*17.8+idx);
    float bead=smoothstep(.66,.92,strain);
    vec3 ray=reflect(-view,normal);
    float glint=pow(max(dot(ray,normalize(vec3(-.39,.48,.78))),0.),54.);
    float source=idx>=sourceIndex?exp(-max(p.y+.35,0.)*.19)*(1.-.52*dawn):1.;
    float join=1.-smoothstep(.94,1.,uv.x);
    float opacity=energy*source*join*(.10+.37*rim+.15*bead);
    vec3 spec=skyGradient(ray)*opacity*1.2
           + mix(vec3(.91,.64,.27),flowerColours[int(f.y+.5)],.35)
             * energy*source*join*(.035+.25*rim+.11*bead+.62*glint)*(.58+.57*min(level,1.9));
    o=vec4(spec,opacity);
}
"""

SPRAY_VERT = """#version 330
in vec3 root; in vec4 data; in vec2 extra;
uniform float t, level, height, morph;
uniform mat4 vp; uniform vec4 flow[FLOW_COUNT];
uniform vec3 flowerColours[3];
out vec3 col; out float opacity, z, vapour;
void main(){
    int idx=int(data.w+.5); vec4 f=flow[idx];
    float u=fract(t*(.52+.30*data.z)+data.x);
    float a=data.y;
    vapour=extra.x;
    float reach=(.20+.42*data.z)*u*(1.+vapour);
    vec3 p=root+vec3(cos(a)*reach,(.58+.59*data.z)*u*(1.-u)+.23*vapour*u,
                     sin(a)*reach*.8);
    gl_Position=vp*vec4(p,1.); z=gl_Position.w;
    float sz=height*(.012+.017*data.z+.20*vapour*u)/max(1.,z);
    gl_PointSize=clamp(sz,1.,22.);
    float arrival=smoothstep(.63,1.95,t-f.x);
    opacity=arrival*sin(3.14159*u)*extra.y*(.12+.45*level)*(1.-.78*morph);
    col=mix(flowerColours[int(f.y+.5)],vec3(.64,.44,.30),.55+.25*vapour);
}
"""

GRAIN_FRAG = """#version 330
in vec3 col; in float opacity,z,vapour; out vec4 o;
void main(){
    vec2 d=gl_PointCoord*2.-1.;
    float r2=dot(d,d);
    float a=exp(-mix(5.7,3.0,vapour)*r2)*(1.-smoothstep(.40,1.,r2))*opacity;
    if(a<.003) discard;
    o=vec4(col*a,a);
}
"""

EMBLEM_VERT = """#version 330
in vec3 root, target, colour;
in vec2 seed;
uniform mat4 vp;
uniform float t, morph, fade, height;
out vec3 col; out float opacity,z,vapour;
void main(){
    float step=smoothstep(seed.x*.24,.71+seed.x*.29,morph);
    vec3 p=mix(root,target,step);
    p.y+=sin(3.14159*step)*(.45+1.5*seed.y);
    p.xz+=sin(3.14159*step)*.15*vec2(sin(seed.x*310.),cos(seed.y*191.));
    gl_Position=vp*vec4(p,1.); z=gl_Position.w;
    gl_PointSize=clamp(height*(.072+.046*seed.y)/max(1.,z),1.30,12.);
    col=mix(vec3(1.2,.65,.29),.22+colour*1.36,step);
    opacity=fade*(.73+.18*cos(t*1.35+seed.x*39.))*smoothstep(0.,.10,morph);
    vapour=0.;
}
"""

GLOBE_VERT = """#version 330
in vec3 pos,nrm;
uniform mat4 vp;
uniform vec3 centre;
out vec3 normal, world;
void main(){
    world=centre+pos;
    normal=normalize(nrm);
    gl_Position=vp*vec4(world,1.);
}
"""

GLOBE_FRAG = "#version 330\n" + SKY + """
in vec3 normal,world; out vec4 o;
uniform vec3 eye;
uniform float amount;
float hairline(float x){
    float arc=abs(fract(x+.5)-.5);
    float aa=max(fwidth(x),.0005);
    return 1.-smoothstep(.013,.025+1.2*aa,arc);
}
void main(){
    vec3 n=normalize(normal), v=normalize(eye-world);
    if(dot(n,v)<0.) discard;
    vec3 pole=normalize(vec3(.22,.49,.84));
    vec3 east=normalize(cross(pole,vec3(0.,1.,0.)));
    vec3 south=cross(east,pole);
    float y=clamp(dot(n,pole),-1.,1.);
    float latitude=asin(y)*2.74;
    float longitude=atan(dot(n,south),dot(n,east))+.26*t;
    float lattice=max(hairline(latitude),hairline(longitude*(12./6.2831853)));
    vec3 ray=reflect(-v,n);
    float fresnel=pow(clamp(1.-dot(n,v),0.,1.),3.);
    float warm=pow(max(dot(ray,normalize(vec3(-.38,.49,.77))),0.),13.);
    float accent=pow(max(dot(ray,sunDir()),0.),70.);
    vec3 glass=mix(vec3(.06,.15,.32),vec3(.22,.13,.16),n.x*.5+.5);
    glass+=skyGradient(ray)*fresnel*1.8
        +vec3(.91,.35,.10)*(warm*.63+accent)
        +vec3(.70,.39,.19)*fresnel;
    float opacity=(.61+.28*fresnel)*amount;
    vec3 wire=mix(vec3(.79,.40,.17),vec3(1.35,.94,.59),.35+.65*max(n.y,0.));
    o=vec4(glass*opacity+wire*lattice*amount*.79,opacity);
}
"""

HEART_VERT = """#version 330
in vec3 pos,nrm;
uniform vec3 centre, across, forward;
uniform mat4 vp;
uniform float size, reflecting, plane;
out vec3 world, normal;
void main(){
    vec3 up=vec3(0.,1.,0.);
    normal=normalize(across*nrm.x+up*nrm.y+forward*nrm.z);
    world=centre+size*(across*pos.x+up*pos.y+forward*pos.z);
    vec3 reflected=world;
    if(reflecting>.5) reflected.y=2.*plane-reflected.y;
    gl_Position=vp*vec4(reflected,1.);
}
"""

HEART_FRAG = """#version 330
in vec3 world, normal;
uniform vec3 eye;
uniform float amount, reflecting, plane;
out vec4 o;
void main(){
    if(reflecting>.5 && world.y<plane+.02) discard;
    vec3 view=normalize(eye-world);
    vec3 n=normalize(normal);
    if(dot(view,n)<0.) discard;
    float fresnel=pow(clamp(1.-dot(n,view),0.,1.),2.);
    float key=pow(max(dot(n,normalize(vec3(-.22,.72,.48))),0.),2.);
    float sweep=pow(max(dot(n,normalize(view+vec3(-.33,.61,.30))),0.),24.);
    vec3 cream=vec3(1.19,.77,.40), cobalt=vec3(.31,.52,1.27);
    vec3 glass=mix(cream,cobalt,.71*fresnel)+key*vec3(.32,.21,.13)+.31*sweep;
    float alpha=amount*(reflecting>.5?.65:1.);
    o=vec4(glass*alpha,alpha);
}
"""


def heart_glass():
    outline = brand.heart_shape(120)
    angle = np.linspace(-np.pi / 2 + .006, np.pi / 2 - .006, 25)
    radius = np.cos(angle)[:, None]
    x = radius * outline[:, 0]
    y = radius * outline[:, 1]
    z = np.broadcast_to(.24 * np.sin(angle)[:, None], x.shape)
    profile = np.stack([x, y, z], axis=-1)
    verts, faces = kit._grid(profile, np.zeros((*profile.shape[:2], 2)), GOLD)
    # The curved front and back share a smooth polished shoulder at the outline.
    orient = np.sign(np.einsum("ij,ij->i", verts[:, :3], verts[:, 3:6]))
    verts[:, 3:6] *= np.where(orient < 0, -1, 1)[:, None]
    return verts, faces


def centre_title(block, centre, vertical=None):
    """Align the visible ink of each title line, including italic overhang."""
    bounds = []
    for line in range(block.lines):
        items = [item for item in block.items if item[4] == line]
        alpha_edges = []
        for piece, x, y, *_ in items:
            yy, xx = np.nonzero(piece["cover"] > .18)
            if not len(xx):
                continue
            scale = piece["w"] / piece["cover"].shape[1]
            alpha_edges.append((x + xx.min() * scale, x + (xx.max() + 1) * scale,
                                y + yy.min() * scale, y + (yy.max() + 1) * scale))
        if not alpha_edges:
            continue
        left = min(edge[0] for edge in alpha_edges)
        right = max(edge[1] for edge in alpha_edges)
        dx = centre - (left + right) * .5
        for item in items:
            item[1] += dx
            item[6] += dx
        bounds.extend(alpha_edges)
    if vertical is not None and bounds:
        top = min(edge[2] for edge in bounds)
        bottom = max(edge[3] for edge in bounds)
        dy = vertical - (top + bottom) * .5
        for item in block.items:
            item[2] += dy
    x0 = min(item[1] for item in block.items)
    x1 = max(item[1] + item[0]["w"] for item in block.items)
    y0 = min(item[2] for item in block.items)
    y1 = max(item[2] + item[0]["h"] for item in block.items)
    block.box = (x0, y0, x1, y1)
    block.pivot = (centre, vertical if vertical is not None else (y0 + y1) * .5)


EXPRESSION_VERT = """#version 330
uniform mat4 vp;
uniform vec3 centre, across, down;
uniform vec4 rect;
uniform float reflecting, plane;
out vec2 uv;
out vec3 world;
void main(){
    const vec2 quad[6]=vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),
                              vec2(0,0),vec2(1,1),vec2(0,1));
    uv=quad[gl_VertexID];
    vec2 xy=rect.xy+rect.zw*uv;
    world=centre+across*xy.x+down*xy.y;
    vec3 reflected=world;
    if(reflecting>.5) reflected.y=2.*plane-world.y;
    gl_Position=vp*vec4(reflected,1.);
}
"""

EXPRESSION_FRAG = """#version 330
uniform sampler2D glyph;
uniform vec3 accent, face;
uniform float opacity, reflecting, plane, veil, edge, t;
in vec2 uv;
in vec3 world;
out vec4 o;
void main(){
    if(reflecting>.5 && world.y<plane+.025) discard;
    if(veil>.5){
        vec2 r=(uv-.5)*2.;
        float falloff=1.-smoothstep(.38,1.,length(r));
        vec3 shade=mix(vec3(.009,.014,.035), accent*.17, .29+.19*r.y);
        float density=.53*opacity*falloff;
        o=vec4(shade*density,density);
        return;
    }
    vec2 stepUV=1./vec2(textureSize(glyph,0));
    float coverage=texture(glyph,uv).r;
    // A lit shoulder and a shaded shoulder on the same solid letter face.
    vec2 acrossLight=vec2(1.35,.75)*stepUV;
    float bevel=texture(glyph,uv+acrossLight).r-texture(glyph,uv-acrossLight).r;
    float side=texture(glyph,uv-vec2(.75,.85)*stepUV).r*(1.-coverage);
    float shadow=texture(glyph,uv-vec2(2.7,3.3)*stepUV).g*(1.-coverage);
    float front=smoothstep(uv.x-.04,uv.x+.028,edge);
    float trailing=exp(-max(edge-uv.x,0.)*10.)*(1.-smoothstep(.96,1.18,edge));
    float waterbounce=.5+.5*sin(world.x*1.6+world.z*.7-t*1.13);
    vec3 bronze=accent*.66+vec3(.25,.19,.15);
    vec3 enamel=mix(face,accent*1.45+vec3(.77,.46,.21),trailing*.54);
    enamel+=max(bevel,0.)*(vec3(.20,.16,.12)+accent*(.32+.3*waterbounce));
    enamel-=max(-bevel,0.)*.12;
    float alpha=(coverage+side*.54+shadow*.53)*front*opacity;
    vec3 colour=(enamel*coverage+bronze*side*.54+vec3(.006,.009,.024)*shadow*.53)*front*opacity;
    if(reflecting>.5){
        alpha=coverage*front*opacity*.44;
        colour=enamel*alpha*vec3(.71,.82,1.);
    }
    o=vec4(colour,clamp(alpha,0.,1.));
}
"""


class Expression:
    word_spacing = .16
    rise_seconds = .62
    paragraph_spacing = .10
    paragraph_rise = .48
    phrase_fade = .72
    meaning_offset = .25
    meaning_fade = .83
    name_offset = .44

    def __init__(self, letters, spec, colour):
        self.spec = spec
        name = spec["id"]
        self.accent = linear(colour)
        self.bounce = linear("#304D9B") if name == "compliment" else self.accent
        phrases = PHRASES[name]
        self.rows = []
        title, t, release = (spec[k] for k in ("title", "phrase", "release"))
        self.rows.append(self.row(letters, name.upper(), "sans-medium", 42, -170, .22, title,
                                  spec["paragraphs"][-1][1] + .045, .55, (.99, .85, .65)))
        for i, (phrase, size) in enumerate(zip(phrases, spec["sizes"])):
            self.rows.append(self.row(letters, phrase, "serif-bold-italic", size, -73 + 76 * i, 0.,
                                      t + .21 * i, release, self.phrase_fade,
                                      (1.34, 1.20, .99), spec["sweep"] and i == 0))
        y = -73 + 76 * (len(phrases) - 1) + 93
        for i, meaning in enumerate(MEANINGS[name]):
            self.rows.append(self.row(letters, meaning, "sans-medium", 47, y + 52 * i, .005,
                                      t + 1.14 + .22 * i, release + self.meaning_offset,
                                      self.meaning_fade, (1.08, 1.00, .85)))
        ready = max(row[0] + (len(row[-1]) - 1) * self.word_spacing + self.rise_seconds for row in self.rows)
        self.holds = [(ready, release)]
        self.paragraph_rows = []
        paragraph_fade = .54
        for paragraph, (start, stop) in zip(EXPLANATIONS[name], spec["paragraphs"], strict=True):
            rows = [self.row(letters, line, "sans-medium", 47, -75 + i * 61, .0,
                             start + i * .13, stop, paragraph_fade, (1.13, 1.04, .90))
                    for i, line in enumerate(paragraph)]
            ready = max(row[0] + (len(row[-1]) - 1) * self.paragraph_spacing + self.paragraph_rise
                        for row in rows)
            self.holds.append((ready, stop))
            self.paragraph_rows.extend(rows)
        self.end = self.rows[0][1] + self.meaning_fade
        self.veil_y = (y + 52 * (len(MEANINGS[name]) - 1) - 170) / 2
        for ready, stop in self.holds:
            if stop - ready < 4 + 1 / 60:
                raise ValueError(f"{name} needs four seconds with all its text fully formed")

    @staticmethod
    def row(letters, content, font, size, y, track, start, release, fade, face, sweep=False):
        block = lettering.Block(letters, dict(at=[0, 0], enter={}, exit={},
                                             lines=[dict(text=content, font=font, size=size, track=track)]),
                                {"cream": (1, 1, 1)})
        centre_title(block, 0, y)
        return start, release, fade, face, sweep, [(pc, x, top) for pc, x, top, *_ in block.items]

    def presence(self, t):
        rise = kit.smooth(self.spec["title"], self.spec["title"] + .74, t)
        return float(rise * (1 - kit.smooth(self.end - .68, self.end, t)))

    def pose(self, lens, t):
        x, y = self.spec["centre"]
        depth = .76 * lens.focus
        scale = 2 * depth * lens.tan / 1080
        # Give the setting a little parallax as the camera settles while keeping the
        # lettering in its quiet part of the composition. The tilted plane lives in 3D.
        x += 15 * math.sin((t - self.spec["title"]) * .39)
        y += 9 * math.sin((t - self.spec["title"]) * .32)
        centre = lens.pos + depth * lens.f + scale * ((x - 540 * lens.aspect) * lens.r + (540 - y) * lens.u)
        across = kit.unit(lens.r + self.spec["yaw"] * lens.f)
        down = -kit.unit(np.cross(across, lens.f))
        return centre, across * scale, down * scale

    def draw(self, vao, program, lens, t, posture, reflecting=0., plane=0.):
        centre, across, down = posture
        kit.put(program, vp=lens.vp, across=tuple(across), down=tuple(down), reflecting=reflecting,
                plane=plane, accent=self.accent, glyph=4, t=t)
        if not reflecting:
            kit.put(program, centre=tuple(centre + lens.f * .045 * lens.focus),
                    rect=(-600., self.veil_y - 300., 1200., 600.), veil=1., opacity=self.presence(t))
            vao.render(vertices=6)
        kit.put(program, centre=tuple(centre), veil=0.)
        self.draw_rows(vao, program, t, self.rows, self.word_spacing, self.rise_seconds)
        self.draw_rows(vao, program, t, self.paragraph_rows, self.paragraph_spacing, self.paragraph_rise)

    @staticmethod
    def draw_rows(vao, program, t, rows, spacing, rise_seconds):
        for start, release, fade, face, sweep, words in rows:
            if not start < t < release + fade:
                continue
            leave = float(kit.smooth(release, release + fade, t))
            for i, (piece, x, y) in enumerate(words):
                age = t - start - spacing * i
                rise = float(kit.smooth(0, rise_seconds, age))
                opacity = rise * (1 - leave)
                if opacity <= 0:
                    continue
                piece["tex"].use(4)
                edge = -.22 + 1.64 * rise if sweep else 2.
                kit.put(program, rect=(x, y + 24 * (1 - rise) - 9 * leave, piece["w"], piece["h"]),
                        opacity=opacity, face=face, edge=edge)
                vao.render(vertices=6)


class Scene:
    blur_spin = 1.37

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.track = kit.Track(cfg["camera"])
        self.look = kit.Track(cfg["look"])
        # Put the cut between shutter intervals so a frame never mixes two camera positions.
        self.inserts = [((round(shot["start"] * stage.fps) - .5) / stage.fps,
                         (round(shot["stop"] * stage.fps) - .5) / stage.fps,
                         kit.Track(shot["camera"])) for shot in cfg["inserts"]]
        self.shapes = cfg["shapes"]
        self.levels = cfg["garden"]["levels"]
        rng = np.random.default_rng(cfg["garden"]["seed"])
        C = stage.ctx
        self.pools, edges = place_basins(cfg)
        self.pool_data = self.pools[:, :4].copy()
        channels, streams, self.stream_data, sprays, self.landings = stream_mesh(self.pools, edges, cfg)
        world_frag = WORLD_FRAG.replace("POOL_COUNT", str(len(self.pools)))
        flow_count = str(len(self.stream_data))
        self.sky = stage.screen(SKY_FRAG)
        self.volumetric = stage.screen(AIR_FRAG)
        self.surface = C.program(vertex_shader=WORLD_VERT, fragment_shader=world_frag)
        self.flora = C.program(vertex_shader=FLOWER_VERT, fragment_shader=world_frag)
        self.flow = C.program(vertex_shader=STREAM_VERT, fragment_shader=STREAM_FRAG.replace("FLOW_COUNT", flow_count))
        self.spray = C.program(vertex_shader=SPRAY_VERT.replace("FLOW_COUNT", flow_count), fragment_shader=GRAIN_FRAG)
        self.p_emblem = C.program(vertex_shader=EMBLEM_VERT, fragment_shader=GRAIN_FRAG)
        self.p_globe = C.program(vertex_shader=GLOBE_VERT, fragment_shader=GLOBE_FRAG)
        self.p_heart = C.program(vertex_shader=HEART_VERT, fragment_shader=HEART_FRAG)
        self.heart = stage.mesh(self.p_heart, heart_glass())
        self.colours = np.array([linear(c) for c in GLASS_COLOURS], "f4")
        garden, trees = garden_mesh(cfg["garden"], rng)
        self.source_index = len(edges)
        self.streams = stage.mesh(self.flow, streams)
        structures, arches = sanctuary(cfg["garden"], rng)
        vegetation = botanical_border(cfg["garden"], rng)
        terrain = kit.join([garden, channels, trees, structures, arches, vegetation])
        self.terrain = stage.mesh(self.surface, terrain)
        self.reflected_garden = stage.mesh(self.surface, kit.join([trees, arches, vegetation]))
        stone = self.build_pools(stage, rng)
        self.build_shadow(stage, [terrain, stone])
        self.build_spray(stage, rng, sprays)
        self.build_emblem(stage, rng)
        self.build_globe(stage)
        # These are planar renders of actual geometry reflected across each water level.
        self.reflections = [(stage.mirror_tex, stage.mirror)]
        for _ in self.levels[1:]:
            dims = (max(stage.W // 3, 40), max(stage.H // 3, 24))
            tex = C.texture(dims, 4, dtype="f2")
            tex.repeat_x = tex.repeat_y = False
            self.reflections.append((tex, C.framebuffer([tex], C.depth_renderbuffer(dims))))
        self.black = C.texture((1, 1), 4, bytes(4))
        self.setup_words(stage)

    def build_pools(self, stage, rng):
        close, disk = basin_form(140)
        close = (kit.join([close, ornament()]), disk)
        far = basin_form(40)
        stone, water, blooms = [], [], []
        for i, (x, y, z, size, wake, _) in enumerate(self.pools):
            surface, disk = close if i < 6 else far
            at = np.array([x, y, z])
            rotation = float(rng.uniform(0, math.tau))
            stone.append(tagged(kit.move(surface, at, math.degrees(rotation), size), i))
            water.append(tagged(kit.move(disk, at, 0, size), i))
            garden = self.cfg["garden"]
            bottom = min(-.90 * size, earth_height(z, garden["levels"], garden["boundaries"]) - y - .03)
            top = -.80 * size
            pedestal = kit.lathe([
                [(.47 * size, bottom), (.52 * size, bottom + .045), (.46 * size, bottom + .086)],
                [(.46 * size, bottom + .086), (.25 * size, bottom + (top - bottom) * .36),
                 (.26 * size, top - .068), (.36 * size, top)],
            ], around=24 if i < 6 else 15, mat=STONE)
            stone.append(tagged(kit.move(pedestal, at), i))
            count = 11 + i % 3 if i < 6 else 2 + int(i % 5 != 2)
            for j in range(count):
                a = rotation + j * math.tau / count + rng.uniform(-.16, .16)
                # Reserve both near and far spill lips on the feature basins.
                if i < 6 and abs(math.sin(a)) > .91:
                    continue
                root = at + np.array([math.cos(a) * 1.015 * size, .10 + .06 * rng.random(),
                                      math.sin(a) * 1.015 * size])
                size_variation=rng.uniform(.78, 1.21) * (1.06 if i < 6 else .90 + .14*(i % 3))
                blooms.append((*root, a, wake + .38 + .15 * j, i, size_variation))
        stone = kit.join(stone)
        self.stone = stage.mesh(self.surface, stone)
        self.water = stage.mesh(self.surface, kit.join(water))
        self.flowers = stage.mesh(self.flora, kit.move(petal_mesh(), scale=.255),
                                  (np.asarray(blooms, "f4"), "3f 4f", "root", "settings"))
        self.flower_count = len(blooms)
        return stone

    def build_shadow(self, stage, meshes):
        self.light_vp = shadow_view()
        C = stage.ctx
        self.shadow = C.depth_texture((1024, 1024))
        self.shadow.compare_func = ""
        self.shadow.filter = (gl.LINEAR, gl.LINEAR)
        target = C.framebuffer(depth_attachment=self.shadow)
        program = C.program(vertex_shader=SHADOW_VERT, fragment_shader=SHADOW_FRAG)
        kit.put(program, lightVP=self.light_vp)
        target.use()
        target.clear(depth=1)
        C.enable(gl.DEPTH_TEST)
        for mesh in meshes:
            vao = stage.mesh(program, mesh)
            vao.render()
            vao.release()
        C.disable(gl.DEPTH_TEST)
        target.release()
        program.release()

    def build_spray(self, stage, rng, emitters):
        rows = []
        for root, angle, index, count in emitters:
            for j in range(count):
                phase, spread, size, strength = rng.random(4)
                rows.append((*root, phase, angle + spread * math.tau, size, index,
                             float(j % 5 == 0), .37 + .63 * strength))
        buf = stage.ctx.buffer(np.asarray(rows, "f4").tobytes())
        self.drops = stage.ctx.vertex_array(self.spray, [(buf, "3f 4f 2f", "root", "data", "extra")])

    def build_emblem(self, stage, rng):
        sh = self.shapes
        marks = brand.logo_points(n=6600, seed=19)
        xy = np.stack([marks["x"], marks["y"]], 1)
        put = np.stack([xy[:, 0], np.zeros(len(xy)), -xy[:, 1]], 1) * sh["height"]
        put += np.array(sh["centre"]) + [0, .13, 0]
        # The streams and basin rims supply the grains, with short sorted paths in the overhead view.
        count = len(put)
        idx = np.arange(count) % (len(self.pools) - 6) + 6
        angle = rng.uniform(0, math.tau, count)
        source = self.pools[idx, :3].copy()
        radius = self.pools[idx, 3] * rng.uniform(.35, 1., count)
        source[:, 0] += radius * np.cos(angle)
        source[:, 2] += radius * np.sin(angle)
        source[:, 1] += rng.uniform(.045, .17, count)
        rgb = np.asarray(marks["rgb"], float)
        if rgb.max() > 1.5:
            rgb /= 255
        order = np.argsort(put[:, 0])
        source = source[np.argsort(source[:, 0])]
        data = np.column_stack([source, put[order], rgb[order] ** 2.2, rng.random((count, 2))])
        buf = stage.ctx.buffer(data.astype("f4").tobytes())
        self.grains = stage.ctx.vertex_array(self.p_emblem,
                                            [(buf, "3f 3f 3f 2f", "root", "target", "colour", "seed")])

    def build_globe(self, stage):
        radius = self.shapes["globe"]
        a = np.linspace(-math.pi / 2 + .001, math.pi / 2 - .001, 58)
        profile = np.stack([np.cos(a) * radius, np.sin(a) * radius], axis=-1)
        self.globe = stage.mesh(self.p_globe, kit.lathe([profile], around=84))

    def setup_words(self, stage):
        L = self.letters = lettering.Lettering(stage)
        palette = dict(cream=(1, .93, .80), white=(1, .98, .94),
                       gold=(1, .76, .36), ink=(.02, .04, .16))
        logo = brand.logo_rgba(height=round(520 * L.k))
        self.emblem = L.picture(logo, 1.0)
        self.blocks = {s["id"]: lettering.Block(L, s, palette, {"emblem": logo}) for s in self.cfg["words"]}
        self.expression_program = stage.ctx.program(vertex_shader=EXPRESSION_VERT,
                                                     fragment_shader=EXPRESSION_FRAG)
        self.expression_quad = stage.ctx.vertex_array(self.expression_program, [])
        rim = dict(gratitude="#FFAF4C", compliment="#6F8CFF", encouragement="#A768FF")
        self.expressions = [Expression(L, spec, rim[spec["id"]]) for spec in self.cfg["expressions"]]
        self.reading_tracks = []
        for expression in self.expressions:
            spec = expression.spec
            start = spec["title"]
            ready, release = expression.holds[0]
            middle = (ready + release) * .5
            stop = spec["paragraphs"][0][0]
            keys = [(start, start), (ready, middle - 1.05), (release, middle + 1.05), (stop, stop)]
            self.reading_tracks.append((start, stop, kit.Track(
                [dict(t=t, scene_time=u) for t, u in keys])))
        coda = self.cfg["closing_line"]
        self.closing = lettering.Block(L, dict(at=[960, coda["at"]], shadow=0.,
                                             enter=dict(t=coda["start"], takes=.70, style="rise", far=9),
                                             exit=dict(t=400, takes=1, style="up"),
                                             lines=[dict(text=CLOSING_LINE, size=36, font="sans-medium",
                                                         colour="ink")]), palette)
        centre_title(self.closing, 540 * L.aspect, coda["at"])
        for b in self.blocks.values():
            if b.id in ("concert", "title", "card"):
                centre_title(b, 540 * L.aspect, 540 if b.id != "card" else None)
            if "glint" in b.spec:
                b.spec["_glint"] = palette[b.spec["glint"]]

    def lens(self, t, aspect, jitter):
        track = next((shot for lo, hi, shot in self.inserts if lo <= t < hi), self.track)
        camera_time = next((curve("scene_time", t) for lo, hi, curve in self.reading_tracks if lo < t < hi), t)
        return kit.lens_at(track, camera_time, aspect, jitter)

    def grade(self, t):
        return dict(exposure=self.track("exposure", t))

    def light_values(self, t):
        level = self.look("level", t)
        dawn = self.look("dawn", t)
        p = self.pools
        lit = kit.smooth(0, 2.2, t - p[:, 4])
        wave = np.exp(-np.maximum(t - p[:, 4] - .5, 0.) * .55) * lit
        brightness = lit * (.05 + .71 * level) + wave * .27
        climax = kit.smooth(self.shapes["reveal"] + 12, self.shapes["morph"] - 1.2, t)
        brightness[6:] += climax * .56
        brightness *= (1. - .68 * dawn)
        lamps = np.column_stack([brightness, p[:, 5], np.zeros(len(p)), p[:, 4]])
        morph = float(kit.smooth(self.shapes["morph"], self.shapes["morph_end"], t))
        return level, dawn, lamps.astype("f4"), morph

    def traveling_heart(self, expression, t):
        if not expression or expression.spec["id"] != "compliment":
            return None
        start = expression.spec["phrase"] + 2.6
        u = (t - start) / 4.55
        if not 0 < u < 1:
            return None
        ride = float(kit.smooth(.06, .95, u))
        a, b = self.pools[[3, 4], :3]
        lift = .24 + .60 * math.sin(ride * math.pi)
        centre = a + (b - a) * ride + [0., lift, 0.]
        opacity = float(kit.smooth(0., .17, u) * (1 - kit.smooth(.84, 1., u)))
        return centre, opacity, ride

    def draw_heart(self, ctx, target, lens, view, heart, reflecting=0., plane=0.):
        centre, opacity, ride = heart
        right = kit.unit(lens.r * [1, 0, 1])
        face = np.cross(right, [0, 1, 0])
        yaw = .23 * math.cos(math.pi * ride)
        across = right * math.cos(yaw) + face * math.sin(yaw)
        forward = np.cross(across, [0, 1, 0])
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
        target.depth_mask = False
        kit.put(self.p_heart, **view, centre=tuple(centre), across=tuple(across), forward=tuple(forward),
                size=.44, amount=opacity, reflecting=reflecting, plane=plane)
        self.heart.render()
        target.depth_mask = True
        ctx.disable(gl.BLEND)

    def draw(self, stage, lens, t, mirror):
        C = stage.ctx
        level, dawn, lamps, morph = self.light_values(t)
        view = kit.lens_values(lens)
        expression = next((e for e in self.expressions if e.spec["title"] < t < e.end), None)
        posture = expression.pose(lens, t) if expression else None
        heart = self.traveling_heart(expression, t)
        sky = dict(t=t, level=level, dawn=dawn)
        scene = dict(**view, **sky, lamps=lamps, pools=self.pool_data, flowerColours=self.colours,
                     lightVP=self.light_vp, shadow=3, landings=self.landings)
        scene.update(expressionLight=(0., 0., 0., 0.), expressionTint=(0., 0., 0.))
        if expression:
            scene.update(expressionLight=(*posture[0], .54 * expression.presence(t)),
                         expressionTint=expression.bounce)
        scene["heartLight"] = (*heart[0], .63 * heart[1]) if heart else (0., 0., 0., 0.)
        self.shadow.use(3)
        flow = dict(**view, **sky, flow=self.stream_data, morph=morph, flowerColours=self.colours,
                    sourceIndex=self.source_index)
        for i in range(3):
            self.black.use(i)
        # Reflections get the same camera and shader time. Draw only above the plane.
        for i, (plane, (tex, fbo)) in enumerate(zip(self.levels, self.reflections)):
            fbo.use()
            fbo.clear(0, 0, 0, 1e4, depth=1)
            C.disable(gl.DEPTH_TEST)
            stage.run(self.sky, fbo, **view, **sky, reflection=1.)
            C.enable(gl.DEPTH_TEST)
            reflected_eye = tuple(lens.pos * [1, -1, 1] + [0, 2 * plane, 0])
            uniforms = dict(scene, reflecting=1., plane=plane, eye=reflected_eye, morph=morph)
            kit.put(self.surface, **uniforms)
            self.reflected_garden.render()
            self.stone.render()
            kit.put(self.flora, **uniforms)
            self.flowers.render(instances=self.flower_count)
            self.draw_streams(C, fbo, dict(flow, reflecting=1., plane=plane, eye=reflected_eye))
            if heart:
                reflection = dict(view, eye=reflected_eye)
                self.draw_heart(C, fbo, lens, reflection, heart, 1., plane)
            if expression:
                self.draw_expression(expression, C, fbo, lens, t, posture, 1., plane)
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)

        stage.ms.use()
        C.disable(gl.DEPTH_TEST)
        stage.run(self.sky, stage.ms, **view, **sky, reflection=0.)
        C.enable(gl.DEPTH_TEST)
        for i, (tex, _) in enumerate(self.reflections):
            tex.use(i)
        scene.update(reflecting=0., plane=0., res=(stage.W, stage.H), morph=morph,
                     mirrorTop=0, mirrorMid=1, mirrorLow=2)
        kit.put(self.surface, **scene)
        self.terrain.render()
        self.stone.render()
        self.water.render()
        kit.put(self.flora, **scene)
        self.flowers.render(instances=self.flower_count)
        self.draw_streams(C, stage.ms, dict(flow, reflecting=0., plane=0.))
        C.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        stage.ms.depth_mask = False
        kit.put(self.spray, **flow, height=float(stage.H))
        self.drops.render(gl.POINTS)
        globe_rise = float(kit.smooth(*self.shapes["globe_rise"], t))
        globe_light = globe_rise * (1. - float(kit.smooth(self.shapes["morph"] + .3, self.shapes["morph_end"], t)))
        if globe_light > 0:
            sphere_centre = tuple(np.array(self.shapes["centre"]) + [0., 1.35 + 1.2 * globe_rise, -.43])
            C.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            kit.put(self.p_globe, **view, **sky, amount=globe_light, centre=sphere_centre)
            self.globe.render()
            C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        if morph > 0:
            fade = 1. - float(kit.smooth(self.shapes["mark"], self.shapes["morph_end"] + .95, t))
            kit.put(self.p_emblem, **view, t=t, morph=morph, fade=fade, height=float(stage.H))
            self.grains.render(gl.POINTS)
        stage.ms.depth_mask = True
        C.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        if heart:
            self.draw_heart(C, stage.ms, lens, view, heart)
        if expression:
            self.draw_expression(expression, C, stage.ms, lens, t, posture)

    def draw_expression(self, expression, ctx, target, lens, t, posture, reflecting=0., plane=0.):
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
        target.depth_mask = False
        expression.draw(self.expression_quad, self.expression_program, lens, t, posture, reflecting, plane)
        target.depth_mask = True
        ctx.disable(gl.BLEND)

    def draw_streams(self, ctx, target, uniforms):
        # Keep the opaque scene's depth under the transmissive water.
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
        target.depth_mask = False
        kit.put(self.flow, **uniforms)
        self.streams.render()
        target.depth_mask = True
        ctx.disable(gl.BLEND)

    def air(self, stage, lens, t):
        level = self.look("level", t)
        dawn = self.look("dawn", t)
        cues = self.cfg["air"]
        thread = kit.smooth(*cues["thread_in"], t) * (1 - kit.smooth(*cues["thread_out"], t))
        descent = kit.smooth(*cues["descent_in"], t) * (1 - kit.smooth(*cues["descent_out"], t))
        opening = kit.smooth(*cues["arch_in"], t) * (1 - kit.smooth(*cues["arch_out"], t))
        stage.hdr.use(0)
        stage.run(self.volumetric, stage.scratch_fbo, **kit.lens_values(lens), scene=0,
                  t=t, dawn=dawn, level=level, beam=tuple(float(x) for x in self.pools[0, :3]),
                  thread=float(thread), descent=float(descent), opening=float(opening))
        stage.add_scratch()

    def over(self, stage, t):
        L = self.letters
        L.exposure = self.track("exposure", t)
        sh = self.shapes
        show = float(kit.smooth(sh["mark"], sh["morph_end"] + .95, t))
        if show > 0:
            lens = self.lens(t, L.aspect, (0, 0))
            p = np.array(sh["centre"]) + [0, .13, 0] - lens.pos
            z = p @ lens.f
            x = (0.5 + 0.5 * (p @ lens.r) / (z * lens.tan * lens.aspect)) * 1080 * L.aspect
            y = (0.5 - 0.5 * (p @ lens.u) / (z * lens.tan)) * 1080
            h = sh["height"] / (z * 2 * lens.tan) * 1080
            rise = float(kit.smooth(sh["card_at"], sh["card_at"] + sh["card_takes"], t))
            x, y, h = (a + rise * (b - a) for a, b in zip((x, y, h), sh["card"]))
            w = h * self.emblem["w"]
            L.put(self.emblem, x - w / 2, y - h / 2, alpha=show, w=w, h=h)
        for block in self.blocks.values():
            block.draw(t, self.blocks)
        self.closing.draw(t, self.blocks)


if __name__ == "__main__":
    kit.render("s08", Scene)
