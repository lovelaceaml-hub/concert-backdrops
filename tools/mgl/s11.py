"""Song 11: a blue-and-gold journey from the water below Zion to the Earth above it."""

import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

import kit
import lettering

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand  # noqa: E402


SKY = """#version 330
"""

SKY_LIGHT = """
vec3 skyColour(vec3 ray, vec3 sunrise, float t, float level, float dawn, float pastel) {
    float h = ray.y;
    float sun = max(0., dot(ray, sunrise));
    float horizon = exp(-abs(h-.02)*6.);
    vec3 top = vec3(.009,.019,.046) * (.42+.70*level);
    vec3 edge = vec3(.028,.061,.104) * (.29+.82*level);
    vec3 colour = mix(top, edge, horizon);
    float wisps = fbm2(vec2(ray.x*7.+t*.004, h*33.-ray.z*2.));
    colour += vec3(.045,.075,.115) * pow(wisps, 3.) * horizon * (.20+.64*level);
    colour += dawn * (vec3(.44,.22,.085)*pow(sun,12.)*horizon
                      + vec3(.27,.12,.035)*pow(sun,38.));
    vec3 day = mix(vec3(.57,.61,.88), vec3(1.04,.74,.59), horizon);
    day = mix(day, vec3(.32,.71,.76), (1.-smoothstep(-.42,-.035,h)));
    day += vec3(.22,.22,.25) * pow(wisps, 2.) * (.4+.6*horizon);
    day += vec3(.36,.23,.10)*pow(sun,8.);
    return mix(colour, day, pastel);
}
"""

SKY += (
    """
in vec2 uv;
out vec4 pixel;
uniform vec3 fw, rt, up, sunrise;
uniform float tanfov, aspect, t, level, dawn, pastel, skyDist;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec2 screen = uv * 2. - 1.;
    vec3 ray = normalize(fw + tanfov * (rt * aspect * screen.x + up * screen.y));
    pixel = vec4(skyColour(ray,sunrise,t,level,dawn,pastel),skyDist);
}
"""
)

SURFACE_VERTEX = """#version 330
in vec3 pos, nrm;
in vec2 st;
in float mat;
uniform mat4 vp;
uniform vec3 eye, fw;
uniform float mirror;
out vec3 p, n;
out vec2 uv;
out float depth;
flat out int material;
void main() {
    p = pos;
    n = nrm;
    uv = st;
    material = int(mat + .5);
    vec3 q = vec3(pos.x, pos.y*mirror, pos.z);
    gl_Position = vp * vec4(q, 1.);
    depth = max(.05, dot(q - vec3(eye.x, eye.y*mirror, eye.z), fw));
}
"""

STONE = (
    """#version 330
in vec3 p, n;
in vec2 uv;
in float depth;
flat in int material;
out vec4 pixel;
uniform vec3 eye, sunrise, sanctuary, beacon;
uniform float level, dawn, t, arrival, pulse, pastel;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec3 norm = normalize(n);
    vec3 view = normalize(eye - p);
    vec3 key = normalize(sanctuary - p);
    vec3 leader = beacon - p;
    float keyAtten = 1. / (1. + dot(sanctuary-p,sanctuary-p)*.032);
    float falloff = 1. / (1. + dot(leader,leader)*.24);
    float warm = .08 + level * (.55*keyAtten*(.36+.64*max(0.,dot(norm,key))) +
                  .22*dawn*max(0., dot(norm,sunrise)));
    warm += .56*arrival*falloff;
    float blue = (.08+.11*level) * (.65+.35*dot(norm,normalize(vec3(-.5,1.,.8))));
    vec3 tint = vec3(.094,.145,.222);
    float rough = .65;
    if (material == 1) { tint = vec3(.35,.27,.192); rough = .48; }
    if (material == 2) { tint = vec3(.62,.36,.13); rough = .23; }
    if (material == 3) { tint = vec3(.083,.16,.29); rough = .32; }
    float textureGrain = .83 + .24*noise3(p*8.) + .12*noise3(p*1.7);
    vec2 stoneUV = vec2(p.x + .34*p.z, p.y + .13*p.z);
    vec2 block = abs(fract(vec2(stoneUV.x*1.15 + .5*floor(stoneUV.y*2.8),
                                stoneUV.y*2.8))-.5);
    float seams = 1. - .18*smoothstep(.465,.496,max(block.x,block.y));
    if (material < 2) textureGrain *= seams;
    float glint = pow(max(dot(norm,normalize(key+view)),0.),mix(85.,11.,rough));
    vec3 colour = tint * textureGrain * (blue*vec3(.46,.70,1.15)+warm*vec3(1.,.65,.34));
    colour += vec3(1.,.64,.24) * glint * keyAtten * (1.-rough) * (.12+.6*level);
    if (material == 4) {
        float ribs = .64+.36*pow(abs(sin(uv.x*89.)),4.);
        colour = vec3(1.0,.53,.19) * (level+.45*pulse)*ribs;
    }
    if (material == 5) {
        float lead = pow(abs(sin((uv.x+uv.y)*28.)*sin((uv.x-uv.y)*32.)),.4);
        colour = vec3(.15,.42,.91) * (level+.15*pulse) * (.32+.68*lead);
    }
    float haze = 1.-exp(-depth*(.004+.004*dawn));
    colour = mix(colour, vec3(.029,.050,.087)*(.22+.60*level), haze);
    if(pastel>0.) {
        vec3 air = skyColour(-view,sunrise,t,level,dawn,pastel);
        colour = mix(colour,air,.87*pastel);
    }
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));      // a surface seen edge-on can give one sample a wild value: keep it in range
}
"""
)

WATER = (
    """#version 330
in vec3 p;
in float depth;
out vec4 pixel;
uniform sampler2D reflected;
uniform vec2 size;
uniform vec3 eye, sunrise, sanctuary;
uniform float t, level, dawn, pastel, reflections;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec2 q = p.xz;
    float fade = exp(-depth*.011);
    float a = sin(q.y*1.46 + q.x*.37 - t*.72);
    float b = sin(q.x*2.08 + q.y*.85 + t*.83);
    float c = sin(q.y*3.02 - q.x*.55 - t*1.2);
    vec3 ripple = normalize(vec3(.023*(a+b),1.,.032*(a+b+c)*fade));
    vec3 v = normalize(eye-p);
    float fresnel = pow(clamp(1.-dot(ripple,v),0.,1.),3.);
    vec2 at = gl_FragCoord.xy / size + vec2(b+a*.5,c+b*.35)*.008*fade;
    vec3 reflection = vec3(0.);
    if(reflections>0.) reflection = textureLod(reflected,clamp(at,vec2(.003),vec2(.997)),1.+1.5*(1.-fade)).rgb;
    vec3 light = normalize(vec3(sanctuary.x,7.,sanctuary.z)-p);
    float shine = pow(max(dot(ripple, normalize(light+v)),0.),23.);
    float dawnLight = pow(max(dot(reflect(-v,ripple),sunrise),0.),12.);
    vec3 colour = vec3(.006,.021,.046)*(.34+.83*level);
    colour += fresnel*(reflection*reflections*vec3(.70,.87,1.)*.50
                       + vec3(.015,.036,.062)*(.25+.7*level));
    colour += shine*vec3(.17,.09,.034)*level + dawnLight*dawn*fresnel*vec3(.35,.19,.09);
    colour += vec3(.011,.019,.023)*(.5+.5*a*b)*fade*level;
    float mist = max(smoothstep(62.,131.,depth),.96*pastel);
    if(mist>0.) colour = mix(colour,skyColour(-v,sunrise,t,level,dawn,pastel),mist);
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));      // a surface seen edge-on can give one sample a wild value: keep it in range
}
"""
)

EARTH_VERTEX = """#version 330
in vec3 pos;
in vec2 st;
uniform mat4 vp;
uniform vec3 centre, eye, fw;
uniform vec2 spin;
uniform float radius, mirror;
out vec3 surface, world;
out vec2 uv;
out float depth;
vec3 rotate(vec3 p) {
    return vec3(spin.x*p.x+spin.y*p.z,p.y,spin.x*p.z-spin.y*p.x);
}
void main() {
    uv = st;
    surface = rotate(pos);
    world = centre + radius*surface;
    vec3 q = world * vec3(1.,mirror,1.);
    gl_Position = vp*vec4(q,1.);
    depth = dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw);
}
"""

EARTH_LIGHT = (
    """#version 330
in vec3 surface, world;
in vec2 uv;
in float depth;
out vec4 pixel;
uniform sampler2D dayMap, nightMap, landMap;
uniform vec3 eye, sun, sunrise;
uniform float level, day, t, dawn, arrival, coda, pastel, vanish;
uniform int atmosphere;
"""
    + kit.NOISE
    + SKY_LIGHT
    + """
void main() {
    vec3 n = normalize(surface);
    vec3 view = normalize(eye-world);
    float facing = dot(n,view);
    if(facing<=0.) discard;
    float mu = dot(n,sun);
    float rim = pow(max(1.-facing,0.),3.4);
    vec3 marine = vec3(.018,.11,.22);
    if(atmosphere==1) {
        float edge = pow(max(1.-facing,0.),5.);
        vec3 c = mix(vec3(.065,.29,.63),vec3(.89,.39,.12),smoothstep(-.32,.22,mu)*dawn);
        pixel = vec4(clamp(c*edge*(.26+.58*level)*(1.-coda)*(1.-vanish),0.,24.),max(depth,.05));
        return;
    }
    vec3 source = texture(dayMap,uv).rgb;
    vec3 city = texture(nightMap,uv).rgb;
    float land = texture(landMap,uv).r;
    float cloud = smoothstep(.49,.78,fbm2(vec2(uv.x*47.+t*.003,uv.y*26.)));
    vec3 ocean = marine * (.45+.65*source.b);
    vec3 foliage = vec3(.035,.24,.126) + source*vec3(.29,.57,.23);
    vec3 colour = mix(ocean, foliage, land);
    float light = smoothstep(-.22,.76,mu);
    colour *= (.12+.34*day)+(day+.22)*light*.81;
    float oceanGlint = pow(max(0.,dot(n,normalize(sun+view))),26.)*(1.-land);
    colour += vec3(.91,.53,.25)*oceanGlint*day*.53;
    colour += cloud*mix(vec3(.037,.100,.18),vec3(.61,.74,.85),light*day)*(.35+.6*level);
    float night = 1. - smoothstep(-.15,.27,mu+.20*day);
    colour += vec3(1.,.56,.24)*pow(max(city.r,city.g),1.45)*(night*.88+.12)*arrival;
    colour += rim*(vec3(.038,.20,.43)*(level+.3)+vec3(.92,.35,.073)*dawn*light);
    vec3 globeInk = vec3(.72,.23,.13)*(1.-.18*rim);
    colour = mix(colour, globeInk, coda);
    if(vanish>0.) colour=mix(colour,skyColour(-view,sunrise,t,level,dawn,pastel),vanish);
    pixel = vec4(clamp(colour,0.,24.),max(depth,.05));      // a surface seen edge-on can give one sample a wild value: keep it in range
}
"""
)

POINT_FRAGMENT = """#version 330
in vec3 tone;
in float strength;
out vec4 pixel;
void main() {
    vec2 q = gl_PointCoord*2.-1.;
    float r = dot(q,q);
    float body = exp(-r*3.8)*(1.-smoothstep(.48,1.,r));
    pixel = vec4(tone*strength*body,0.);
}
"""

EARTH_POINTS = """#version 330
in vec3 fromDir, toDir;
in vec4 info;
uniform mat4 vp;
uniform vec3 centre, eye, fw;
uniform vec2 spin;
uniform float radius, t, arrival, day, level, dawn, pastel, px, vanish;
out vec3 tone;
out float strength;
void main() {
    bool river = info.w > .5;
    float index = fract(info.x + t*(.050+info.z*.020));
    float angle = acos(clamp(dot(fromDir,toDir),-.9999,.9999));
    vec3 direction = fromDir;
    if(river) {
        direction = (sin((1.-index)*angle)*fromDir + sin(index*angle)*toDir) / sin(angle);
    }
    vec3 p = vec3(spin.x*direction.x+spin.y*direction.z,direction.y,
                  spin.x*direction.z-spin.y*direction.x);
    float lifted = river ? .015+.092*sin(index*3.141593) : .0015;
    vec3 q = centre + radius*(1.+lifted)*p;
    float z = dot(q-eye,fw);
    gl_Position = vp*vec4(q,1.);
    float star = .74+.26*sin(t*(1.+2.*info.y)+info.y*88.);
    float edge = smoothstep(0.,.10,dot(p,normalize(eye-q)));
    float wake = smoothstep(info.y*.52, .15+info.y*.61, arrival);
    float fade = river ? smoothstep(0.,.10,index)*(1.-smoothstep(.88,1.,index)) : 1.;
    fade *= edge*(1.-pastel)*(1.-vanish);
    tone = mix(vec3(.29,.47,.89),vec3(1.,.60,.24),river ? .39+.40*info.y : .64+.36*info.y);
    strength = wake*fade*star*(river ? .25+1.02*dawn : .15+.38*level)
               *info.z*(1.-.36*day);
    gl_PointSize = clamp(1.65 + px/max(z,1.)*(river ? .065 : .039)*info.z, 1.65, 5.0);
}
"""

ZION_POINTS = """#version 330
in vec3 local, anchor;
in vec4 info;
uniform mat4 vp;
uniform vec3 eye, fw, leader;
uniform float t, level, pulse, mirror, walkers, arrival, px, pointScale, pastel, choir, travel;
out vec3 tone;
out float strength;
void main() {
    float kind=info.w;
    vec3 p=local+anchor;
    float gait = t*2.6 + anchor.z*.77 + info.y;
    float show=1.;
    float intensity=.50;
    if (kind<.5) {
        p.y += .012*sin(gait+local.y);
        p.x += .021*sin(gait*.7+local.y*1.5)*local.y;
        show = choir*(.40+.60*smoothstep(.20,.83,level));
    } else if (kind<1.5) {
        float u = fract(info.x+travel*(.049+info.y*.010));
        float path = sin(u*2.95);
        p.x = 5. + anchor.x*pow(1.-u,.70) + 1.8*path + local.x;
        p.z = mix(12.,-23.,u) + local.z + anchor.z*.37;
        p.y = .10+local.y + 2.1*smoothstep(.61,.94,u) + .040*sin(gait);
        p.z += .09*sin(gait+local.x*11.)*(1.-smoothstep(.30,.70,local.y));
        show = walkers*smoothstep(.10,.27,u)*(1.-smoothstep(.92,1.,u));
        intensity=.42;
    } else if(kind<2.5) {
        p += vec3(.21*sin(t*.48+info.x*33.),.13*sin(t*.62+info.y*35.),.25*cos(t*.44+info.x*23.));
        show = .11+.31*level;
        intensity=.31;
    } else if(kind<3.5) {
        p=leader+local*(.58+.48*arrival);
        p.y+=.17*sin(t*1.6+info.x*23.);
        p.x+=.15*sin(t*1.2+info.y*28.);
        show=arrival;
        intensity=.72;
    } else {
        // Conductor, centered ahead of the first row. The arms and baton share the same cue.
        float breath = sin(t*2.05)*.34 + pulse*.33;
        float lift = smoothstep(.18,.78,abs(local.x));
        p.y += lift*(.21+breath)*(local.x>0. ? 1.0 : .68);
        p.z += lift*.14*cos(t*2.05);
        show=choir;
        intensity=.70;
    }
    vec3 q=p*vec3(1.,mirror,1.);
    float z=dot(q-vec3(eye.x,eye.y*mirror,eye.z),fw);
    gl_Position=vp*vec4(q,1.);
    float shimmer=.74+.26*sin(t*(.8+info.y*2.)+info.y*172.);
    float hue=info.z;
    tone=mix(vec3(.115,.36,1.),vec3(1.,.47,.105),hue);
    strength=show*shimmer*intensity*(.15+.60*level+.24*pulse)*(1.-pastel)
             *smoothstep(.9,3.5,z);
    if (kind>2.5 && kind<3.5) strength*=1.4;
    float size = (kind>1.5 && kind<2.5) ? .022 : .018;
    float floorSize = kind<1.5 || kind>3.5 ? 1.50*pointScale : 1.50;
    gl_PointSize=clamp(floorSize + px/max(1.,z)*size,floorSize,7.0);
}
"""

ASSEMBLY = """#version 330
in vec3 orbit, destination;
in vec3 colour;
in vec2 info;
uniform mat4 vp;
uniform vec3 centre, right, up, toward, fw, eye;
uniform float t, px, fade, scale;
out vec3 tone;
out float strength;
void main() {
    float k=smoothstep(.12+info.x*.86,1.95+info.x*.69,t);
    vec3 local=mix(orbit,destination,k);
    float swell=sin(3.141593*k)*.12;
    local.xy += vec2(-orbit.y,orbit.x)*swell;
    vec3 p=centre+scale*(local.x*right+local.y*up+local.z*toward);
    gl_Position=vp*vec4(p,1.);
    float z=dot(p-eye,fw);
    tone=mix(vec3(1.,.67,.29),colour,k);
    strength=info.y*fade*smoothstep(0.,.42+info.x*.63,t)*(.74-.20*k);
    gl_PointSize=clamp(2.0+px/max(z,1.)*.050,2.,5.6);
}
"""


def earth_mesh():
    lon, lat = np.meshgrid(
        np.linspace(-np.pi, np.pi, 145), np.linspace(np.pi / 2, -np.pi / 2, 73)
    )
    xyz = directions(lon, lat)
    uv = np.stack((lon / (2 * np.pi) + 0.5, 0.5 - lat / np.pi), axis=-1)
    return kit._grid(xyz, uv, 0, wrap=True)


def directions(longitude, latitude):
    return np.stack(
        (
            np.sin(longitude) * np.cos(latitude),
            np.sin(latitude),
            np.cos(longitude) * np.cos(latitude),
        ),
        axis=-1,
    )


def lancet(x, y, z, w, h, material):
    """A pointed glass panel and its raised metal frame."""
    flank = np.linspace(0, 1, 15)
    rise = y + h * (0.63 + 0.37 * np.sin(flank * np.pi / 2))
    left = x - 0.5 * w * np.cos(flank * np.pi / 2) ** 1.35
    xx = np.r_[x - w / 2, left, 2 * x - left[-2::-1], x + w / 2]
    yy = np.r_[y, rise, rise[-2::-1], y]
    points = np.column_stack((xx, yy, np.full(len(xx), z)))
    uvs = np.column_stack(((xx - x) / w + 0.5, (yy - y) / h))
    center = np.array([[x, y + h * 0.36, z]])
    vertices = np.column_stack(
        (
            np.vstack((center, points)),
            np.tile([0, 0, 1], (len(points) + 1, 1)),
            np.vstack(([0.5, 0.36], uvs)),
            np.full(len(points) + 1, material),
        )
    )
    ids = np.arange(1, len(points) + 1)
    fan = np.column_stack((ids * 0, ids, np.roll(ids, -1)))
    edge = kit.tube(np.vstack((points, points[:1])), 0.032, sides=5, mat=2)
    return [(vertices, fan), edge]


def sanctuary(x, z):
    """Tiered limestone nave, inset lancets, roof seams and slender brass lantern towers."""
    b = kit.box
    pieces = [
        b((x, 2.1, z), (12, 0.92, 8.8), 0),
        b((x, 4.25, z), (10.4, 3.75, 7.2), 1),
        b((x, 6.33, z), (10.8, 0.27, 7.55), 2),
    ]
    for side in (-1, 1):
        eave = x + side * 5.4
        pieces.append(
            kit.quad(
                (eave, 6.46, z + 3.85),
                (eave, 6.46, z - 3.85),
                (x, 8.88, z - 3.85),
                (x, 8.88, z + 3.85),
                3,
                facing=(0, 1, 0),
            )
        )
        for zz in np.linspace(z - 3.75, z + 3.75, 16):
            pieces.append(kit.tube([(eave, 6.47, zz), (x, 8.91, zz)], 0.025, 5, 2))
        pieces.append(
            kit.tube([(eave, 6.50, z + 3.9), (x, 8.94, z + 3.9)], 0.067, 7, 2)
        )
        xx = x + side * 6.12
        pieces.append(b((xx, 4.55, z + 0.8), (1.42, 5.2, 1.65), 1))
        pieces.append(b((xx, 6.72, z + 0.8), (1.57, 0.19, 1.81), 2))
        profiles = [
            [(0.87, 7.1), (0.64, 7.31), (0.60, 7.84), (0.75, 7.98)],
            [(0.75, 7.98), (0.57, 8.56), (0.28, 9.41), (0.023, 10.54)],
        ]
        pieces.append(kit.move(kit.lathe(profiles, around=12, mat=2), (xx, 0, z + 0.8)))
        pieces.extend(lancet(xx, 4.87, z + 1.64, 0.65, 1.44, 4))
    pieces.extend(lancet(x, 2.41, z + 3.615, 1.72, 3.67, 4))
    for xx in (x - 3.72, x - 2.27, x + 2.27, x + 3.72):
        pieces.extend(lancet(xx, 3.24, z + 3.62, 0.76, 2.18, 5))
        pieces.append(b((xx + 0.46, 4.10, z + 3.68), (0.14, 3.4, 0.32), 1))
    for i in range(3):
        pieces.append(b((x, 6.55 + i * 0.22, z + 3.70), (5.9 - i * 1.3, 0.11, 0.26), 2))
    face = z + 3.84
    theta = np.linspace(0.0, 2 * np.pi, 65)
    for radius, tube, material in (
        (0.72, 0.049, 2),
        (0.58, 0.035, 4),
        (0.21, 0.028, 2),
    ):
        circle = np.column_stack(
            (
                x + radius * np.cos(theta),
                7.67 + radius * np.sin(theta),
                np.full(len(theta), face),
            )
        )
        pieces.append(kit.tube(circle, tube, 6, material))
    for angle in theta[::8][:-1]:
        outer = (x + 0.57 * np.cos(angle), 7.67 + 0.57 * np.sin(angle), face)
        inner = (
            x + 0.21 * np.cos(angle + 0.42),
            7.67 + 0.21 * np.sin(angle + 0.42),
            face,
        )
        pieces.append(kit.tube([inner, outer], 0.027, 6, 2))
    column = kit.lathe(
        [
            [
                (0.25, 0),
                (0.24, 0.16),
                (0.17, 0.27),
                (0.16, 2.94),
                (0.23, 3.11),
                (0.25, 3.26),
            ]
        ],
        around=14,
        mat=1,
        bump=lambda a, h, r: r * (1.0 + 0.055 * np.cos(9 * a)),
    )
    for dx in (-4.78, -1.30, 1.30, 4.78):
        pieces.append(kit.move(column, (x + dx, 2.40, z + 3.82)))
    return pieces


def architecture(zion, rng):
    x, z = zion["centre_x"], zion["church_z"]
    b = kit.box
    pieces = sanctuary(x, z)
    # Elevated terrace fronts, with uninterrupted central access from the water.
    for i in range(9):
        y = 0.12 + i * 0.225
        front = -7.6 - i * 2.27
        width = 24 - i * 0.74
        pieces.append(b((x, y * 0.5, front - 1.0), (width, y, 2.34), 0))
        pieces.append(b((x, y + 0.025, front + 0.04), (width, 0.085, 0.16), 2))
        for side in (-1, 1):
            at = x + side * (width * 0.5 - 0.45)
            pieces.append(b((at, y + 0.49, front - 0.48), (0.25, 0.96, 0.27), 1))
            pieces.append(b((at, y + 1.01, front - 0.48), (0.34, 0.22, 0.32), 4))
        for offset in (-8, -5.8, -3.6, 3.6, 5.8, 8):
            pieces.append(
                b((x + offset, y + 0.057, front + 0.035), (0.65, 0.085, 0.17), 4)
            )
    pieces.append(b((x, 1.06, -28.2), (23.5, 2.12, 7.5), 0))
    for row in range(3):
        y = 2.05 + 0.39 * row
        zz = zion["choir_z"] - row * 1.41
        pieces.append(b((x, y - 0.18, zz), (21.2, 0.39, 1.60), 0))
        pieces.append(b((x, y + 0.02, zz + 0.78), (20.9, 0.076, 0.11), 2))
    for side in (-1, 1):
        for i in range(8):
            xx = x + side * (11.8 + i * 2.1)
            zz = -27.5 - i * 3.2
            y = 1.4 + i * 0.42
            pieces.append(b((xx, y * 0.5, zz), (4.6, y, 5.2), 0))
            for j in range(4):
                pieces.append(
                    b((xx - 1.5 + j, y + 0.22, zz + 0.55), (0.15, 0.42, 0.15), 4)
                )
    # Irregular silhouettes behind Zion and the occasional dark, near-water islet.
    for i, side in enumerate((-1, 1, -1, 1)):
        zz = -43.0 - i * 9.0
        xs = np.linspace(-14, 47, 76) + side * 12
        ridge = 1.0 + 6.2 * np.sin(np.linspace(0, np.pi, len(xs))) ** 1.6
        ridge *= 0.72 + 0.28 * np.sin(xs * 0.41 + i) ** 2
        ridge += rng.uniform(-0.43, 0.38, len(xs))
        depth = np.array([0.0, -4.0, -9.0, -17.0])
        points = np.stack(
            np.broadcast_arrays(
                xs[None, :],
                ridge[None, :] * np.array([0.0, 0.69, 1.0, 0.58])[:, None],
                zz + depth[:, None] + xs[None, :] * 0.10 * side,
            ),
            axis=-1,
        )
        pieces.append(kit.sheet(points, 0, facing=(0, 1, 0)))
    for xx, zz, r in [
        (-18, 4, 1.15),
        (14, 3, 0.55),
        (-9, -4, 1.3),
        (27, -9, 2.4),
        (-18, -14, 2.7),
    ]:
        flank = [
            (0.62 * r, 0.008),
            (0.93 * r, 0.10 * r),
            (r, 0.24 * r),
            (0.71 * r, 0.42 * r),
            (0.28 * r, 0.55 * r),
            (0.015, 0.59 * r),
        ]
        pieces.append(
            kit.move(
                kit.lathe(
                    [flank],
                    around=20,
                    mat=0,
                    bump=lambda a, h, rr: (
                        rr
                        * (1.0 + 0.11 * np.sin(a * 3.0 + 2.0) + 0.08 * np.cos(a * 7.0))
                    ),
                ),
                (xx, 0, zz),
            )
        )
    return kit.join(pieces)


def random_ellipse(rng, n, center, radii):
    normal = rng.normal(size=(n, 3))
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    radius = rng.uniform(0.53, 1.0, (n, 1))
    return np.asarray(center) + normal * radius * np.asarray(radii)


def limb(rng, count, a, b, width):
    f = rng.random((count, 1))
    return (
        (1 - f) * np.asarray(a) + f * np.asarray(b) + rng.normal(0, width, (count, 3))
    )


def person(rng, count, role):
    """Seeded samples of a tailored torso, collar, head and articulated limbs."""
    head = random_ellipse(rng, count // 8, (0, 1.45, 0), (0.128, 0.163, 0.125))
    chest = random_ellipse(rng, count // 3, (0, 1.01, 0), (0.275, 0.38, 0.158))
    hem = random_ellipse(rng, count // 9, (0, 0.71, 0), (0.227, 0.183, 0.137))
    data = [(head, 0.57), (chest, 0.07), (hem, 0.09)]
    for side in (-1, 1):
        data.append(
            (
                limb(
                    rng,
                    count // 10,
                    (side * 0.105, 0.75, 0),
                    (side * 0.143, 0.065, 0),
                    0.050,
                ),
                0.12,
            )
        )
        if role == "conductor":
            elbow = (side * 0.46, 1.07, 0.13)
            hand = (side * 0.79, 1.23, 0.18)
        elif role == "brass":
            elbow = (side * 0.235, 0.96, 0.19)
            hand = (side * 0.08, 1.13, 0.30)
        else:
            elbow = (side * 0.257, 0.91, 0.041)
            hand = (side * 0.14, 0.90, 0.20)
        data.extend(
            [
                (limb(rng, count // 18, (side * 0.195, 1.20, 0), elbow, 0.040), 0.11),
                (limb(rng, count // 19, elbow, hand, 0.033), 0.22),
                (random_ellipse(rng, count // 22, hand, (0.048, 0.063, 0.042)), 0.70),
            ]
        )
    if role == "conductor":
        data.append((limb(rng, 95, (0.77, 1.24, 0.18), (0.99, 1.69, 0.23), 0.013), 1.0))
    return data


def zion_points(cfg, rng):
    data = []

    def add(samples, anchor, phase, variation, kind):
        for points, hue in samples:
            repeats = np.broadcast_to(
                [phase, variation, hue, kind], (len(points), 4)
            ).copy()
            repeats[:, 1] = (variation + 0.21 * rng.random(len(points))) % 1.0
            repeats[:, 2] = np.clip(hue + 0.20 * rng.random(len(points)), 0, 1)
            data.append(
                np.column_stack(
                    (points, np.broadcast_to(anchor, points.shape), repeats)
                )
            )

    x = cfg["centre_x"]
    for row, number in enumerate(cfg["choir_count"]):
        for i in range(number):
            xx = x + (i - (number - 1) / 2) * 1.13
            arc = 0.009 * (xx - x) ** 2
            anchor = (xx, 2.11 + row * 0.39, cfg["choir_z"] - row * 1.41 + arc)
            add(
                person(rng, cfg["choir_sparks"], "choir"),
                anchor,
                rng.random(),
                rng.random(),
                0,
            )
    for side in (-1, 1):
        for i in range(7):
            anchor = (
                x + side * (1.4 + (i % 4) * 1.37),
                1.57 + (i // 4) * 0.23,
                -21.5 - (i // 4) * 1.4,
            )
            add(
                person(rng, cfg["brass_sparks"], "brass"),
                anchor,
                rng.random(),
                rng.random(),
                0,
            )
    add(person(rng, 960, "conductor"), (x, 1.59, -18.65), 0, 0.42, 4)
    for i in range(cfg["walkers"]):
        anchor = (rng.uniform(-14.0, 14.0), 0, rng.uniform(-3.6, 3.6))
        add(
            person(rng, cfg["walker_sparks"], "walker"),
            anchor,
            rng.random(),
            rng.random(),
            1,
        )
    points = rng.uniform([-22, 0.18, -53], [33, 15, 6], (3600, 3))
    add([(points, 0.32)], (0, 0, 0), 0, 0.1, 2)
    # Each drifting point carries an independent phase.
    data[-1][:, 6] = rng.random(len(points))
    data[-1][:, 7] = rng.random(len(points))
    points = random_ellipse(rng, 970, (0, 0, 0), (0.71, 0.94, 0.82))
    add([(points, 0.91)], (0, 0, 0), 0, 0.49, 3)
    data[-1][:, 6] = rng.random(len(points))
    return np.vstack(data)


def orchestra(cfg):
    """Three-dimensional bells, tubing, valves and handrails among the sapphire players."""
    items = []
    x0 = cfg["centre_x"]
    for side in (-1, 1):
        for i in range(7):
            x = x0 + side * (1.4 + (i % 4) * 1.37)
            y = 1.57 + (i // 4) * 0.23 + 1.05
            z = -21.5 - (i // 4) * 1.4 + 0.20
            reach = 0.48 + 0.10 * (i % 3)
            bell = kit.lathe(
                [
                    [
                        (0.032, 0),
                        (0.038, 0.20),
                        (0.064, 0.33),
                        (0.125, 0.44),
                        (0.161, 0.495),
                        (0.162, 0.516),
                    ],
                    [(0.161, 0.516), (0.150, 0.515), (0.115, 0.443), (0.078, 0.376)],
                ],
                around=18,
                mat=2,
            )
            vertices, faces = bell
            vertices[:, [1, 2]] = vertices[:, [2, 1]]
            vertices[:, [4, 5]] = vertices[:, [5, 4]]
            vertices[:, :3] += [x, y, z + 0.12]
            items.append((vertices, faces))
            curve = kit.curve(
                [
                    (x, y, z + 0.18),
                    (x - 0.12, y - 0.17, z + 0.16),
                    (x - 0.13, y - 0.17, z + reach * 0.46),
                    (x, y - 0.05, z + reach * 0.54),
                ],
                24,
            )
            items.append(kit.tube(curve, 0.021, 8, 2))
            for j in range(3):
                items.append(
                    kit.box(
                        (x - 0.09 + j * 0.09, y + 0.073, z + 0.18),
                        (0.053, 0.105, 0.07),
                        2,
                    )
                )
    return kit.join(items)


def global_points(cfg, cities, rng):
    count = cfg["city_count"]
    weights = np.sqrt(cities[:, 2])
    hubs = cities[rng.choice(len(cities), count, p=weights / weights.sum())]
    radius = 0.35 + 0.75 * (hubs[:, 2] / 1e6) ** 0.32
    lat = np.radians(hubs[:, 1] + rng.normal(0, 1, count) * radius)
    lon = np.radians(
        hubs[:, 0] + rng.normal(0, 1, count) * radius / np.maximum(0.25, np.cos(lat))
    )
    source = directions(lon, lat)
    size = np.clip(rng.lognormal(-0.41, 0.44, count), 0.24, 2.2)
    result = [
        np.column_stack((source, source, rng.random((count, 2)), size, np.zeros(count)))
    ]
    # Choose well-spaced metropolitan origins so the converging paths form readable bands.
    destination = directions(np.radians(126.98), np.radians(37.56))
    network = []
    march = np.argsort(-cities[:, 2])
    for i in march:
        lon, lat = np.radians(cities[i, :2])
        origin = directions(lon, lat)
        if -0.96 < origin @ destination < 0.92 and all(
            origin @ n < 0.965 for n in network
        ):
            network.append(origin)
        if len(network) == cfg["river_count"]:
            break
    count = cfg["river_points"]
    for origin in network:
        jitter = rng.normal(0, 0.024, (count, 3))
        source = origin + jitter
        source /= np.linalg.norm(source, axis=1, keepdims=True)
        endpoint = np.broadcast_to(destination, (count, 3))
        result.append(
            np.column_stack(
                (
                    source,
                    endpoint,
                    rng.random((count, 2)),
                    rng.uniform(0.55, 1.38, count),
                    np.ones(count),
                )
            )
        )
    return np.vstack(result)


def assembly_points(cfg, rng):
    art = brand.logo_points(n=cfg["actors"], seed=7)
    keep = (art["part"] != brand.PARTS.index("globe")) & (
        art["covered"].max(axis=1) < 0.52
    )
    x, y, z = (art[a][keep] for a in ("x", "y", "z"))
    cx = brand.GC[0] / brand.A_H
    cy = brand.GC[1] / brand.A_H - 0.5
    radius = brand.RD / brand.A_H
    end = np.column_stack(((x - cx) / radius, (y - cy) / radius, z / radius))
    heading = np.arctan2(end[:, 1], end[:, 0]) + rng.normal(0, 0.19, len(end))
    r = rng.uniform(1.15, 3.20, len(end))
    start = np.column_stack(
        (r * np.cos(heading), r * np.sin(heading), rng.uniform(-0.92, 0.18, len(end)))
    )
    info = np.column_stack((art["order"][keep], art["weight"][keep]))
    return np.column_stack((start, end, art["rgb"][keep] ** 2.2, info))


class Scene:
    mirrored = True
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.track = kit.Track(cfg["camera"])
        self.look = kit.Track(cfg["look"])
        self.earth = cfg["earth"]
        self.zion = cfg["zion"]
        self.coda = cfg["coda"]
        self.centre = np.array(self.earth["centre"])
        self.rng = np.random.default_rng(cfg["seed"])
        self.sky = stage.screen(SKY)
        context = stage.ctx
        store = ROOT / "assets" / "earth"
        textures = []
        for filename in ("day_8192.jpg", "night_4096.jpg", "land_4096.png"):
            with Image.open(store / filename) as source:
                tex_image = source.convert("L" if filename.endswith(".png") else "RGB")
                tex_image.thumbnail((4096, 2048), Image.Resampling.LANCZOS)
                tex = context.texture(
                    tex_image.size, len(tex_image.getbands()), tex_image.tobytes()
                )
                tex.build_mipmaps()
                tex.repeat_y = False
                textures.append(tex)
        self.maps = textures
        self.sphere_p = context.program(
            vertex_shader=EARTH_VERTEX, fragment_shader=EARTH_LIGHT
        )
        self.sphere = stage.mesh(self.sphere_p, earth_mesh())
        self.stone_p = context.program(
            vertex_shader=SURFACE_VERTEX, fragment_shader=STONE
        )
        self.terraces = stage.mesh(self.stone_p, architecture(self.zion, self.rng))
        self.brass = stage.mesh(self.stone_p, orchestra(self.zion))
        self.water_p = context.program(
            vertex_shader=SURFACE_VERTEX, fragment_shader=WATER
        )
        self.water = stage.mesh(
            self.water_p,
            kit.quad(
                (-145, 0, 42),
                (155, 0, 42),
                (155, 0, -173),
                (-145, 0, -173),
                facing=(0, 1, 0),
            ),
        )
        self.world_p, self.world_sparks = self.points(
            context,
            EARTH_POINTS,
            global_points(self.earth, np.load(store / "cities.npy"), self.rng),
            "3f 3f 4f",
            ("fromDir", "toDir", "info"),
        )
        self.zion_p, self.zion_sparks = self.points(
            context,
            ZION_POINTS,
            zion_points(self.zion, self.rng),
            "3f 3f 4f",
            ("local", "anchor", "info"),
        )
        self.assembly_p, self.assembly = self.points(
            context,
            ASSEMBLY,
            assembly_points(self.coda, self.rng),
            "3f 3f 3f 2f",
            ("orbit", "destination", "colour", "info"),
        )
        theta = self.rng.uniform(0, 2 * np.pi, 2250)
        phi = self.rng.uniform(0.04, 1.27, len(theta))
        far = directions(theta, phi) * 126.0
        far += [5, 0, -16]
        # Roofline stars are set in deep space and shimmer slowly.
        stars = np.column_stack(
            (
                far,
                np.zeros_like(far),
                self.rng.random((len(far), 3)),
                np.full(len(far), 2.0),
            )
        )
        stars[:, 8] *= 0.36
        self.star_p, self.stars = self.points(
            context, ZION_POINTS, stars, "3f 3f 4f", ("local", "anchor", "info")
        )
        self.setup_words(stage)

    @staticmethod
    def points(context, shader, points, layout, names):
        program = context.program(vertex_shader=shader, fragment_shader=POINT_FRAGMENT)
        buf = context.buffer(np.ascontiguousarray(points, "f4").tobytes())
        return program, context.vertex_array(program, [(buf, layout, *names)])

    def setup_words(self, stage):
        self.letters = L = lettering.Lettering(stage)
        colours = {
            "cream": (1.0, 0.93, 0.80),
            "white": (1.0, 0.98, 0.94),
            "gold": (1.0, 0.76, 0.36),
            "ink": (0.014, 0.029, 0.076),
            "rose": (0.55, 0.038, 0.114),
            "navy": (0.020, 0.080, 0.255),
        }
        full = brand.logo_rgba(height=max(152, int(490 * L.k)), ss=3)
        disk = brand.logo_rgba(
            height=max(152, int(490 * L.k)), parts=("ring", "globe", "grid"), ss=3
        )
        self.full_logo = L.picture(full, 1.0)
        self.disk_logo = L.picture(disk, 1.0)
        self.blocks = {}
        for spec in self.cfg["words"]:
            block = lettering.Block(L, spec, colours, {"emblem": full})
            if "glint" in spec:
                block.spec["_glint"] = colours[spec["glint"]]
            self.blocks[spec["id"]] = block

    def lens(self, t, aspect, jitter):
        tr = self.track
        return kit.Lens(
            tr("pos", t),
            tr("look", t),
            tr("fov", t),
            tr("focus", t),
            tr("blur", t),
            aspect,
            roll=tr("roll", t),
            far=330.0,
            jitter=(0.0, 0.0),
        )

    def lighting(self, t):
        look = self.look
        level, day, dawn, walkers, arrival = (
            look(name, t) for name in ("level", "day", "dawn", "walkers", "arrival")
        )
        chord = self.coda["chord"]
        pastel = kit.smooth(chord, self.coda["day_full"], t)
        pulse = sum(
            0.48 * math.exp(-(((t - cue - 0.14) / 0.84) ** 2))
            for cue in self.zion["climax_cues"]
        )
        pulse += 0.36 * math.exp(-(((t - chord - 0.14) / 0.72) ** 2))
        sunrise = kit.unit([0.70, 0.11 + 0.29 * dawn, -0.88])
        return dict(
            t=t,
            level=level,
            day=day,
            dawn=dawn,
            walkers=walkers,
            arrival=arrival,
            pastel=pastel,
            pulse=pulse,
            sunrise=tuple(sunrise),
        )

    def leader(self, t):
        # One guide at a time, ahead of the procession. It returns to the same sanctuary.
        cue = max(
            (k for k in self.zion["leader_cues"] if k <= t + 7.5),
            default=self.zion["leader_cues"][0],
        )
        u = kit.smooth(cue - 7.5, cue + 11.0, t)
        light = kit.smooth(cue - 7.5, cue - 4.0, t) * (
            1.0 - kit.smooth(cue + 6.0, cue + 11.2, t)
        )
        migration = (
            self.zion["centre_x"] + 4.3 * math.sin(math.pi * u),
            2.5 + u * 3.1 + 1.2 * math.sin(math.pi * u),
            -8.5 - u * 19.0,
        )
        apparition = kit.smooth(
            self.zion["procession"], self.zion["procession"] + 2.4, t
        )
        apparition *= 1.0 - kit.smooth(
            self.zion["procession"] + 7, self.zion["procession"] + 11, t
        )
        if apparition > light:
            return (self.zion["centre_x"], 8.0 - 3.0 * apparition, -15.0), apparition
        return migration, light

    def draw(self, stage, lens, t, mirror):
        context = stage.ctx
        values = self.lighting(t)
        base = kit.lens_values(lens, mirror)
        base.update(values)
        pastel = values["pastel"]
        coda = self.coda
        reflection = (1.0 - kit.smooth(10.0, 14.5, lens.pos[1])) * (
            1.0 - kit.smooth(0.88, 0.998, pastel)
        )
        if mirror < 0 and reflection <= 0.0:
            return
        leader, guide = self.leader(t)
        key = (self.zion["centre_x"], 6.1, self.zion["church_z"] + 4.0)
        base.update(sanctuary=key, beacon=leader, leader=leader)
        choir = kit.smooth(
            self.zion["first_choir"] - 1.0, self.zion["first_choir"] + 3.0, t
        )
        travel = max(0.0, t - self.zion["walk_start"]) + 0.3 * max(
            0.0, t - self.zion["procession"]
        )

        if mirror > 0:
            context.disable(gl.DEPTH_TEST)
            stage.run(self.sky, stage.ms, **base, skyDist=lens.focus)
            context.enable(gl.DEPTH_TEST)

        angle = (
            self.earth["turn"]
            + min(t, self.earth["motion_stop"]) * self.earth["turn_rate"]
        )
        rim = kit.smooth(self.earth["rim_start"], self.earth["rim_peak"], t)
        sun = tuple(kit.unit([1.0 - 0.23 * rim, 0.27, 0.37 + 0.55 * rim]))
        planet = dict(
            base,
            centre=tuple(self.centre),
            spin=(math.cos(angle), math.sin(angle)),
            radius=self.earth["radius"],
            sun=sun,
            dayMap=2,
            nightMap=3,
            landMap=4,
            coda=kit.smooth(coda["chord"], coda["ink_full"], t),
            vanish=kit.smooth(coda["ink_full"] - 0.70, coda["ink_full"], t),
            arrival=kit.smooth(
                self.earth["arrival"] - 16, self.earth["arrival"] + 16, t
            )
            * (0.35 + 0.65 * values["level"]),
        )
        if t < coda["ink_full"] and (mirror > 0 or lens.pos[1] < 6.5):
            for i, tex in enumerate(self.maps, 2):
                tex.use(i)
            kit.put(self.sphere_p, **planet, atmosphere=0)
            self.sphere.render()
        if mirror > 0 or pastel < 0.97:
            kit.put(self.stone_p, **base)
            self.terraces.render()
            if choir > 0.01:
                self.brass.render()
        if mirror > 0:
            if reflection > 0.0:
                stage.mirror_tex.use(1)
            kit.put(
                self.water_p,
                **base,
                reflected=1,
                size=(stage.W, stage.H),
                reflections=reflection,
            )
            self.water.render()

        context.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        context.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        target = context.fbo
        target.depth_mask = False
        height = stage.H if mirror > 0 else stage.H / 2
        px = height / (2 * lens.tan)
        point_scale = (height / 270.0) ** 0.5
        if mirror > 0 and t < coda["ink_full"]:
            shell = dict(planet, radius=self.earth["radius"] * 1.021)
            kit.put(self.sphere_p, **shell, atmosphere=1)
            self.sphere.render()
            kit.put(self.world_p, **planet, px=px)
            self.world_sparks.render(gl.POINTS)
            if pastel < 0.97:
                kit.put(self.star_p, **base, px=px, pointScale=point_scale)
                self.stars.render(gl.POINTS)
        if pastel < 0.97:
            people = dict(
                base,
                arrival=guide,
                choir=choir,
                travel=travel,
                px=px,
                pointScale=point_scale,
            )
            kit.put(self.zion_p, **people)
            self.zion_sparks.render(gl.POINTS)
        if mirror > 0 and coda["chord"] < t < coda["ink_full"]:
            # Match the Earth silhouette at the camera tangent so the ring assembles in place.
            plane, radius, depth = self.logo_plane(lens)
            plane -= lens.f * 0.075
            fade = 1.0 - kit.smooth(coda["ink_start"] + 0.7, coda["ink_full"], t)
            assemble = dict(
                base,
                centre=tuple(plane),
                right=tuple(lens.r),
                toward=tuple(-lens.f),
                scale=radius,
                px=px,
                fade=fade,
                t=t - coda["chord"],
            )
            kit.put(self.assembly_p, **assemble)
            self.assembly.render(gl.POINTS)
        target.depth_mask = True
        context.disable(gl.BLEND)

    def logo_plane(self, lens):
        depth = (self.centre - lens.pos) @ lens.f
        radius = self.earth["radius"]
        offset = radius**2 / depth
        return (
            self.centre - lens.f * offset,
            radius * math.sqrt(1.0 - (radius / depth) ** 2),
            depth - offset,
        )

    def over(self, stage, t):
        L = self.letters
        L.exposure = self.track("exposure", t)
        c = self.coda
        if t > c["ink_start"]:
            lens = self.lens(t, L.aspect, (0, 0))
            plane, radius, depth = self.logo_plane(lens)
            display_radius = 540 * radius / (lens.tan * depth)
            off = plane - lens.pos
            scale = display_radius / radius
            raw_height = display_radius * (brand.A_H / brand.RD) * 1.12
            shift = kit.smooth(c["rise_at"], c["settle"], t)
            box_x = (
                540 * L.aspect
                + (off @ lens.r) * scale
                - brand.GC[0] * display_radius / brand.RD
            )
            box_y = (
                540
                - (off @ lens.u) * scale
                + (brand.GC[1] - brand.A_YC) * display_radius / brand.RD
            )
            end_x, end_y, end_h = c["card_emblem"]
            x = box_x + (end_x - box_x) * shift
            y = box_y + (end_y - box_y) * shift
            h = raw_height + (end_h - raw_height) * shift
            w = h * self.full_logo["w"]
            ink = kit.smooth(c["ink_start"], c["ink_full"], t)
            solid = kit.smooth(c["ink_start"] + 0.90, c["ink_full"], t)
            L.put(self.disk_logo, x - w / 2, y - h / 2, alpha=float(ink), w=w, h=h)
            L.put(self.full_logo, x - w / 2, y - h / 2, alpha=float(solid), w=w, h=h)
        for block in self.blocks.values():
            block.draw(t, self.blocks)

    def grade(self, t):
        x = kit.smooth(self.coda["chord"], self.coda["day_full"], t)
        return {
            "exposure": self.track("exposure", t),
            "vignette": 0.20 - 0.16 * x,
            "peak": (1.0, 0.95 + 0.035 * x, 0.89 + 0.075 * x),
            "glowAmount": 0.072 - 0.038 * x,
        }


if __name__ == "__main__":
    kit.render("s11", Scene)
