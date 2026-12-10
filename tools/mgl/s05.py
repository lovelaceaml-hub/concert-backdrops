"""God Bless You! Two bubbles answer over a field of daisies, then lift the whole meadow."""

import math
from pathlib import Path
import sys

import moderngl as gl
import numpy as np

import kit
import lettering
from stars import NAMES, NINE, rgb

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
from p3d import brand


def ground(x, z):
    return (.37 * np.sin(.13*x + .12*z) + .26 * np.cos(.21*x - .18*z)
            + .14 * np.sin(.39*x + .15*z) + .32 * np.sin(.065*z))


def sphere(rings, sides):
    a = np.linspace(-np.pi / 2, np.pi / 2, rings)
    return kit.lathe([np.stack([np.cos(a), np.sin(a)], axis=1)], sides)


def terrain():
    x, z = np.meshgrid(np.linspace(-290, 290, 261), np.linspace(-450, 32, 241), indexing="ij")
    far = np.clip((-z-108)/170, 0, 1)
    y = ground(x, z) + far**2 * (10 + 6*np.sin(.044*x + .023*z) + 4*np.cos(.085*x - .058*z))
    return kit.sheet(np.stack((x, y, z), axis=-1), facing=(0, 500, 0))


def petal(a, detail):
    u, v = np.meshgrid(np.linspace(0, 1, 7 if detail else 3),
                       np.linspace(-1, 1, 5 if detail else 3), indexing="ij")
    d = .095 + (.242 + .025*np.sin(a*9))*u
    w = .068 * (np.sin(np.pi*(.06 + .88*u))**.76) * v
    y = .832 - .058*u + .057*u**5 - .034*v*v*np.sin(np.pi*u) + .011*np.sin(a*5)*u
    return kit.sheet(np.stack([np.cos(a)*d - np.sin(a)*w, y,
                               np.sin(a)*d + np.cos(a)*w], axis=-1),
                     mat=1, uv=np.stack((u, v*.5+.5), axis=-1), facing=(0, 3, 0))


def leaf(a, y0, length):
    u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 3), indexing="ij")
    span = length*u
    w = .06 * v * np.sin(np.pi*u)**.8
    y = y0 + .115*np.sin(u*1.92) - .17*u**3 - .04*np.abs(v)*np.sin(np.pi*u)
    return kit.sheet(np.stack([.047 + np.cos(a)*span - np.sin(a)*w, y,
                               np.sin(a)*span + np.cos(a)*w], axis=-1),
                     mat=3, uv=np.stack((u, v*.5+.5), axis=-1), facing=(0, 3, 0))


def daisy(detail):
    stalk = np.array([(0,0,0),(.012,.18,0),(.043,.36,.012),
                      (.064,.57,.012),(.037,.74,0),(0,.83,0)])
    parts = [kit.tube(stalk if detail else stalk[[0,2,5]], .014 if detail else .019, 6 if detail else 4)]
    petals = 17 if detail else 8
    parts.extend(petal(n * math.tau / petals, detail) for n in range(petals))
    parts += [kit.lathe([np.array([(.10,.805),(.119,.83),(.103,.873),(.061,.903),(.001,.914)])],
                        16 if detail else 8, mat=2)]
    parts.extend([leaf(1.1,.36,.28), leaf(3.8,.53,.235)] if detail else [leaf(2.2,.46,.22)])
    if detail:
        # The disc is packed with individual raised florets on a golden-angle spiral.
        bud = kit.lathe([np.array([(.004,0),(.009,.009),(.006,.017),(.001,.019)])], 5, mat=2)
        for n in range(58):
            r = .108 * math.sqrt((n + .5)/58)
            a = n * 2.39996323
            parts.append(kit.move(bud, (r*math.cos(a), .905-.058*(r/.11)**2, r*math.sin(a))))
    return kit.join(parts)


def grass():
    parts = []
    for n in range(5):
        a = n * 2.39996323
        u, v = np.meshgrid(np.linspace(0, 1, 4), [-1, 1], indexing="ij")
        d = .06 + (.21+.035*n)*u**1.8
        w = v * .024 * (1-.98*u)
        y = (.29+.055*n)*u - .074*u**3
        parts.append(kit.sheet(np.stack([np.cos(a)*d - np.sin(a)*w, y,
                                         np.sin(a)*d + np.cos(a)*w], axis=-1), mat=4,
                               uv=np.stack((u, v*.5+.5), axis=-1), facing=(0, 2, 0)))
    return kit.join(parts)


AIR = kit.NOISE + """
uniform float time, level, warm, mist, pastel, prism;
uniform vec3 eye, sun, palette[9];
uniform vec2 prismOrigin;
vec3 airLow(){return mix(mix(vec3(.155,.27,.29),vec3(.54,.52,.38),warm),
                         vec3(.84,.65,.60),pastel);}
vec3 airTop(){return mix(mix(vec3(.065,.143,.205),vec3(.115,.29,.44),warm*.9),
                         vec3(.44,.65,.77),pastel);}
vec3 skyColour(vec3 d){
    float h = max(d.y,0.);
    float s = max(dot(d,sun),0.);
    vec3 sky = mix(airLow(),airTop(),smoothstep(0.,.47,h));
    float haze = pow(s,18.)*.095+pow(s,190.)*.24;
    float disc = smoothstep(.99904,.99952,s);
    float az = atan(d.x,-d.z);
    vec2 q = vec2(az*3.6-time*.009,h*7.5);
    float veil = noise2(q*2.7)*.61+noise2(q*6.0+3.1)*.27+noise2(q*14.)*.12;
    float clouds = smoothstep(.42,.70,veil)*smoothstep(.012,.09,h)
                   *(1.-smoothstep(.23,.57,h));
    float lining = smoothstep(.38,.60,veil)*(1.-smoothstep(.60,.73,veil));
    sky = mix(sky,mix(vec3(.36,.45,.48),vec3(.59,.57,.46),warm),clouds*.62);
    sky += vec3(.22,.16,.091)*lining*pow(s,19.)*warm;
    sky += vec3(1.,.69,.39)*(haze*(.25+.6*warm)+disc*(.19+.76*warm))*(1.-.68*pastel);
    float shafts = pow(.5+.5*sin(az*31.+h*3.7+sin(az*57.)),6.);
    sky += vec3(.9,.62,.36)*shafts*prism*.045*pow(s,13.)*(1.-pastel);
    float shade = mix(.30 + .70*smoothstep(-.17,.42,d.x),1.,pastel);
    sky *= level*shade*(1.-.17*clouds);
    return sky;
}
vec3 distanceFog(vec3 col, vec3 p){
    float dist = length(p-eye);
    float low = exp(-max(p.y,0.)*.38);
    float bands = .58+.42*noise2(p.xz*.095+vec2(time*.019,1.2));
    float density = (.0023 + .0045*mist)*dist + .0065*mist*min(dist,60.)*low*bands;
    vec3 d = normalize(p-eye);
    float shade = mix(.40 + .60*smoothstep(-.20,.43,d.x),1.,pastel);
    vec3 veil = mix(airLow(),airTop(),.24+.60*max(d.y,0.)) * level * shade;
    return mix(col,veil,1.-exp(-density));
}
vec3 meadowLight(vec3 p){
    vec3 tint=vec3(0.);
    if(prism<.008 || length(p.xz-prismOrigin)>45.) return tint;
    for(int i=0;i<9;i++){
        float j=float(i);
        vec2 c=prismOrigin+vec2((j-4.)*2.6 + sin(time*.29+j)*1.7, -mod(j*6.3,18.));
        vec2 d=(p.xz-c)*vec2(.60,.25);
        float w=exp(-dot(d,d))*(.55+.45*sin(j*2.+time*.46));
        tint+=palette[i]*w;
    }
    return min(tint,vec3(1.))*prism*.78;
}
"""


SKY = """#version 330
in vec2 uv; out vec4 o;
uniform vec3 fw,rt,up;
uniform float tanfov,aspect,skyDist;
""" + AIR + """
void main(){
    vec2 q=uv*2.-1.;
    vec3 d=normalize(fw+tanfov*(q.x*aspect*rt+q.y*up));
    o=vec4(skyColour(d),skyDist);
}
"""


MEADOW_VERTEX = """#version 330
in vec3 pos,nrm;
in vec2 st;
in float mat;
in vec4 root;
in vec2 seed;
uniform mat4 vp;
uniform float time;
uniform int terrainPass;
out vec3 p,N;
out vec2 uv;
flat out float kind,variant;
void main(){
    p=pos; N=nrm; uv=st; kind=mat; variant=seed.y;
    if(terrainPass==1){kind=5.; variant=0.;}
    else{
        float c=cos(seed.x),s=sin(seed.x);
        mat2 spin=mat2(c,-s,s,c);
        p.xz=spin*p.xz;
        N.xz=spin*N.xz;
        float wind=sin(time*1.16+root.x*.48+root.z*.17)
                   +.32*sin(time*2.15+root.z*.88+seed.x);
        p.xz+=p.y*p.y*vec2(.072,.041)*wind;
        p=p*root.w+root.xyz;
    }
    gl_Position=vp*vec4(p,1.);
}
"""


MEADOW_FRAGMENT = """#version 330
in vec3 p,N;
in vec2 uv;
flat in float kind,variant;
out vec4 o;
uniform vec3 fw;
""" + AIR + """
void main(){
    vec3 n=normalize(N);
    if(n.y<0. && kind>.5 && kind<1.5) n=-n;
    vec3 V=normalize(eye-p);
    float diffuse=max(dot(n,sun),0.);
    float translucency=max(dot(-n,sun),0.);
    float fleck=noise2(p.xz*28.3);
    vec3 albedo=mix(vec3(.036,.085,.018),vec3(.188,.26,.045),variant);
    vec3 sheen=vec3(0.);
    if(kind>.5 && kind<1.5){
        float vein=pow(.5+.5*cos((uv.y-.5)*70.+uv.x*5.),16.);
        float rib=exp(-abs(uv.y-.5)*43.);
        albedo=mix(vec3(.57,.54,.36),vec3(.98,.915,.79),smoothstep(.05,.73,uv.x));
        albedo*=.89+.105*variant+.06*fleck-.056*vein+.053*rib;
        sheen=vec3(.24,.134,.06)*translucency*warm;
    } else if(kind>1.5 && kind<2.5){
        float grain=noise2(p.xz*185.);
        albedo=mix(vec3(.29,.111,.015),vec3(.88,.50,.038),grain*.7+n.y*.25);
        sheen=vec3(.265,.119,.012)*pow(max(dot(n,normalize(V+sun)),0.),12.);
    } else if(kind>4.5){
        float patch=noise2(p.xz*.31), silt=noise2(p.xz*6.6);
        albedo=mix(vec3(.037,.063,.014),vec3(.136,.177,.049),patch*.68+silt*.32);
        albedo*=.77+.32*fleck;
    } else {
        float fibre=pow(.5+.5*cos(uv.y*80.+uv.x*7.),11.);
        albedo*=.9+.15*fleck+.09*fibre;
        sheen=vec3(.094,.13,.028)*translucency*warm;
    }
    float glow=max(dot(n,normalize(V+sun)),0.);
    float fres=pow(max(1.-abs(dot(n,V)),0.),3.);
    vec3 spec=vec3(.34,.28,.16)*pow(glow,35.)*(.18+.50*fres);
    vec3 key=mix(vec3(.44,.51,.50),vec3(1.,.83,.53),warm);
    float cloud=.62+.38*noise2(p.xz*.072+vec2(time*.032,0));
    float shade=mix(.54 + .46*smoothstep(-.11,.47,-V.x),1.,pastel);
    vec3 ambient=mix(vec3(.24,.34,.37),vec3(.39,.47,.39),warm);
    vec3 direct=albedo*(ambient+key*diffuse*(.37+.59*warm)*cloud)+sheen+spec;
    direct=direct*level*shade+albedo*meadowLight(p);
    o=vec4(clamp(distanceFog(direct,p),0.,24.),max(dot(p-eye,fw),.05));      // a blade seen edge-on can give one sample a wild value
}
"""


BUBBLE_VERTEX = """#version 330
in vec3 pos,nrm;
in vec4 bubble;
in vec4 tint;
in vec2 seed;
uniform mat4 vp;
uniform float time;
out vec3 p,N;
flat out vec3 hue,centre;
flat out float alpha,phase,dewdrop;
void main(){
    phase=seed.x; dewdrop=seed.y;
    float wobble=(1.-max(dewdrop,0.))*.041;
    float w=sin(time*1.24+phase)*wobble;
    float stretch=1.+w*sin(pos.y*2.9+pos.x*1.8+time*.8+phase);
    vec3 axis=vec3(1.-w*.7,1.+w,1.-w*.45);
    centre=bubble.xyz;
    p=centre+pos*bubble.w*axis*stretch;
    N=(nrm-wobble*vec3(cos(pos.x*4.+phase+time),0.,sin(pos.z*3.1+time+phase)))/axis;
    alpha=tint.a; hue=tint.rgb;
    gl_Position=vp*vec4(p,1.);
}
"""


BUBBLE_FRAGMENT = """#version 330
in vec3 p,N;
flat in vec3 hue,centre;
flat in float alpha,phase,dewdrop;
out vec4 o;
""" + AIR + """
void main(){
    vec3 n=normalize(N), V=normalize(eye-p);
    float cosine=clamp(dot(n,V),0.,1.);
    if(cosine<=0.) discard;
    vec3 r=reflect(-V,n);
    vec3 env=skyColour(r);
    float meadow=noise2(r.xz*12.+centre.xz*.11);
    vec3 field=mix(vec3(.054,.105,.022),vec3(.24,.34,.10),meadow)*level;
    field+=vec3(.25,.20,.11)*pow(noise2(r.xz*91.+centre.xz),6.)*level;
    env=mix(field,env,smoothstep(-.09,.13,r.y));
    // Interference over a draining film. At glancing angles its reflected sky takes over.
    float flow=noise2(n.xy*2.6+vec2(phase*.59,time*.06));
    float thickness=226.+185.*(1.-n.y)*.5+121.*flow+17.*sin(n.x*13.+n.y*12.+time*.54+phase);
    float path=2.72*thickness*sqrt(.45+.55*cosine*cosine);
    vec3 fringe=.5-.5*cos(6.283185*(path/vec3(652.,536.,459.)+.07));
    float droplet=max(dewdrop,0.);
    float gathering=max(-dewdrop,0.);
    fringe=mix(fringe,vec3(.91,.94,1.),droplet*.9);
    float fres=pow(1.-cosine,3.);
    float rimAt=(cosine-.205)/.20;
    float rim=exp(-rimAt*rimAt);
    float sunGlint=pow(max(dot(r,sun),0.),85.)*.98+pow(max(dot(r,sun),0.),320.)*.77;
    float lower=pow(max(dot(r,normalize(vec3(-.38,.34,.65))),0.),21.)*.28;
    vec3 iridescence=mix(fringe,hue,.28+.24*prism);
    vec3 layer=mix(env*.52,env*.52+iridescence*(.24+.44*warm),1.-droplet*.55);
    vec3 spectral=mix(iridescence,hue,.45);
    layer+=spectral*rim*(.62+.39*prism)*level;
    layer=mix(layer, spectral*.63 + env*.24, rim*.48*prism);
    layer+=vec3(1.,.79,.48)*sunGlint*(.27+.92*warm)*level+vec3(.59,.76,1.)*lower*level;
    float a=(.055+.52*fres+.44*rim+.23*sunGlint+.15*lower)*alpha;
    a=min(a,.88);
    vec3 transmitted=mix(layer,distanceFog(layer,p),.47);
    // In the emblem, the aligned films take the ink of the logo while keeping a lit curved rim.
    transmitted=mix(transmitted,hue*(.57+.38*rim)+env*.15,gathering*.84);
    a=mix(a,alpha*(.68+.27*rim),gathering);
    o=vec4(transmitted*a,a);
}
"""


class Instanced:
    """A fixed geometry mesh with one writable stream of visible instances."""

    def __init__(self, ctx, program, mesh, capacity, form, names):
        vertices, faces = mesh
        base = ctx.buffer(np.ascontiguousarray(vertices, "f4").tobytes())
        self.stream = ctx.buffer(reserve=capacity*4*sum(int(x[0]) for x in form.split()), dynamic=True)
        self.vao = ctx.vertex_array(
            program, [(base, "3f 3f 2f 1f", "pos", "nrm", "st", "mat"),
                      (self.stream, form + "/i", *names)],
            index_buffer=ctx.buffer(np.ascontiguousarray(faces, "i4").tobytes()), skip_errors=True)

    def draw(self, instances):
        if len(instances):
            self.stream.write(np.ascontiguousarray(instances, "f4").tobytes())
            self.vao.render(instances=len(instances))


class Scene:
    blur_spin = 2.32

    def __init__(self, stage, cfg):
        self.cfg = cfg
        self.path, self.look = kit.Track(cfg["camera"]), kit.Track(cfg["look"])
        self.sky = stage.screen(SKY)
        ctx = stage.ctx
        self.plants = ctx.program(vertex_shader=MEADOW_VERTEX, fragment_shader=MEADOW_FRAGMENT)
        self.film = ctx.program(vertex_shader=BUBBLE_VERTEX, fragment_shader=BUBBLE_FRAGMENT)
        self.land = stage.mesh(self.plants, terrain())
        self.palette = np.array([rgb(c) for c in NINE], "f4") * .88 + .12
        self.setup_field(ctx)
        self.setup_words(stage)

    def setup_field(self, ctx):
        cfg = self.cfg["field"]
        rng = np.random.default_rng(cfg["seed"])

        def scatter(count, extent, scale):
            # Bias density toward the travel corridor. Leave more room between flowers on its floor.
            x = np.clip(rng.normal(0, extent/2.2, count), -extent, extent)
            z = rng.uniform(-156, 12, count)
            centre = 1.8*np.sin(z*.24)+.7*np.sin(z*.58)
            offset = x-centre
            corridor = np.abs(offset) < .84
            x[corridor] += np.sign(offset[corridor])*rng.uniform(.03,1.12,corridor.sum())
            y = ground(x, z)
            y += np.clip((-z-108)/170, 0, 1)**2 * (10 + 6*np.sin(.044*x+.023*z)
                                                    + 4*np.cos(.085*x-.058*z))
            sizes = rng.uniform(*scale, count)
            return np.column_stack([x, y, z, sizes, rng.uniform(0, math.tau, count), rng.random(count)])

        flowers = scatter(cfg["flowers"], 64, (.48,1.35))
        # A nearer irregular strip of taller blooms gives the lens useful foreground parallax.
        edge = scatter(850, 15, (.61,1.58))
        near_blooms = np.array([(1.82,0,5.0,1.94,.8,.67),(2.37,0,4.14,1.62,2.1,.39),
                                (2.21,0,4.77,1.37,.08,.81),(3.02,0,4.7,1.80,2.4,.48)])
        near_blooms[:,1] = ground(near_blooms[:,0],near_blooms[:,2])
        joined = np.concatenate((flowers, edge))
        # Early in the tracking shot the tall stalks are at lens height. Exclude only that swept path.
        low_path = np.array([self.path("pos", t) for t in np.linspace(0, 35, 60)])
        gap = joined[:, None, [0, 2]] - low_path[None, :, [0, 2]]
        close = (gap[:, :, 0]/1.65)**2 + (gap[:, :, 1]/2.10)**2
        tops = (joined[:, 1] + joined[:, 3]*.93)[:, None]
        bad = ((close < 1.) & (tops > low_path[None, :, 1]-.59)).any(axis=1)
        self.flowers = np.concatenate((joined[~bad], near_blooms))
        self.grasses = scatter(cfg["grasses"], 61, (.55,1.86))
        self.flower_hi = Instanced(ctx, self.plants, daisy(True), 420, "4f 2f", ("root", "seed"))
        self.flower_lo = Instanced(ctx, self.plants, daisy(False), len(self.flowers), "4f 2f", ("root", "seed"))
        self.blades = Instanced(ctx, self.plants, grass(), len(self.grasses), "4f 2f", ("root", "seed"))
        self.heroes = np.asarray(self.cfg["heroes"])
        self.hero_phase = rng.uniform(0, math.tau, len(self.heroes))

        count = cfg["bubbles"]
        z = rng.uniform(-136, -8, count)
        base_x = rng.uniform(-34, 37, count)
        x = base_x + np.where(z > -67, 9., 1.5)
        y = rng.uniform(.25, 12.8, count)
        radius = .092 + 1.22 * rng.random(count)**2.5
        self.flock = np.column_stack((x,y,z,radius))
        self.flock_phase = rng.uniform(0, math.tau, count)
        self.flock_order = rng.random(count)
        self.flock_hue = rng.integers(0, 9, count)

        dew = self.grasses[rng.choice(len(self.grasses), cfg["dew"], replace=False)].copy()
        dew[:, 1] += dew[:, 3]*rng.uniform(.26,.39,len(dew))
        self.dew = np.column_stack((dew[:, :3], rng.uniform(.012,.045,len(dew)),
                                   np.tile([.78,.89,1.,.56],(len(dew),1)), dew[:, 4], np.ones(len(dew))))

        sh = self.cfg["shapes"]
        # Pair nearby meadow bubbles with nearby pieces of the two hearts and globe.
        n = sh["count"]
        pts = brand.logo_points(n=8000, seed=7)
        pick = rng.choice(len(pts["x"]), n, replace=False, p=pts["weight"]/pts["weight"].sum())
        target = np.column_stack((pts["x"][pick],pts["y"][pick],rng.normal(0,.012,n))) * sh["height"]
        a = rng.uniform(0,math.tau,n)
        r = rng.uniform(.22,1,n)**.55
        start = np.column_stack((np.cos(a)*r*20, np.sin(a)*r*8.2, rng.uniform(-18,10,n)))
        start = start[np.argsort(start[:,0])]
        pairs = np.argsort(target[:,0])
        col = np.asarray(pts["rgb"], float)[pick][pairs]
        if col.max() > 1.5:
            col /= 255
        self.mark_from = start + sh["centre"]
        self.mark_to = target[pairs] + sh["centre"]
        self.mark_col = col**2.2
        self.mark_seed = rng.random((n,3))
        capacity = count + n + len(self.heroes) + len(self.dew)
        self.bubbles = Instanced(ctx, self.film, sphere(15, 28), capacity, "4f 4f 2f", ("bubble", "tint", "seed"))

    def setup_words(self, stage):
        self.letters = typography = lettering.Lettering(stage)
        colours = {"cream": (1., .93, .80), "white": (1., .98, .94),
                   "gold": (1., .76, .36), "ink": (.024, .043, .086)}
        for i, name in enumerate(NAMES):
            c = rgb("#6F8CFF" if i == 8 else NINE[i])
            colours[name.lower()] = tuple(.78*c/c.max() + .12)
        logo = brand.logo_rgba(height=max(80, int(520*typography.k)))
        self.blocks = {}
        for spec in self.cfg["words"]:
            block = lettering.Block(typography, spec, colours, {"emblem": logo})
            if "glint" in spec:
                block.spec["_glint"] = colours[spec["glint"]]
            self.blocks[spec["id"]] = block
        self.emblem = typography.picture(logo, 1.)
        self.accents = [typography.word(word, "serif-italic", 60)[0] for word in
                        ("Merci", "Danke", "Gracias", "Grazie", "Obrigado")]

    def values(self, t, lens):
        L = self.look
        warmth = L("warm", t)
        az = .30 - .24*L("prism",t)
        el = .16 + .07*warmth
        sun = (math.sin(az)*math.cos(el), math.sin(el), -math.cos(az)*math.cos(el))
        return dict(kit.lens_values(lens), time=t, level=L("level",t), warm=warmth, sun=sun,
                    mist=L("mist",t), pastel=L("pastel",t), prism=L("prism",t),
                    palette=self.palette, skyDist=lens.focus,
                    prismOrigin=(2.4, float(np.interp(t,[40,51,72,110,120,139,146],
                                                        [-10,-20,-33,-44,-53,-62,-73]))))

    def lens(self, t, aspect, jitter):
        return kit.lens_at(self.path, t, aspect, (0, 0))

    def answer(self, t):
        spec = self.heroes
        born, end = spec[:,0],spec[:,1]
        age = np.maximum(t-born,0)
        phase = self.hero_phase
        centre = spec[:,2:5].copy()
        centre[:,0] += .49*np.sin(age*.27+phase) + .033*age
        centre[:,1] += .263*age + .05*np.sin(age*1.12+phase)
        centre[:,2] -= .145*age
        fade = kit.smooth(0,2.5,age)*(1-kit.smooth(0,3.3,t-end+3.3))
        # One bubble brightens in answer to the next one's first movement, without a flash.
        reply_age = age - np.r_[born[1:]-born[:-1],10]
        wave = np.exp(-((reply_age - .98)/2.55)**2)
        hue = self.palette[spec[:,6].astype(int)]*(1+.21*wave[:,None])
        size = spec[:,5]*(.72+.28*kit.smooth(0,2.6,age))
        return np.column_stack([centre, size, hue, fade, phase, np.zeros(len(phase))])

    def bubble_field(self, lens, t):
        crowd = self.look("crowd", t)
        sh = self.cfg["shapes"]
        phase = self.flock_phase
        field = self.flock.copy()
        # Staggered rises run front to back in waves. Deep bubbles travel more slowly.
        lift = kit.smooth(0., 1., np.clip((crowd-self.flock_order)*2.4, 0, 1))
        field[:,0] += (.36+lift*.35)*np.sin(phase+t*.39)
        field[:,1] += 1.34*np.sin(phase+t*.18) + 6.7*lift
        field[:,2] -= 2.1*lift + .55*np.sin(phase+t*.21)
        field[:,1] = np.maximum(field[:,1], ground(field[:,0],field[:,2])+.24)
        depth = (field[:,:3]-lens.pos) @ lens.f
        hide_near = kit.smooth(5,11,depth)
        dissolve = 1-kit.smooth(sh["gather_at"],sh["gather_at"]+sh["gather_takes"]-1,t)
        alpha = (dissolve*.83 + (1-dissolve)*.32)*lift*hide_near
        count = len(field)
        parts = [np.column_stack((field,self.palette[self.flock_hue],alpha,phase,np.zeros(count))), self.answer(t)]
        if t >= sh["gather_at"]-3.7:
            phase = self.mark_seed[:,0]
            elapsed = t - sh["gather_at"] - phase*1.8
            form = kit.smooth(0,sh["gather_takes"]-1.8,elapsed)
            starts = self.mark_from.copy()
            starts[:,0] += np.sin(phase*math.tau+t*.7)*.48
            starts[:,1] += np.sin(phase*17+t*.42)*.65
            pos = starts+(self.mark_to-starts)*form[:,None]
            pos[:,1] += np.sin(form*np.pi)*self.mark_seed[:,2]*1.9
            r = (.085+.44*self.mark_seed[:,1])*(1-form)+(.061+.063*self.mark_seed[:,1])*form
            show = kit.smooth(-3.7,-.3,elapsed)*(1-kit.smooth(sh["mark_at"]+.6,sh["mark_at"]+sh["mark_takes"]+.75,t))
            col = (1-form[:,None])*self.palette[np.arange(len(r))%9]+form[:,None]*self.mark_col
            parts.append(np.column_stack((pos,r,col,show,phase*math.tau,-form)))
        if t < 43:
            dew = self.dew.copy()
            dew[:,7] *= 1-kit.smooth(36,43,t)
            parts.append(dew)
        data = np.concatenate(parts)
        rel = data[:,:3]-lens.pos
        d = rel @ lens.f
        mask = ((data[:,7] > .002) & (d > 2.5)
                & (np.abs(rel @ lens.r) < d*lens.tan*lens.aspect + data[:,3]*1.2)
                & (np.abs(rel @ lens.u) < d*lens.tan + data[:,3]*1.2))
        return data[mask][np.argsort(-d[mask])]

    def plants_in_view(self, plants, lens, reach):
        rel = plants[:,:3]-lens.pos
        depth = rel @ lens.f
        width = lens.tan*lens.aspect*np.maximum(depth,0)
        mask = (depth>-1.7)&(depth<reach)&(np.abs(rel @ lens.r)<width+3.2)
        return plants[mask], depth[mask]

    def draw(self, stage, lens, t, mirror):
        ctx = stage.ctx
        values = self.values(t,lens)
        ctx.disable(gl.DEPTH_TEST)
        stage.run(self.sky, stage.ms, **values)
        ctx.enable(gl.DEPTH_TEST)
        kit.put(self.plants, **values, terrainPass=1)
        self.land.render()
        kit.put(self.plants, terrainPass=0)
        flowers, depth = self.plants_in_view(self.flowers,lens,142)
        # Choose stable world-space detail bands. Both meshes share the same silhouette.
        near = np.flatnonzero(depth < 18)
        near = near[np.argsort(depth[near])[:420]]
        detailed = np.zeros(len(flowers),dtype=bool)
        detailed[near] = True
        self.flower_lo.draw(flowers[~detailed])
        self.flower_hi.draw(flowers[detailed])
        self.blades.draw(self.plants_in_view(self.grasses,lens,82)[0])

        kit.put(self.film, **values)
        bubbles = self.bubble_field(lens,t)
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        stage.ms.depth_mask = False
        self.bubbles.draw(bubbles)
        stage.ms.depth_mask = True
        ctx.disable(gl.BLEND)

    @staticmethod
    def screen_position(lens, centre):
        rel = np.asarray(centre)-lens.pos
        z = rel @ lens.f
        unit = 540/(max(.1,z)*lens.tan)
        return (540*lens.aspect+unit*(rel @ lens.r), 540-unit*(rel @ lens.u), unit, z)

    def over(self, stage, t):
        L = self.letters
        L.exposure = self.path("exposure",t)
        lens = self.lens(t,L.aspect,(0,0))
        sh = self.cfg["shapes"]
        fade = kit.smooth(sh["mark_at"],sh["mark_at"]+sh["mark_takes"],t)
        if fade > 0:
            x,y,scale,_ = self.screen_position(lens,sh["centre"])
            h = scale*sh["height"]
            k = kit.smooth(sh["card_at"],sh["card_at"]+sh["card_takes"],t)
            cx,cy,ch = sh["card"]
            x,y,h = (1-k)*x+k*cx, (1-k)*y+k*cy, (1-k)*h+k*ch
            w = h*self.emblem["w"]
            L.put(self.emblem,x-w/2,y-h/2,alpha=float(fade),w=w,h=h)
        for spec, piece in zip(self.cfg["accents"],self.accents):
            i,start,end = spec
            if start < t < end:
                b = self.answer(t)[i]
                x,y,scale,z = self.screen_position(lens,b[:3])
                if z > 5:
                    w = min(piece["w"],scale*b[3]*2.12)
                    h = w*piece["h"]/piece["w"]
                    fade = kit.smooth(start,start+1.5,t)*(1-kit.smooth(end-1.4,end,t))*b[7]
                    L.put(piece,x-w/2,y-h/2,colour=(.94,.85,.72),alpha=float(fade*.72),w=w,h=h)
        for block in self.blocks.values():
            block.draw(t,self.blocks)

    def grade(self, t):
        return {"exposure": self.path("exposure",t)}


if __name__ == "__main__":
    kit.render("s05", Scene)
