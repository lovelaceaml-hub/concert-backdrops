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
void main() {
    int id = int(mat+.5);
    mat4 transform = bones[id/4];
    wp = (transform*vec4(pos,1.)).xyz;
    wn = normalize(transpose(inverse(mat3(transform)))*nrm);
    material = id%4;
    local = pos;
    gl_Position = vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
FRAG = "#version 330\n"+kit.NOISE+"""
in vec3 wp, wn, local; flat in int material;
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
 }else{
   float angle=atan(local.z,local.x);
   float phase=material==3?angle*8.-local.y*12.:angle*13.+local.y*7.5+1.2*sin(local.y*5.);
   float thread=.5+.5*cos(phase);
   float weave=pow(thread,9.)/(1.+abs(dFdx(phase))+abs(dFdy(phase)));
   float st=sin(local.y*138.+angle*4.);
   float sequin=pow(max(st,0.),16.)*pow(max(cos(phase),0.),20.)*(.68+.32*sin(t*2.+angle));
   vec3 silk=mix(dye,vec3(1.,.78,.46),material==2?.69:.13);
   c=silk*(.13+key*.24+rim*(1.30+.52*weave)+weave*.44+sequin*.9)
      +vec3(1.,.60,.22)*spill*glow*.32;
   vec2 pearl=stellarField(local,n,t);
   float edge=1.-smoothstep(.06,.38,abs(dot(n,v)));
   float strand=weave*.20*smoothstep(.17,.91,pearl.y);
   float strength=edge*(.40+1.65*pearl.x)+pearl.x*smoothstep(.4,.93,pearl.y)*(.50+.8*edge)+strand;
   if(strength<.15) discard;
   vec3 gold=mix(vec3(1.43,.75,.33),vec3(1.15,1.12,1.02),.27+.55*pearl.x);
   c=gold*strength*(.81+.22*clamp(spill*glow,0.,1.)) + dye*.08*edge;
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


def figure():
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
    # Coats have a narrow neck, a real shoulder line, and loose pleats below the hips.
    m.append(shaped([(0,.09,.0),(.045,.205,0),(.24,.165,-.01),(.42,.139,0),(.53,.181,.013),
                     (.62,.191,.002),(.665,.125,.005),(.68,.077,0)],1,1,.75))
    m.append(shaped([(-.35,.23,0),(-.29,.24,0),(-.05,.205,0),(.17,.17,0)],1,1,.76))
    m.append(shaped([(0,.06,0),(.12,.06,0)],2,2,.95))
    m.append(shaped([(.077,.041,.044),(.091,.072,.036),(.14,.097,.02),(.195,.112,.005),
                     (.24,.115,-.002),(.293,.099,-.012),(.327,.065,-.015),(.34,.02,-.017)],2,2,1.03))
    # A profile nose and a swept cap give even an unfeatured face a readable direction.
    m.append(shaped([(.164,.016,.114),(.18,.028,.115),(.20,.026,.113),(.239,.011,.096)],2,2,.98))
    m.append(shaped([(.204,.101,-.024),(.245,.119,-.018),(.292,.11,-.02),
                     (.332,.082,-.02),(.35,.026,-.015)],2,3,1.05))
    for bone in (3,5):
        m.append(shaped([(0.,.075,0),(.18,.082,0),(.56,.060,0),(.91,.048,0),(1.,.047,0)],bone,1))
    for bone in (4,6):
        m.append(shaped([(0,.046,0),(.30,.051,0),(.74,.034,0),(.86,.033,0),(1.,.034,0)],bone,2,.85))
    for bone in (7,8):
        m.append(shaped([(0,.030,0),(.25,.043,0),(.57,.042,0),(.89,.025,0),(1.,.009,0)],bone,2,.56))
    for bone in (9,10):
        m.append(shaped([(0,.095,0),(.38,.081,0),(.76,.068,0),(1,.063,0)],bone,1,.92))
    for bone in (11,12):
        m.append(shaped([(0,.064,0),(.26,.078,0),(.72,.045,0),(.9,.041,0),(1.,.05,0)],bone,1,.92))
        m.append(shaped([(.85,.049,.018),(.94,.056,.044),(1.,.055,.047)],bone,3,1.8))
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
        self.geometry=stage.mesh(self.program,figure())
        self.spec=spec

    def draw(self, lake, lens, t, mirror):
        for i, entry in enumerate(self.spec):
            if not entry["start"] <= t < entry["end"]:
                continue
            x,z,yaw,light,visible=lake.hero_at(lake.names[entry["lamp"]],t)
            if visible<.01 or np.linalg.norm(np.array([x,z])-lens.pos[[0,2]])>185:
                continue
            greeting=kit.smooth(entry["gesture"],entry["gesture"]+3.5,t)
            sway=.019*math.sin(t*.67+i*.91)
            boat=rotation(yaw)
            deck=np.array([x,.019*math.sin(t*1.1+i),z])
            bodyYaw=entry["yaw"]+entry["turn"]*greeting
            R=rotation(bodyYaw)
            reveal=visible*(1.-kit.smooth(entry["end"]-4.,entry["end"],t))
            base=deck+boat@np.array([0,.14,-.90])*reveal
            hips=np.array([.0,.79-.15*(1.-greeting),.012])
            lean=.19*(1.-greeting)+sway
            spine=rotation(0,lean)
            neck=hips+spine@np.array([0,.662,.0])
            bones=[matrix(deck,boat*max(reveal,.001)),matrix(hips,spine),matrix(neck,rotation(.14*greeting,lean*.52))]
            arms, hands=[],[]
            for side in (-1,1):
                shoulder=hips+spine@np.array([side*.17,.572,.017])
                # Both palms tend the flame first. One opens toward the approaching person.
                reach=greeting if side==entry["hand"] else .38*greeting
                elbow=shoulder+np.array([side*(.09+.18*reach),-.215+.122*reach,.080+.037*(1.-reach)])
                wrist=elbow+np.array([side*(.02+.15*reach),-.011+.092*reach,.220-.079*reach])
                palm=wrist+np.array([side*.047*reach,.043*reach,.101])
                arms.extend([segment(shoulder,elbow),segment(elbow,wrist)])
                hands.append(segment(wrist,palm))
            knees, feet=[],[]
            for side in (-1,1):
                hip=hips+np.array([side*.103,0,0])
                knee=np.array([side*.112,.393,.07+.13*(1.-greeting)])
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
            self.geometry.render()
