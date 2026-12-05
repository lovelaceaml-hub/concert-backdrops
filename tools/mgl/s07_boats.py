"""Little cedar punts bearing figures of woven light. Each pose is evaluated at song time."""
import math
import numpy as np

import kit


VERT = """#version 330
in vec3 pos, nrm; in float mat;
uniform mat4 vp, bones[13];
uniform float mirror;
out vec3 wp, wn, local;
flat out int material;
flat out int joint;
void main() {
    int id = int(mat+.5);
    mat4 transform = bones[id/4];
    wp = (transform*vec4(pos,1.)).xyz;
    wn = normalize(transpose(inverse(mat3(transform)))*nrm);
    material = id%4; joint = id/4;
    local = pos;
    gl_Position = vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
FRAG = "#version 330\n"+kit.NOISE+"""
in vec3 wp, wn, local; flat in int material; flat in int joint;
uniform vec3 eye, dye, lamp, hazeCol;
uniform float t, haze, glow, mirror;
out vec4 color;
// Curved rows of fine stars are fixed to the performer in model space.
// Use the strongest projection to keep foreshortened faces from stretching the pattern.
float hashedCell(vec2 c) {
    vec3 h = fract(vec3(c.xyx) * vec3(.1031,.11369,.13787));
    h += dot(h, h.yzx + 19.19);
    return fract((h.x+h.y)*h.z);
}
vec2 costumeStars(vec2 st, float t) {
    vec2 c=floor(st), f=fract(st);
    float k=hashedCell(c);
    vec2 delta=f-(.20+.60*vec2(k,hashedCell(c+13.17)));
    float dist=length(delta), aa=clamp(length(fwidth(st))*.42,.04,.43);
    float core=(1.-smoothstep(.035,.08+aa,dist))/(1.+2.4*aa);
    float shoulder=exp(-34.*dist*dist)*.23;
    float glint=.63+.37*pow(.5+.5*cos(t*1.25+k*51.),5.);
    return vec2((core+shoulder)*glint, k);
}
vec2 stellarField(vec3 local,vec3 normal,float t) {
    vec3 weights=abs(normal);
    vec2 plane=weights.x>weights.y && weights.x>weights.z ? local.zy :
               weights.y>weights.z ? local.xz : local.xy;
    return costumeStars(plane*64.,t);
}
void main(){
 vec3 v=normalize(eye-wp), n=normalize(wn), toLamp=lamp-wp;
 float rim=pow(1.-abs(dot(n,v)),2.1);
 float key=.32+.68*max(dot(n,normalize(vec3(-.53,.68,-.44))),0.);
 float spill=max(dot(n,normalize(toLamp)),0.)/(.65+dot(toLamp,toLamp));
 vec3 candle=vec3(1.,.48,.15)*glow;
 vec3 c;
 if(material==0){
   float grain=noise3(local*vec3(55.,23.,4.));
   c=vec3(.19,.092,.044)*(.38+grain*.38)*(key+.58*candle+spill*candle);
 }else if(joint==1){
   // The robe is an opaque matte light form in the direct and reflected draws.
   // No illuminated point field or stitched contour crosses its smooth front.
   vec3 dawnDir=normalize(vec3(-.57,.66,.50));
   float dawn=max(dot(n,dawnDir),0.);
   float water=clamp(.50-.50*n.y,0.,1.);
   float angle=atan(local.z,local.x);
   float hem=smoothstep(.20,.63,.26-local.y);
   float drape=cos(angle*7.+.36*sin(angle*3.))*.038*hem;
   vec3 warm=vec3(.49,.33,.22), cool=vec3(.15,.10,.12);
   vec3 cloth=mix(cool,warm,.17+.68*dawn)+dye*(.075+.070*dawn);
   c=cloth*(.91+drape)+vec3(.82,.48,.26)*rim*.095
     +vec3(.052,.075,.10)*water+candle*spill*.34;
 }else{
   float angle=atan(local.z,local.x);
   float phase=angle*11.+local.y*10.+1.8*sin(5.*local.y+angle*.3);
   float thread=pow(.5+.5*cos(phase),14.)/(1.+fwidth(phase));
   vec2 pearl=stellarField(local,n,t);
   float edge=1.-smoothstep(.035,.40,abs(dot(n,v)));
   float dash=.48+.52*smoothstep(-.75,.72,sin(local.y*115.+angle*5.));
   float strand=thread*.55*dash*smoothstep(.14,.88,pearl.y);
   float tracing=material==3&&joint!=2 ? .79*dash : 0.;
   float strength=edge*(.50+1.3*pearl.x)*(.66+.34*dash)
                 + pearl.x*smoothstep(.25,.92,pearl.y)*(.82+.75*edge)+strand+tracing;
   if(strength<.16) discard;
   vec3 gold=mix(vec3(1.44,.72,.28),vec3(1.22,1.18,1.07),.32+.53*pearl.x);
   c=gold*strength*(.91+.28*clamp(spill*glow,0.,1.)) + dye*.13*edge;
 }
 c=mix(hazeCol,c,exp(-length(eye-wp)*haze));
 color=vec4(clamp(c,0.,12.),length(eye-wp));
}
"""


def shaped(rings, bone, material, depth=1., move=(0,0,0)):
    """Horizontal elliptical sections with an offset centre, used for chin, cheek and drapery."""
    angle=np.linspace(0,2*np.pi,29)
    p=np.array([np.stack([r*np.cos(angle), np.full_like(angle,y), z+depth*r*np.sin(angle)],axis=-1)
                for y,r,z in rings])+move
    return kit.sheet(p, 4*bone+material)


def figure(tied_hair):
    m=[]
    # Hull has an upturned bow and stern, a gold-edged gunwale and a set of narrow floorboards.
    z=np.linspace(-1.85,.83,36)
    u=(z-z[0])/(z[-1]-z[0])
    w=.69*np.maximum(np.sin(np.pi*u),.002)**.59
    y=.16+.17*(2*u-1)**4
    hull=np.stack([np.stack([sg*w*f,y+off,z],1) for sg,f,off in
                   [(-1,1,.025),(-1,.81,-.17),(-1,.22,-.26),(1,.22,-.26),(1,.81,-.17),(1,1,.025)]])
    m.append(kit.sheet(hull,0))
    for side in (-1,1):
        rail=hull[0 if side==-1 else -1]
        m.append(kit.tube(rail,.024,6,0))
    for f in np.linspace(-.87,.87,8):
        m.append(kit.sheet(np.stack([np.stack([(f+d)*w,y-.043,z],1) for d in (-.115,.115)]),0))
    # Single straight robe from shoulders to hem, with loose clearance.
    m.append(shaped([(-.347,.266,0),(-.31,.270,0),(-.15,.255,0),(.05,.236,0),
                     (.30,.221,0),(.48,.216,0),(.60,.210,0),(.64,.193,0),(.682,.074,0)],
                    1,1,.89))
    m.append(shaped([(0,.06,0),(.12,.06,0)],2,2,.95))
    m.append(shaped([(.077,.041,.044),(.091,.072,.036),(.14,.097,.02),(.195,.112,.005),
                     (.24,.115,-.002),(.293,.099,-.012),(.327,.065,-.015),(.34,.02,-.017)],2,2,1.03))
    # A profile nose and a swept cap give even an unfeatured face a readable direction.
    m.append(shaped([(.164,.016,.114),(.18,.028,.115),(.20,.026,.113),(.239,.011,.096)],2,2,.98))
    m.append(shaped([(.204,.101,-.024),(.245,.119,-.018),(.292,.11,-.02),
                     (.332,.082,-.02),(.35,.026,-.015)],2,3,1.05))
    if tied_hair:
        m.append(shaped([(.114,.028,-.123),(.13,.053,-.137),(.162,.066,-.143),
                         (.190,.062,-.140),(.212,.032,-.12)],2,3,.82))
        for idx in range(7):
            u=np.linspace(0.,1.,19)
            a=-.8+idx*.27
            path=np.stack([.108*np.sin(a+u*.52),
                           .276+.053*np.sin(u*np.pi)-u*.111,
                           -np.sqrt(np.maximum(.0124-(.108*np.sin(a+u*.52))**2,.001))-u*.03],axis=-1)
            m.append(kit.tube(path,.0034,5,11))
    # Two raised brows, a lower lip and the pinnae give the turned head a direction.
    for side in (-1,1):
        brow=np.array([[.023,.225,.106],[.046,.237,.100],[.072,.231,.082],[.081,.223,.071]])
        brow[:,0]*=side
        m.append(kit.tube(brow, [.002,.004,.003,.001],6,10))
        lobe=np.array([[side*.107,.199,.013],[side*.122,.213,.005],
                       [side*.126,.193,-.015],[side*.117,.161,-.012],[side*.109,.156,.0]])
        m.append(kit.tube(lobe, [.003,.009,.009,.007,.002],7,10))
    lip=np.array([[-.039,.139,.106],[-.012,.135,.115],[.010,.134,.116],[.034,.140,.108]])
    m.append(kit.tube(lip,[.001,.003,.003,.001],6,10))
    for bone in (3,5):
        m.append(shaped([(0.,.075,0),(.18,.082,0),(.56,.060,0),(.91,.048,0),(1.,.047,0)],bone,1))
    for bone in (4,6):
        m.append(shaped([(0,.046,0),(.30,.051,0),(.74,.034,0),(.86,.033,0),(1.,.034,0)],bone,2,.85))
    for bone in (7,8):
        m.append(shaped([(0,.028,0),(.20,.042,0),(.51,.039,0),(.59,.029,0)],bone,2,.52))
        for j, length in enumerate((.33,.45,.48,.39)):
            x=(j-1.5)*.018
            path=np.array([[x,.48,0],[x*1.06,.56+length*.28,.005],
                           [x*1.22,.56+length*.73,.012],[x*1.34,.56+length,.017]])
            m.append(kit.tube(path,[.009,.009,.007,.003],6,4*bone+2))
        side=1 if bone==7 else -1
        thumb=np.array([[side*.030,.18,0],[side*.050,.27,.003],[side*.063,.42,.011],
                        [side*.069,.49,.019]])
        m.append(kit.tube(thumb,[.013,.012,.009,.003],7,4*bone+2))
    for bone in (9,10):
        m.append(shaped([(0,.095,0),(.38,.081,0),(.76,.068,0),(1,.063,0)],bone,1,.92))
    for bone in (11,12):
        m.append(shaped([(0,.064,0),(.26,.078,0),(.72,.045,0),(.9,.041,0),(1.,.05,0)],bone,1,.92))
        m.append(shaped([(.85,.049,.018),(.94,.056,.044),(1.,.055,.047)],bone,1,1.8))
    return kit.join(m)


def rotation(yaw, tilt=0.):
    c,s=math.cos(yaw),math.sin(yaw)
    ct,st=math.cos(tilt),math.sin(tilt)
    return np.array([[c,s*st,s*ct],[0,ct,-st],[-s,c*st,c*ct]])


def matrix(p, basis):
    result=np.eye(4)
    result[:3,:3]=basis
    result[:3,3]=p
    return result


def segment(a,b):
    a,b=np.array(a),np.array(b)
    up=kit.unit(b-a)
    axis = [0,0,1] if abs(up[2]) < .98 else [1,0,0]
    across=kit.unit(np.cross(up,axis))
    return matrix(a,np.stack([across,b-a,np.cross(across,up)],axis=1))


class Companions:
    def __init__(self, stage, spec):
        self.program=stage.ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.geometry=[stage.mesh(self.program,figure(tied)) for tied in (True, False)]
        self.spec=spec

    def draw(self, lake, lens, t, mirror):
        for i, entry in enumerate(self.spec):
            if not entry["start"] <= t < entry["end"]:
                continue
            x,z,yaw,light,visible=lake.hero_at(lake.names[entry["lamp"]],t)
            listening=0.
            if entry["lamp"] in ("dark","giver") and t>76.:
                # The giver and receiver travel to the listening circle; the quiet
                # hand-to-ear gesture is held against open water.
                listening=kit.smooth(76.,85.,t)
                heard=lake.hero_at(lake.names["heard"],t)
                offset=(-2.6,-.45) if entry["lamp"]=="giver" else (0.,0.)
                x+=(heard[0]+offset[0]-x)*listening
                z+=(heard[1]+offset[1]-z)*listening
            if visible<.01 or np.linalg.norm(np.array([x,z])-lens.pos[[0,2]])>185:
                continue
            greeting=kit.smooth(entry["gesture"],entry["gesture"]+3.5,t)
            sway=.019*math.sin(t*.67+i*.91)
            boat=rotation(yaw)
            deck=np.array([x,.019*math.sin(t*1.1+i),z])
            bodyYaw=entry["yaw"]+(entry["turn"]+(.63 if entry["lamp"]=="first" else 0.))*greeting
            toward=-1.45 if entry["lamp"]=="dark" else 1.45
            bodyYaw+=(toward-bodyYaw)*listening
            R=rotation(bodyYaw)
            reveal=visible*(1.-kit.smooth(entry["end"]-4.,entry["end"],t))
            base=deck+boat@np.array([0,.14,-.90])*reveal
            hips=np.array([.0,.79-.15*(1.-greeting),.012])
            response=kit.smooth(entry["gesture"]-.8,entry["gesture"]+1.0,t)*(1.-kit.smooth(entry["gesture"]+1.,entry["gesture"]+3.9,t))
            lean=.19*(1.-greeting)+sway+.13*response
            spine=rotation(0,lean)
            neck=hips+spine@np.array([0,.662,.0])
            bones=[matrix(deck,boat*max(reveal,.001)),matrix(hips,spine),matrix(neck,rotation(.14*greeting+entry["turn"]*.25*response,lean*.52+.09*response))]
            arms, hands=[],[]
            for side in (-1,1):
                shoulder=hips+spine@np.array([side*.17,.572,.017])
                # Both palms tend the flame first. One opens toward the approaching person.
                reach=greeting if side==entry["hand"] else .38*greeting
                elbow=shoulder+np.array([side*(.09+.18*reach),-.215+.122*reach,.080+.037*(1.-reach)])
                wrist=elbow+np.array([side*(.02+.15*reach),-.011+.092*reach,.220-.079*reach])
                if listening and side==entry["hand"] and entry["lamp"]=="dark":
                    palm_up=kit.smooth(86.0,88.7,t)*(1.-kit.smooth(107.,110.,t))
                    elbow+=(shoulder+np.array([side*.145,-.162,.053])-elbow)*palm_up
                    wrist+=(shoulder+np.array([side*.005,.160,.016])-wrist)*palm_up
                palm=wrist+np.array([side*.047*reach,.043*reach,.101])
                arms.extend([segment(shoulder,elbow),segment(elbow,wrist)])
                hands.append(segment(wrist,palm))
            knees, feet=[],[]
            for side in (-1,1):
                hip=hips+np.array([side*.103,0,0])
                knee=np.array([side*.112,.393,.057+.056*(1.-greeting)])
                ankle=np.array([side*.120,0.,.038 if side==1 else -.095])
                knees.append(segment(hip,knee))
                feet.append(segment(knee,ankle))
            bones.extend(arms+hands+knees+feet)
            world=matrix(base,R*entry["size"]*max(.001,reveal))
            # Frame the body from lamp through head. The hull shares only the boat's own rocking.
            mats=[bones[0]]+[world@b for b in bones[1:]]
            p=self.program
            p["bones"].write(np.array(mats,"f4").transpose(0,2,1).copy().tobytes())
            dye=tuple((c/255.)**2.2 for c in bytes.fromhex(entry["colour"][1:]))
            v=lake.values(t)
            kit.put(p,vp=lens.vp,mirror=mirror,eye=tuple(lens.pos*np.array([1,mirror,1])),
                    lamp=(x,.53,z),t=t,dye=dye,glow=min(light,1.8),hazeCol=v["hazeCol"],haze=v["haze"])
            self.geometry[i % 2].render()
