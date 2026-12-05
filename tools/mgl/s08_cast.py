"""The six terrace performers, their blocking and their contact-driven animation."""
import math
from pathlib import Path

import moderngl as gl
import numpy as np

import kit

CLOTH, TRIM, SKIN, LIP, HAIR, EYE, IRIS, BOOT, BRASS, EMBER = range(10)
TORSO, HEAD, ARM_L, FORE_L, HAND_L, ARM_R, FORE_R, HAND_R, LEG_L, SHIN_L, FOOT_L, LEG_R, SHIN_R, FOOT_R, PROP = range(15)

VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[15];
uniform float reflecting,plane;
out vec3 p,n,bound; out vec2 uv; out float d;
flat out int m,boneNumber;
void main(){
    boneNumber=int(mat/16.); mat4 bone=bones[boneNumber];
    m=int(mod(mat,16.));
    p=(bone*vec4(pos,1.)).xyz;
    n=normalize(mat3(bone)*nrm);
    vec3 q=p;
    if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
    d=max(gl_Position.w,.05);
    uv=st; bound=pos;
}
"""

FRAG = """#version 330
in vec3 p,n,bound; in vec2 uv; in float d; flat in int m,boneNumber;
out vec4 pixel;
uniform vec3 eye, cloth, skin, trim, hair, key;
uniform vec4 practical;
uniform sampler2D behind;
uniform float reflecting,plane,level,spotlight;
void main(){
    if(reflecting>.5 && p.y<plane+.025) discard;
    vec3 normal=normalize(n), view=normalize(eye-p);
    vec3 warm=vec3(1.,.67,.39);
    vec3 toKey=normalize(key-p);
    vec3 toRim=normalize(vec3(.45,.62,-.62));
    vec3 q=practical.xyz-p;
    float diffuse=max(dot(normal,toKey),0.);
    float rim=pow(max(dot(normal,toRim),0.),2.);
    float bounce=max(dot(normal,q*inversesqrt(max(dot(q,q),1e-8))),0.);
    float l=practical.w*(.22+.78*bounce)/(1.+2.9*dot(q,q));
    float spec=pow(max(dot(normal,normalize(view+toKey+vec3(0,0,.0001))),0.),22.);
    float fine=1.-smoothstep(.07,.21,max(fwidth(uv.x*172.),fwidth(uv.y*180.)));
    float warp=1.+.09*fine*sin(uv.x*1080.)*sin(uv.y*1120.);
    float seam=1.+.05*sin(uv.x*61.+1.7*sin(uv.y*21.));
    vec3 base=cloth; float s=.035;
    if(m==0) base=cloth*warp*seam;
    else if(m==1){
        float stitch=1.-smoothstep(.27,.49,abs(fract(uv.x*43.+uv.y*6.)-.5));
        base=mix(trim*.49,trim,stitch); s=.23;
    }else if(m==2){ base=skin*.61; s=.095; }
    else if(m==3){ base=skin*vec3(.72,.41,.40); s=.08; }
    else if(m==4){ base=hair*(.86+.14*sin(uv.x*266.)); s=.12; }
    else if(m==5){ base=vec3(.37,.35,.30); s=.07; }
    else if(m==6){ base=hair*.43+vec3(.012,.011,.016); s=.22; }
    else if(m==7){ base=cloth*.31+vec3(.021,.012,.008); s=.08; }
    else if(m==8){ base=trim*.90; s=.55; }
    else { pixel=vec4(vec3(1.45,.67,.17)*(.66+.42*practical.w),d); return; }
    // Fine gold leaf catches the outer turn of the form. Its surface grains
    // live in bone-local coordinates and follow the hand through contact.
    float grazing=1.-clamp(abs(dot(normal,view)),0.,1.);
    float edge=pow(grazing,2.85);
    float turn=.51+.49*max(dot(normal,toRim),0.);
    vec3 cell=bound*112.;
    vec3 id=floor(cell);
    vec3 seed=fract(id*.1031);
    seed+=dot(seed,seed.yzx+33.33);
    float mote=fract((seed.x+seed.y)*seed.z);
    float radius=length(fract(cell)-.5);
    float aa=max(.04,length(fwidth(cell))*.38);
    float fleck=smoothstep(.68,.92,mote)*(1.-smoothstep(.18-aa,.18+aa,radius));
    vec3 gold=mix(vec3(1.57,.56,.11),vec3(1.85,1.19,.57),.35+.5*diffuse);
    float textile=m==0?.20:(m==1?.75:.37);
    float chasing=0.;
    if(m==0){
        float braid=uv.x*19.+.85*sin(uv.y*11.);
        float line=abs(fract(braid)-.5);
        chasing=(1.-smoothstep(.012,.013+max(.02,fwidth(braid)),line))*pow(grazing,1.1);
    }
    vec3 lit=base*(vec3(.026,.027,.083)+warm*diffuse*.10+warm*l*.19)
             +gold*(edge*turn*.83+(.23+1.41*grazing)*fleck*textile+.31*chasing)
             +vec3(.30,.24,.53)*rim*.07+warm*spec*s*.34;
    if(m==1||m==8) lit+=gold*(.009+.042*diffuse+.07*grazing);
    // The garden behind each body is resolved from the same camera, on this exact
    // frame, before the cast is drawn. The interior transmits its columns and
    // moving water; a dense contour and the vessel itself continue to catch light.
    if(boneNumber!=14){
        vec3 setLight=texelFetch(behind,ivec2(gl_FragCoord.xy),0).rgb;
        float fabric=m==8 ? .30 : .93;
        float shoulder=float(boneNumber==0 || boneNumber==2 || boneNumber==5);
        float coverage=clamp(1.-fabric*(1.-(.28+.12*shoulder)*edge)+.06*fleck,.04,.86);
        lit=lit*(.78+.22*coverage)*spotlight+setLight*mix(vec3(1.),vec3(.83,.82,.92),spotlight)*(1.-coverage*spotlight);
    }else{
        lit*=spotlight;
    }
    lit=mix(lit,vec3(.014,.014,.055),1.-exp(-.016*d));
    if(any(isnan(lit))||any(isinf(lit))) discard;
    pixel=vec4(clamp(lit,0.,24.),d);
}
"""


def xyz(x, y, z):
    return np.array((x, y, z), dtype=float)


def tint(hexcode):
    return tuple((int(hexcode[i:i + 2], 16) / 255.) ** 2.2 for i in (0, 2, 4))


def part(mesh, bone):
    verts, faces = mesh
    verts = verts.copy()
    verts[:, 8] += 16 * bone
    return verts, faces


def oval(centre, radii, material, around=24):
    e = np.linspace(-math.pi / 2 + .002, math.pi / 2 - .002, 17)
    mesh = kit.lathe([np.c_[np.cos(e), np.sin(e)]], around=around, mat=material)
    v, f = mesh
    v[:, :3] = v[:, :3] * radii + centre
    v[:, 3:6] /= radii
    v[:, 3:6] /= np.maximum(np.linalg.norm(v[:, 3:6], axis=1, keepdims=True), 1.e-9)
    return v, f


def tailored(profile, ratio, material, folds=0., around=42):
    bump = lambda a, y, r: r * (1 + folds * np.cos(11 * a + .64 * np.sin(y * 14.)))
    v, f = kit.lathe([profile], around=around, mat=material, bump=bump)
    v[:, 2] *= ratio
    v[:, 5] /= ratio
    v[:, 3:6] /= np.maximum(np.linalg.norm(v[:, 3:6], axis=1, keepdims=True), 1.e-9)
    return v, f


def seam(points, radius, material=TRIM):
    return kit.tube(np.asarray(points), radius, sides=7, mat=material)


def portrait(style):
    filename = Path(__file__).with_name("assets") / "s08" / "portrait.npz"
    with np.load(filename) as data:
        head = data["vertices"].copy()
        triangles = data["faces"]
    width = (.982,1.026,.963)[style]
    head[:,0] *= width
    head[:,3] /= width
    head[:,3:6] /= np.maximum(np.linalg.norm(head[:,3:6],axis=1,keepdims=True),1.e-8)
    parts = [(head,triangles)]
    for sign in (-1,1):
        x = sign*.0323*width
        parts.extend([oval((x,.0014,.0785),(.0052,.0053,.0026),IRIS,15),
                      seam([(x-sign*.017,.033,.086),(x,.040,.088),
                            (x+sign*.019,.033,.078)],.00205,HAIR)])
    a = np.linspace(0, math.tau, 57)
    u = np.linspace(.002, 1., 24)[:, None]
    front = np.clip(np.sin(a), 0, 1)
    end = 2.36 - 1.03 * front + .14 * np.cos(a * 3. + style)
    theta = u * end
    swell = 1 + .025 * np.sin(a * 23. + u * 8.)
    scalp = np.stack([np.sin(theta)*np.cos(a)*.104*swell,
                      .051+np.cos(theta)*.101,
                      np.sin(theta)*np.sin(a)*.111*swell+.002], -1)
    parts.append(kit.sheet(scalp, HAIR))
    v, _ = parts[-1]
    away = v[:, :3] - [0,.056,-.016]
    v[:, 3:6] *= np.where(np.einsum("ij,ij->i", away, v[:, 3:6]) >= 0, 1, -1)[:, None]
    if style == 1:
        parts.append(oval((.013,.112,-.074),(.064,.052,.063),HAIR))
    elif style == 2:
        parts.append(oval((-.023,-.005,-.094),(.078,.094,.051),HAIR))
        parts.append(oval((-.027,-.088,-.095),(.068,.058,.045),HAIR))
    return part(kit.join(parts), HEAD)


def costumesh(style):
    tunic = tailored([(.239,-.43),(.245,-.408),(.202,-.245),(.176,-.106),(.171,.029),
                      (.17,.095),(.188,.22),(.203,.359),(.186,.442),(.104,.469),(.060,.478)],
                     .67, CLOTH, .052, 58)
    hem = tailored([(.240,-.436),(.249,-.423),(.248,-.407),(.241,-.399)], .678, TRIM, .053, 58)
    waist = tailored([(.174,.010),(.180,.021),(.179,.073),(.175,.082)], .696, TRIM, .024)
    collar = tailored([(.079,.414),(.078,.452),(.065,.489),(.044,.497)], .86, TRIM)
    stitching = seam([(-.052,.463,.066),(-.036,.390,.127),(-.014,.275,.145),
                      (.006,.169,.129),(.021,.097,.117)], .009)
    fastener = oval((.006,.249,.136),(.022,.024,.010),BRASS)
    garment = [tunic,hem,waist,collar,stitching,fastener]
    if style != 0:
        # A wrapped mantle drapes over one shoulder. The cut and seams break the symmetry.
        a = np.linspace(0, math.tau, 48)
        h = np.linspace(0, 1, 21)[:,None]
        side = (-1 if style==1 else 1)*np.cos(a)
        high = .415 + .052*np.cos(a+.42)
        low = -.11 + .33*np.clip(side*.90 + .31,0,1)
        y = high[None,:]*(1-h)+low[None,:]*h
        r = .189+.014*np.sin(h*math.pi)+.008*np.cos(13*a[None,:]+h*4)
        sh = np.stack([r*np.cos(a)[None,:],y,r*np.sin(a)[None,:]*.74],-1)
        layer = kit.sheet(sh, CLOTH)
        v,_ = layer
        normal = v[:,[0,2]]
        v[:,3:6] *= np.where(np.einsum("ij,ij->i",normal,v[:,[3,5]]) >= 0,1,-1)[:,None]
        garment.extend([layer,seam(sh[-1],.0054),oval((.043,.348,.147),(.024,.025,.012),BRASS)])
    parts = [part(kit.join(garment), TORSO), portrait(style)]
    for upper, lower, hand, thigh, shin, foot, sign in (
        (ARM_L,FORE_L,HAND_L,LEG_L,SHIN_L,FOOT_L,-1), (ARM_R,FORE_R,HAND_R,LEG_R,SHIN_R,FOOT_R,1)
    ):
        sleeve = tailored([(.059,-.045),(.075,.005),(.078,.080),(.066,.18),(.053,.288),(.050,.324)],
                          .94,CLOTH,.038,26)
        elbow = tailored([(.050,-.039),(.061,.015),(.055,.083),(.045,.167),(.038,.233),(.032,.260)],
                         .91,CLOTH,.033,23)
        cuff = tailored([(.041,.205),(.044,.213),(.042,.250),(.038,.256)], .91, TRIM,.02,22)
        fingers = [oval((0,.046,.004),(.045,.057,.020),SKIN,18),
                   oval((sign*.038,.046,.019),(.014,.035,.014),SKIN,14)]
        for k, length in enumerate((.021,.027,.026,.019)):
            fingers.append(oval((-.029+k*.018,.089+length*.44,.011),(.009,length,.010),SKIN,13))
        trousers = tailored([(.078,-.060),(.096,.020),(.089,.155),(.064,.309),(.051,.396),(.039,.427)],
                             .90,CLOTH,.016,23)
        bootleg = tailored([(.050,-.040),(.053,.030),(.048,.17),(.036,.316),(.036,.386)],
                            .91,BOOT,.01,22)
        shoe = oval((0,-.045,.062),(.050,.052,.128),BOOT,23)
        sole = oval((0,-.078,.065),(.054,.017,.130),BOOT,22)
        parts.extend([part(sleeve,upper),part(kit.join([elbow,cuff]),lower),part(kit.join(fingers),hand),
                      part(trousers,thigh),part(bootleg,shin),part(kit.join([shoe,sole]),foot)])
    return kit.join(parts)


def vessel():
    body = tailored([(.063,-.09),(.091,-.074),(.102,-.034),(.133,.033),(.145,.052),(.135,.058),(.122,.042)],
                    1.,BRASS, .015)
    inner = tailored([(.011,-.012),(.058,-.005),(.103,.027),(.133,.049)], 1.,EMBER)
    rim = tailored([(.142,.038),(.148,.045),(.148,.058),(.139,.062)], 1.,TRIM)
    return part(kit.join([body,inner,rim]), PROP)


def rotation(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array(((c,0,s),(0,1,0),(-s,0,c)))


def tilt(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array(((1,0,0),(0,c,-s),(0,s,c)))


def matrix(origin, axes=None):
    m = np.eye(4)
    m[:3,3] = origin
    if axes is not None:
        m[:3,:3] = axes
    return m


def aim(a, b, reference):
    y = kit.unit(b-a)
    x = kit.unit(np.cross(y, reference))
    return matrix(a, np.stack([x,y,np.cross(x,y)],axis=1))


def hinge(start, end, pole, a, b):
    reach = np.linalg.norm(end-start)
    forward = (end-start)/max(reach,1.e-8)
    length = np.clip(reach, abs(a-b)+.002, a+b-.002)
    end = start + length*forward
    along = (a*a-b*b+length*length)/(2*length)
    bend = kit.unit(pole - forward*(pole@forward))
    return start + forward*along + bend*math.sqrt(max(0.,a*a-along*along)), end


def track(t, keys):
    """Interpolate deliberately timed poses without stepping or cycling the action."""
    for (a,v), (b,w) in zip(keys,keys[1:]):
        if t < b:
            u = float(kit.smooth(a,b,t))
            return (1-u)*np.asarray(v) + u*np.asarray(w)
    return np.asarray(keys[-1][1])


class Couple:
    """Coordinates on a stone landing, with separately posed giver and recipient."""

    def __init__(self, action, centre, yaw, cue):
        self.action = action
        self.origin = np.array(centre)
        self.axes = rotation(math.radians(yaw))
        self.cue = cue

    def prop(self, t):
        u = t - self.cue
        p = track(u, [(0,(-.325,1.12,.10)),(1.15,(-.30,1.14,.10)),(2.8,(-.055,1.18,.13)),
                      (3.45,(.055,1.18,.14)),(4.55,(.297,1.10,.135)),(7,(.30,1.10,.14)),(11.70,(.30,1.10,.14)),
                      (13.35,(.17,1.28,.22)),(14.24,(.16,1.28,.21)),(16.08,(.30,1.10,.14))])
        return self.origin + self.axes@p

    def actor(self, t, index):
        u = t-self.cue
        sign = -1 if index == 0 else 1
        yaw = math.radians(-sign*64)
        lean, nod = 0., 0.
        sway = .008*math.sin(t*1.12+.8*index)
        shift=0.
        grip = None
        gestures = []
        if self.action == "pass":
            grip = track(u, [(0,1.),(2.8,1.),(3.42,.98),(4.1,0.)]) if index==0 else track(
                u,[(0,0.),(1.45,0.),(2.8,.96),(3.33,1.),(7.,1.)])
            lean = float(track(u,[(0,0.),(1.25,.03),(2.8,.18),(3.4,.14),(4.8,-.018),(6.6,0.)]))
            nod = float(track(u,[(0,.15),(1.60,-.05),(3.6,.035),(4.3,.29 if index else .14),(5.3,-.02)]))
            shift = float(track(u, [(0,-.035),(.9,-.051),(2.8,.088),(3.8,.062),(5.1,-.037),(6.6,0.)]))
            if index == 0:
                lean += float(track(u, [(0,.14),(.9,.21),(2.1,.11),(4.2,.03),(5.4,-.035)]))
                nod += float(track(u, [(0,.18),(.85,.25),(2.5,.02),(4.85,-.08),(6.2,0.)]))
            else:
                yaw += float(track(u, [(0,.16),(.9,.10),(2.,-.07),(4.3,.04),(6.4,.11)]))
                nod += float(track(u, [(0,-.02),(2.55,.12),(4.4,-.06),(5.45,.15),(6.3,-.03)]))
                offer=float(track(u,[(11.65,0.),(13.50,1.),(14.45,.88),(16.4,0.)]))
                lean+=.085*offer
                nod-=.115*offer
                yaw+=.18*offer
        elif self.action == "praise":
            if index == 0:
                spacing = track(u,[(0,.17),(.8,.105),(1.40,.016),(1.73,.094),(2.04,.018),
                                   (2.33,.103),(2.72,.16),(3.82,.23),(5.,.24)])
                raise_ = track(u,[(0,0.),(.9,1.),(3.3,1.),(4.9,0.)])
                gestures = [xyz(s*spacing,1.235,.312) for s in (-1,1)]
                grip = raise_
                nod = float(track(u,[(0,-.025),(1.5,.02),(3.,0.)]))
            else:
                gestures = [xyz(-.065,1.206,.14), xyz(.29,.92,.10)]
                grip = track(u,[(0,0.),(1.1,0.),(2.42,1.),(4.1,.82),(6.0,0.)])
                nod = float(track(u,[(0,.115),(1.18,-.08),(2.39,.02),(2.88,.20),(3.68,-.05)]))
                lean = float(track(u,[(0,.11),(1.35,.09),(3.73,-.025),(5.3,.0)]))
        elif index == 0:
            # A hand rests on the other person's upper arm. It waits for a response.
            gestures = [xyz(-.22,.99,.13), xyz(.005,1.405,.53)]
            grip = track(u,[(0,0.),(.65,0.),(1.82,1.),(4.22,1.),(5.18,.38),(6.2,0.)])
            yaw += math.radians(9)*grip
            lean = .10*grip
            nod = float(track(u,[(0,.03),(1.8,.14),(3.7,-.06),(5.4,0.)]))
        else:
            gestures = [xyz(-.12,1.12,.29),xyz(.226,1.22,.22)]
            grip = track(u,[(0,.49),(1.65,.55),(2.58,1.),(3.74,.70),(5.8,0.)])
            lean = float(track(u,[(0,.29),(1.65,.24),(2.9,.08),(4.75,-.048),(5.9,.0)]))
            nod = float(track(u,[(0,.38),(1.65,.25),(2.65,.03),(3.2,-.095),(5.46,.0)]))
            shift = -.044*float(kit.smooth(0,4,u))
        separation = .438 if self.action == "support" else .528
        hips = xyz(sign*separation, 0, -.011 if index==0 else .015)
        actors = rotation(yaw)
        thorax = actors@tilt(lean + sway)
        torso = hips+xyz(-sign*shift, .927-.068*max(lean,0.)+sway*.22, .022*math.sin(lean*3.))
        neck = torso+thorax@xyz(0,.565,-.017)
        look = actors@rotation(.048*math.sin(.61*u+.4+index) + .42*shift)@tilt(nod + sway)
        bases = [matrix(torso,thorax), matrix(neck,look)]
        for side, letter in enumerate((-1,1)):
            shoulder = torso+thorax@xyz(letter*.181,.397,.007)
            rest = xyz(letter*.244,.870,.081 if index==0 else .050)
            if self.action == "pass":
                shared = self.axes.T@(self.prop(t)-self.origin)
                offset = xyz(-sign*.111,.005,letter*.112*np.sign(-sign))
                aimed = shared+offset
            elif self.action == "support" and index == 0 and side == 1:
                aimed = xyz(.265,1.36,-.11)
            else:
                aimed = hips+actors@gestures[side]
            contact = (hips+actors@rest)*(1-grip)+aimed*grip
            direction = kit.unit(actors@xyz(letter*.04,-.15,.95) if self.action == "pass"
                                 else actors@xyz(-letter*.28,-.16,.88))
            wrist = contact-.059*direction
            elbow, wrist = hinge(shoulder,wrist,actors@xyz(letter*.34,-.73,-.09),.284,.267)
            bases.extend([aim(shoulder,elbow,actors@xyz(0,0,1)),
                          aim(elbow,wrist,actors@xyz(0,0,1)),
                          aim(wrist,wrist+direction,actors@xyz(1,0,0))])
        for letter in (-1,1):
            top = torso+thorax@xyz(letter*.098,-.055,-.005)
            sole = hips+actors@xyz(letter*.127,.095,-.018 if letter==sign else .100)
            knee, tip = hinge(top,sole,actors@xyz(letter*.17,0,1),.423,.386)
            bases.extend([aim(top,knee,actors@xyz(0,0,1)),
                          aim(knee,tip,actors@xyz(0,0,1)),matrix(sole,actors)])
        world = matrix(self.origin,self.axes)
        bases = [world@b for b in bases]
        pour = float(track(u,[(11.8,0.),(13.65,-.48),(14.15,-.44),(15.80,0.)])) if self.action=="pass" else 0.
        bases.append(matrix(self.prop(t),tilt(pour)))
        return np.transpose(np.array(bases,'f4'),(0,2,1)).tobytes()


SPARK_VERT = """#version 330
in vec3 pos, nrm; in vec4 grain;
uniform mat4 vp,bones[15]; uniform vec3 eye,grainTint;
uniform float t,height,reflecting,plane,spotlight;
out vec3 light;
void main(){
    mat4 pose=bones[int(grain.x)];
    vec3 n=normalize(mat3(pose)*nrm);
    float offset=.002+.022*pow(grain.z,3.)*(.65+.35*sin(t*.57+grain.y*43.));
    vec3 p=(pose*vec4(pos,1.)).xyz+n*offset;
    vec3 v=normalize(eye-p);
    float rim=pow(1.-abs(dot(n,v)),1.52);
    float variation=.64+.36*sin(grain.z*31.+t*.63);
    int bone=int(grain.x);
    float head=float(bone==1), hand=float(bone==4 || bone==7);
    float shoulder=float(bone==0 || bone==2 || bone==5);
    float front=smoothstep(-.15,.65,dot(n,v));
    float windows=smoothstep(.13,.67,grain.z+.12*sin(pos.y*65.+pos.x*40.));
    float strength=(.18+.42*rim+.22*head+.48*hand+.34*shoulder*front)*windows*(.55+grain.y)*spotlight;
    light=mix(grainTint,vec3(1.72,1.52,1.43),grain.w)*strength*variation;
    if(reflecting>.5){
        if(p.y<plane+.025)light=vec3(0.);
        p.y=2.*plane-p.y;
    }
    gl_Position=vp*vec4(p,1.);
    float diameter=(.0016+.0052*grain.y*grain.y)*(1.+.25*rim+.13*hand);
    float footprint=height*diameter/max(.2,gl_Position.w);
    gl_PointSize=clamp(footprint,1.,9.*height/1080.);
    light*=clamp(footprint*footprint,.055,1.);
}
"""
SPARK_FRAG = """#version 330
in vec3 light; out vec4 pixel;
void main(){
    vec2 q=gl_PointCoord*2.-1.;
    float r=dot(q,q);
    if(r>1.)discard;
    float facet=1.-smoothstep(.22,1.,abs(q.x)+abs(q.y)*.82);
    pixel=vec4(light*(.62*facet+.38*exp(-3.3*r)),0.);
}
"""


def surface_grains(ctx, program, mesh, seed):
    """Sample the actual costumes, fingers and facial planes in their local bone space."""
    vertices, faces = mesh
    rng = np.random.default_rng(seed)
    triangles = vertices[faces.reshape(-1,3)]
    p = triangles[:,:,:3]
    areas = np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    joints = np.floor(triangles[:,0,8]/16.)
    weights = areas * (1.0 + .80*(joints==HEAD) + 1.20*np.isin(joints,[HAND_L,HAND_R]))
    choice = triangles[rng.choice(len(areas),17100,p=weights/weights.sum())]
    u, v = rng.random((2,len(choice)))
    u = np.sqrt(u)
    weights = np.column_stack([1-u,u*(1-v),u*v])
    samples = np.einsum("ij,ijk->ik",weights,choice[:,:,:6])
    bones = np.floor(choice[:,0,8]/16.)
    data = np.column_stack([samples,bones,rng.random((len(choice),3))]).astype("f4")
    buf = ctx.buffer(data.tobytes())
    return ctx.vertex_array(program,[(buf,"3f 3f 4f","pos","nrm","grain")])


class Cast:
    def __init__(self, stage, scenes):
        self.couples = [Couple(s["action"], s["centre"], s["yaw"], s["cue"]) for s in scenes]
        self.program = stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.ctx=stage.ctx
        self.spark=stage.ctx.program(vertex_shader=SPARK_VERT,fragment_shader=SPARK_FRAG)
        self.figures=[]
        for style in range(3):
            form=costumesh(style)
            self.figures.append((stage.mesh(self.program,form),surface_grains(stage.ctx,self.spark,form,880+style)))
        self.backdrops={stage.ms.size:(stage.hdr,stage.hdr_fbo),
                        stage.mirror.size:(stage.half,stage.half_fbo)}
        small=(max(stage.W//3,40),max(stage.H//3,24))
        reduced=stage.ctx.texture(small,4,dtype="f2")
        self.backdrops[small]=(reduced,stage.ctx.framebuffer([reduced]))
        self.prop = stage.mesh(self.program,vessel())
        self.costumes = [
            [("853b42","b6754f","d8ac75","24191b"),("52607b","da9a76","cfb393","27191b")],
            [("a58457","bd875a","e2c094","311d16"),("42636a","86533b","be9a68","20171b")],
            [("635378","b4745a","caa781","2a1a22"),("526782","db9a76","afa3ba","37211c")],
        ]

    def sample(self,t,lens):
        out = []
        for i, pair in enumerate(self.couples):
            delta = pair.origin-lens.pos
            if delta@lens.f < -1.8 or np.linalg.norm(delta)>49:
                continue
            prop = pair.prop(t) if i==0 else pair.origin+pair.axes@xyz(-.09,1.23,.36)
            strength = .66 if i!=2 else .42+.48*kit.smooth(pair.cue+2.1,pair.cue+4.9,t)
            key = pair.origin + pair.axes@xyz(-1.65,3.12,2.1)
            for j, palette in enumerate(self.costumes[i]):
                uniforms = dict(zip(("cloth","skin","trim","hair"),map(tint,palette)))
                uniforms["grainTint"] = (1.63,.66,.61) if j == 0 else (.94,.63,1.46)
                uniforms["spotlight"] = .047 + .953 * float(kit.smooth(pair.cue-15.40,pair.cue-13.84,t)) * (1.-float(kit.smooth(pair.cue+12.5,pair.cue+15.6,t)))
                out.append((self.figures[(i+j)%3],pair.actor(t,j),uniforms,(*prop,strength),tuple(key),i==j==0))
        return out

    def render(self, frames, target, view, level, t, reflecting=0., plane=0.):
        if not frames:
            return
        ctx=self.ctx
        texture, copy=self.backdrops[target.size]
        ctx.copy_framebuffer(copy,target)
        target.use()
        texture.use(7)
        for (mesh,_), bones, palette, practical, key, carry in frames:
            kit.put(self.program,**view,**palette,bones=bones,practical=practical,key=key,
                    behind=7,level=level,reflecting=reflecting,plane=plane)
            mesh.render()
            if carry:
                self.prop.render()
        ctx.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
        ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
        target.depth_mask=False
        for (_,motes),bones,palette,_,_,_ in frames:
            kit.put(self.spark,**view,bones=bones,t=t,height=target.height,
                    spotlight=palette["spotlight"],grainTint=palette["grainTint"],reflecting=reflecting,plane=plane)
            motes.render(gl.POINTS)
        target.depth_mask=True
        ctx.disable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
