"""Filigree figures from a desk seal exchange a letter, which opens into the lead bird."""
import math

import numpy as np

import kit


VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[33]; uniform float letterFold,t;
out vec3 p,N,localPos; out vec2 uv; out float depth; flat out int part;
void main(){
    part=int(mat+.5); int slot=part%40; mat4 bone=bones[slot];
    vec3 local=pos; if(slot==32 && part<192){
        float arch=1.-pow(clamp(local.x/.237,-1.,1.),2.);
        local.z+=arch*(.017+.010*sin(t*.54))*(1.-.24*local.y/.13);
        local*=1.-letterFold;
    }
    localPos=local;
    p=(bone*vec4(local,1.)).xyz; N=bone[0].xyz*nrm.x/dot(bone[0].xyz,bone[0].xyz)+bone[1].xyz*nrm.y/dot(bone[1].xyz,bone[1].xyz)+bone[2].xyz*nrm.z/dot(bone[2].xyz,bone[2].xyz); uv=st;
    vec3 q=p;
    gl_Position=vp*vec4(q,1.); depth=gl_Position.w;
}
"""
FRAG = """#version 330
in vec3 p,N,localPos; in vec2 uv; in float depth; flat in int part;
uniform vec3 eye; uniform float t,level,visibility; uniform vec3 lamp;
out vec4 o;
float ridge(float v){
    float width=max(.065,fwidth(v)*.60);
    return (1.-smoothstep(.018,.018+width,abs(fract(v+.5)-.5))) / (1.+width);
}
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

    vec3 normal=N*inversesqrt(max(dot(N,N),.0001));
    vec3 view=normalize(eye-p);
    float facing=abs(dot(view,normal)), rim=pow(1.-min(facing,1.),2.6);
    int slot=part%40, surface=part/40, limb=slot%16;
    vec3 L=normalize(lamp-p), H=normalize(L+view);
    float key=max(0.,dot(normal,L));
    float back=max(0.,dot(normal,normalize(vec3(.3,.65,-.6))));
    vec3 dye=slot<16?vec3(.43,.14,.058):vec3(.13,.30,.41);
    vec3 gold=slot<16?vec3(1.25,.68,.31):vec3(.55,.94,1.17);
    float flute=uv.x*11.+1.2*sin(uv.y*4.6+.17*float(slot));
    float threads=ridge(flute)+.17*ridge(uv.y*22.+1.6*sin(uv.x*7.+uv.y));
    vec2 cell=vec2(flute,uv.y*27.);
    vec2 d=abs(fract(cell)-.5);
    float seed=fract(sin(dot(floor(cell),vec2(23.17,97.23)))*1834.473);
    float pearl=(1.-smoothstep(.05,.23+min(.14,length(fwidth(cell))*.30),length(d)))
                *smoothstep(.62,.92,seed)*(.65+.35*cos(t*1.1+seed*22.));
    vec3 col=dye*(.38+1.15*key+.40*back)+gold*(.27*threads+.44*rim+.95*pearl);
    bool skin=limb==1||limb==2||limb==3||limb==6||limb==9;
    if(skin){
        vec3 skinTone=slot<16?vec3(.60,.30,.17):vec3(.36,.31,.25);
        float wrap=clamp((dot(normal,L)+.40)/1.40,0.,1.);
        col=skinTone*(.40+1.18*wrap)+gold*(.29*rim+.050*threads+.13*pearl);
        col+=vec3(1.,.72,.47)*.18*pow(max(dot(normal,H),0.),29.);
    }
    if(limb==2 && surface==0){
        // A shaped hairline and cheek tint survive the transition from gold
        // filaments to an illuminated human face in a close lens.
        float phi=atan(localPos.x,localPos.z);
        float hairline=.16+.52*pow(.5+.5*cos(phi),1.25)+.032*sin(2.*phi);
        float hair=smoothstep(hairline-.012,hairline+.016,localPos.y);
        float comb=.5+.5*cos(phi*27.+localPos.y*4.);
        col=mix(col,dye*(.070+.14*key)+gold*(.07+.14*rim+.050*comb),hair);
        float blush=exp(-pow((abs(localPos.x)-.068)/.048,2.)-pow((localPos.y-.40)/.12,2.));
        col=mix(col,col*vec3(1.09,.87,.81),.36*blush);
    }
    if(surface==5) col=vec3(.69,.62,.53)*(.57+.57*key)+gold*.09*rim;
    if(surface==6) col=vec3(.95,.84,.65)*(.85+.35*key);
    if(surface==1) col=dye*.19+gold*(.045+.24*key+.32*rim+.071*threads);
    if(surface==2) col=gold*(.26+.74*key+.48*rim)+vec3(1.2,.9,.58)*pow(max(dot(normal,H),0.),16.);
    if(surface==3) col=vec3(.020,.014,.014)+gold*.11*key+vec3(.91,.83,.66)*pow(max(dot(normal,H),0.),38.);
    if(surface==4) col=vec3(.39,.13,.10)*(.5+.95*key)+gold*.16*rim;
    if(slot==32){
        float paper=.92+.05*sin(localPos.y*840.+1.5*sin(localPos.x*82.));
        float seam=abs(localPos.y-(.120-.63*(.225-abs(localPos.x))));
        paper*=.74+.26*smoothstep(.002,.008,seam);
        col=vec3(.99,.79,.48)*paper*(.64+.61*key);
        if(surface==4) col=vec3(.11,.27,.26)*(.57+.85*key)+vec3(.92,.79,.55)*pow(max(dot(normal,H),0.),30.);
        if(surface==5) col=vec3(.35,.081,.066)*(.56+.71*key)+vec3(.43,.22,.09)*rim;
        if(surface==6) col=vec3(.74,.59,.38)*(.69+.47*key);
        if(surface==1) col=vec3(.65,.075,.075)*(.53+.82*key)+vec3(.73,.28,.22)*pow(max(dot(normal,H),0.),19.);
        if(surface==3) col=vec3(.41,.31,.15)*(.45+.78*key);
        if(surface==2) col=vec3(1.15,.73,.30)*(.68+.70*key)+vec3(1.,.86,.61)*pow(max(dot(normal,H),0.),27.);
    }
    if(slot!=32){
        // Preserve the letter and seal. Light passes between the stars on both people.
        vec3 attached=vec3(localPos.x,localPos.y*(limb==2?.28:.44),localPos.z);
        float edge=1.-smoothstep(.065,.40,facing);
        vec2 speck=stellarField(attached,normal,t);
        float thread=threads*.16*smoothstep(.18,.91,speck.y);
        float strength=edge*(.38+1.72*speck.x)+speck.x*smoothstep(.38,.92,speck.y)*(.50+.82*edge)+thread;
        float feature=surface==2||surface==3||surface==4 ? .20*(.45+.55*key) : 0.;
        // In daylight the open point field has a second, shadowed face. This
        // gives the adult and child a clear silhouette against the pale lake.
        bool shadedPoint=strength+feature<.14 && p.z<-.52 && speck.y>.40;
        if(strength+feature<.14 && !shadedPoint)discard;
        vec3 goldLight=mix(vec3(1.45,.77,.36),vec3(1.2,1.17,1.04),.25+.52*speck.x+(slot>=16?.10:0.));
        col=shadedPoint ? mix(vec3(.010,.014,.021),dye*.16,.45*key)
                        : goldLight*(strength+feature)*(.72+.46*level);
    }
    o=vec4(clamp(col*visibility,0.,24.),max(depth,.031));
}
"""


def body_mesh(offset):
    # Profile radii are in metres; y is fractional along the moving bone.
    torso = [(.135,0),(.16,.14),(.128,.37),(.184,.70),(.224,.79),(.21,.87),(.158,.94),(.085,1)]
    neck = [(.078,0),(.067,.45),(.075,1)]
    skull = [(.041,0),(.065,.064),(.092,.15),(.103,.26),(.127,.39),(.137,.52),(.137,.69),(.116,.84),(.079,.95),(.005,1)]
    leg = [(.072,0),(.087,.19),(.070,.63),(.056,1)]
    shin = [(.034,-.055),(.061,.045),(.070,.28),(.058,.49),(.035,1)]
    arm = [(.042,-.075),(.069,.015),(.076,.13),(.067,.24),(.048,.53),(.038,1)]
    forearm = [(.02,-.045),(.041,.016),(.050,.18),(.035,.75),(.027,1)]
    hand = [(.033,0),(.040,.33),(.030,.73),(.008,1)]
    foot = [(.048,0),(.075,.32),(.066,.72),(.023,1)]
    nose = [(.026,0),(.023,.49),(.011,1)]
    profiles = [torso,neck,skull,nose,arm,forearm,hand,arm,forearm,hand,leg,shin,foot,leg,shin,foot]
    pieces = []
    for i,profile in enumerate(profiles):
        if i==3:
            continue  # the nose is sculpted into the face below
        mesh=kit.lathe([profile], around=42 if i==2 else 28, mat=offset+i)
        if i==0:
            mesh[0][:,2]*=.66
        pieces.append(mesh)
    # An accordion-folded coat gathers at the waist and frames the hands.
    hem = -.78 if offset==0 else -.41
    coat=[(.206,hem),(.202,hem+.06),(.169,-.17),(.138,.24),(.15,.30)]
    pleat=lambda a,y,r:r*(1.+.047*np.cos(a*15)*(1.-np.clip(y,0.,1.)))
    dressed=kit.lathe([coat],around=90,mat=offset,bump=pleat)
    dressed[0][:,2]*=.77
    pieces.append(dressed)
    collar=[(-.135,.86,.080),(-.075,.70,.130),(0,.56,.145),(.072,.73,.13),(.12,.89,.085)]
    pieces.append(kit.tube(collar,.009,7,offset))
    # Draw the face in the same material as the animated head. Local y here
    # is fractional head height while x and z are measured in metres.
    for side in (-1,1):
        for height,reach in [(.55,.117),(.50,.127)]:
            brow=[(side*.026,height,reach),(side*.055,height+.022,reach-.004),
                  (side*.087,height-.012,reach-.024)]
            pieces.append(kit.tube(brow,.006,5,offset+2))
        ear=[(side*.124,.31,.006),(side*.138,.40,.004),(side*.138,.53,.002),
             (side*.126,.57,.003)]
        pieces.append(kit.tube(ear,.012,6,offset+2))
    def oval(at, radii, material):
        theta=np.linspace(-math.pi/2,math.pi/2,17)
        orb=kit.lathe([np.stack([np.cos(theta),np.sin(theta)],axis=1)],32,material)
        v,tri=orb; v[:,:3]=v[:,:3]*radii+at
        v[:,3:6]/=radii;v[:,3:6]/=np.linalg.norm(v[:,3:6],axis=1,keepdims=True).clip(1.e-8)
        return v,tri
    skull_id=offset+2
    for side in (-1,1):
        pieces.append(oval([side*.053,.510,.128],[.028,.022,.006],skull_id+200))
        pieces.append(oval([side*.052,.508,.134],[.009,.014,.003],skull_id+120))
        pieces.append(oval([side*.052-.0025,.515,.1365],[.0027,.0038,.0010],skull_id+240))
        eye=[(side*.024,.510,.130),(side*.048,.529,.136),(side*.071,.530,.123),(side*.092,.507,.106)]
        pieces.append(kit.tube(eye,[.003,.005,.004,.002],7,skull_id+40))
        pieces.append(kit.tube([(side*.026,.565,.137),(side*.056,.586,.136),(side*.088,.558,.108)],
                               [.003,.006,.002],7,skull_id+40))
        pieces.append(oval([side*.134,.420,.002],[.008,.032,.013],skull_id+80))
    # Bridge, alae and lips are continuous curved surfaces on the head bone.
    # Construct in local head coordinates so the profile reads naturally in a turn.
    ah,zz=np.meshgrid(np.linspace(-1.,1.,15),np.linspace(0.,1.,20),indexing='ij')
    yy=.379+.175*zz
    half=.013+.014*(1-zz)**2
    nose= .136+.037*(1.-zz)**.68*(1.-ah*ah)-.013*zz*.7
    pieces.append(kit.sheet(np.stack((ah*half, yy, nose),-1),skull_id,facing=(0,0,1)))
    pieces.append(oval([0,.388,.151],[.024,.023,.022],skull_id))
    for side in (-1,1):
        pieces.append(oval([side*.018,.382,.143],[.013,.015,.012],skull_id))
    pieces.append(kit.tube([(-.043,.272,.111),(-.020,.263,.123),(0,.270,.128),(.021,.267,.121),(.043,.282,.109)],
                           [.002,.0045,.004,.0045,.002],7,skull_id+160))
    # Coiffure with a shaped hairline and a chignon. It moves as one with each head.
    angle,lat=np.meshgrid(np.linspace(0,2*math.pi,50),np.linspace(0,1,13),indexing='ij')
    edge=.19+.50*(.5+.5*np.cos(angle))**1.4+.035*np.sin(2*angle)
    yy=.996+(edge-.996)*lat
    rad=.148*np.sqrt(np.maximum(0,1.-((yy-.51)/.503)**2))
    rad+=.009*np.sin(np.pi*lat*.87)+.003*np.cos(14*angle+3*lat)*np.sin(np.pi*lat)
    vec=np.stack((rad*np.sin(angle),yy,rad*np.cos(angle)),-1)
    pieces.append(kit.sheet(vec,skull_id+40))
    if offset==0:
        pieces.append(oval([0,.46,-.13],[.095,.15,.066],skull_id+40))
        pieces.append(oval([-.040,.54,-.171],[.035,.034,.015],skull_id+80))
    for finger_slot in (6,9):
        for digit in range(4):
            x=(digit-1.5)*.014
            pieces.append(kit.tube([(x,.53,.010),(x,.84,.019),(x*.95,1.08-.055*abs(digit-1.5),.027),
                                    (x*.88,1.17-.065*abs(digit-1.5),.022)],
                                   [.006,.0065,.005,.0037],8,offset+finger_slot))
        pieces.append(kit.tube([(.021,.17,.002),(.038,.35,.019),(.046,.56,.025),(.035,.67,.030)],
                               [.012,.0105,.008,.005],8,offset+finger_slot))
    # Wrap a silk mantle round one pair of shoulders. Its asymmetrical hem
    # carries a bronze cord. The other figure has a tailored vest and lapels.
    az,u=np.meshgrid(np.linspace(-math.pi,math.pi,41),np.linspace(0.,1.,9),indexing='ij')
    if offset==0:
        fall=.14+.22*(1.-np.cos(az))+.27*(.5+.5*np.sin(az))
        y=.90-fall*u;r=.107+.116*np.sin(np.pi*u*.65)
        q=np.stack((r*np.sin(az),y,.78*r*np.cos(az)),-1)
        pieces.append(kit.sheet(q,offset+40))
        pieces.append(kit.tube(q[:,-1,:],.007,8,offset+80))
        pieces.append(oval([.099,.766,.104],[.016,.020,.008],offset+80))
    else:
        for sign in (-1,1):
            a=np.array([[sign*.060,.92,.087],[sign*.145,.78,.105],[sign*.054,.46,.142]])
            b=np.array([[sign*.105,.89,.107],[sign*.102,.74,.137],[sign*.054,.46,.143]])
            pieces.append(kit.sheet(np.stack((a,b)),offset+40,facing=(0,0,1)))
            pieces.append(kit.tube(a,[.006,.004,.002],7,offset+80))
    # The human carries one embroidered piece of clothing into the light.
    for y in (.55,.43,.32): pieces.append(oval([.035,y,.142],[.009,.012,.007],offset+80))
    return kit.join(pieces)


def transform(start, end, facing):
    start, end = np.asarray(start), np.asarray(end)
    axis = end-start
    side = np.cross(kit.unit(axis), facing)
    if np.linalg.norm(side)<.05:
        side = np.cross(kit.unit(axis), [0,1,0])
    side=kit.unit(side)
    front=np.cross(side,kit.unit(axis))
    matrix=np.eye(4)
    matrix[:3,:]=np.column_stack((side,axis,front,start))
    return matrix.T



def pose(t, anchor, metre, action=None, u=0.):
    """The offer, acceptance and delayed grateful nod share one continuous pose."""
    lift=kit.smooth(44.,50.,t)
    take=kit.smooth(51.5,56.5,t)
    nod=kit.smooth(55.5,57.4,t)*(1.-kit.smooth(58.3,61.8,t))
    set_down=kit.smooth(69.2,73.5,t)
    letter=np.array([-.52+.41*lift+.41*take,1.09+.18*lift-.12*take,.14])
    gesture=kit.smooth(.12,.67,u)
    acknowledgment=kit.smooth(.43,.67,u)*(1.-kit.smooth(.74,.97,u))
    if action:
        lift,take,nod=gesture,gesture,acknowledgment
        if action=="meal": letter=np.array([-.13+.27*gesture,1.05+.10*gesture,.23])
        elif action=="steady": letter=np.array([.13,.26+.76*gesture,.15])
        else: letter=np.array([-.22+.27*gesture,1.05+.13*gesture,.22])
    matrices=[]
    for actor in range(2):
        sign=1.-2.*actor
        x=-.73 if actor==0 else .77
        lean=.12*(lift*(1.-take) if actor==0 else take*(1.-set_down))
        facing=kit.unit([sign*(.54+.25*take),.0,.86])
        if action=="steady": x+=sign*.24*gesture
        if action=="carry" and actor==1: x-=.22*gesture
        bend=0.
        if action=="steady": bend=(.35 if actor==0 else .20)*(1.-gesture)
        if action=="reach" and actor==0: bend=.19*(1.-gesture)
        if action=="carry" and actor==0: bend=.14*(1.-gesture)
        hip=np.array([x,.83-bend*.34,.0])
        shoulder=hip+[sign*lean,.60+.008*math.sin(.8*t+actor)-.05*nod*actor,.0]
        shoulder+=np.array([sign*bend*.58,-bend,.04*bend])
        root=shoulder+[sign*.045,.09,.0]
        head=root+[sign*(.025+.11*nod*actor),.29,-.018]
        nose=root+(head-root)*.46+facing*.105
        bones=[(hip,shoulder),(shoulder,root),(root,head),(nose,nose+facing*.066)]
        for side in (-1,1):
            start=shoulder+[side*.179,-.059,.0]
            rest=hip+[side*.20,.19,.19]
            support=1.-take if actor==0 else lift
            primary=(side==sign)
            contact=letter+[-sign*(.222 if primary else .172),(.023 if primary else -.087),.013]
            if not primary:
                rest=hip+[sign*.12,.32,.19]
                support*=.74 if actor==0 else .90
            hand=rest+(contact-rest)*support
            if action=="meal":
                hand=letter+[-sign*.205,-.035,side*.095]
                if actor==1:
                    chest=shoulder+[-.06,-.12,.15]
                    hand=rest+(hand-rest)*gesture if primary else chest+[0,.03*acknowledgment,0]
            elif action=="reach":
                if primary:
                    heart=shoulder+[.03,-.13,.13] if actor==0 else rest
                    hand=heart+(np.array([sign*-.032,1.13,.19])-heart)*gesture
                else: hand=rest+[sign*.018,.05*acknowledgment,0]
            elif action=="steady":
                if actor==0: hand=letter+[-.13,-.01,side*.075]
                elif primary: hand=rest+(np.array([-.29,1.31,.10])-rest)*gesture
                else: hand=rest+(letter+[.13,.04,.04]-rest)*gesture
            elif action=="welcome":
                if actor==0:
                    invitation=start+[side*.34,-.11+.085*gesture,.28]
                else:
                    invitation=start+[side*.19,.11+.10*math.sin(math.pi*u),.20]
                hand=rest+(invitation-rest)*(.52+.48*gesture)
            elif action=="carry":
                grip=letter+[-sign*.27,-.045,side*.075]
                hand=grip if actor==0 else rest+(grip-rest)*gesture
            elbow=(start+hand)*.5+[side*.047,-.14,.045]
            bones.extend([(start,elbow),(elbow,hand),(hand,hand+[sign*.065,-.012,.037])])
        for side in (-1,1):
            thigh=hip+[side*.083,0,0]
            ankle=np.array([x+side*.16,.072,side*.08])
            knee=(thigh+ankle)*.5+[side*.02,0,.055]
            bones.extend([(thigh,knee),(knee,ankle),(ankle,ankle+facing*.17+[0,-.046,0])])
        matrices.extend(transform(a,b,facing) for a,b in bones)
    frame=np.eye(4)
    angle=.20-.38*lift+.16*take
    if action: angle=(.19*(1.-gesture) if action=="carry" else -.06+.08*gesture)
    frame[0,:3]=[math.cos(angle),math.sin(angle),0.]
    frame[1,:3]=[-math.sin(angle),math.cos(angle),0.]
    frame[3,:3]=letter
    matrices.append(frame)
    world=np.eye(4)
    world[:3,:3]*=metre
    world[3,:3]=anchor
    return np.array(matrices,'f4')@world

class Correspondents:
    def __init__(self,stage,settings):
        self.settings=settings
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        envelope=kit.box((0,0,0),(.46,.26,.018),32)
        flap=kit.tube([(-.221,.120,.012),(0,-.025,.014),(.221,.120,.012)],.0045,8,112)
        details=[envelope,flap]
        for sign in (-1,1):
            details.append(kit.tube([(sign*.219,-.120,.011),(sign*.072,-.001,.013)],.0026,6,112))
        for sign in (-1,1):
            for i in (0,1):
                y=.102-i*.012
                details.append(kit.tube([(sign*.198,y,.012),(sign*.151,y,.012)],.0023,6,152))
        for i in range(4):
            x=-.187+i*.020;y=-.092+i*.007
            details.append(kit.tube([(x,y,.013),(x+.015,y+.020,.014),(x+.023,y+.023,.014)],.0033,6,152))
        # Layered and scalloped vermilion sealing wax, with a warm stamped flower.
        path=np.linspace(0.,2*math.pi,61);n=np.linspace(0.,1.,9)
        A,U=np.meshgrid(path,n,indexing='ij');rad=.056*(1.+.052*np.sin(7*A)+.032*np.sin(11*A+.6))*U
        wax=np.stack((rad*np.cos(A),-.023+rad*np.sin(A),.017+.009*(1-U**4)),-1)
        details.append(kit.sheet(wax,72,facing=(0,0,1)))
        for a in np.arange(7)*math.pi*2/7:
            petals=.016+.010*np.cos(path)
            x=petals*np.cos(a)+.0069*np.sin(path)*np.sin(a)
            y=-.023+petals*np.sin(a)-.0069*np.sin(path)*np.cos(a)
            details.append(kit.tube(np.column_stack([x,y,.030+.002*np.cos(path)]),.0021,6,112))
        self.actors=stage.mesh(self.program,kit.join([body_mesh(0),body_mesh(16)]))
        self.envelope=stage.mesh(self.program,kit.join(details))
        bowl=kit.lathe([[ (.03,-.087),(.102,-.084),(.135,-.066),(.197,-.012),(.215,.046),(.212,.055),(.199,.058),(.179,.004),(.140,-.035),(.05,-.045)]],48,192)
        rim=kit.lathe([[(.213,.040),(.216,.044),(.216,.051),(.211,.055)]],48,112)
        self.bowl=stage.mesh(self.program,kit.join([bowl,rim]))
        stack=[]
        for j,(w,angle) in enumerate(((.56,-6),(.52,3),(.49,-3))):
            board=kit.join([kit.box((0,0,0),(w,.025,.28),232),
                            kit.box((0,.041,0),(w-.025,.061,.26),272),
                            kit.box((0,.08,0),(w,.021,.28),232)])
            stack.append(kit.move(board,(0,j*.091-.074,0),angle))
        self.books=stage.mesh(self.program,kit.join(stack))
    def draw_action(self,lens,t,light,lamp,interval):
        a,b,action=interval
        u=(t-a)/(b-a)
        emergence=kit.smooth(0,.13,u)*(1.-kit.smooth(.88,1.,u))
        scale=.143*emergence
        if scale<.0005: return
        anchor=np.array([-.10,.009,.17]);matrix=pose(t,anchor,scale,action,u)
        kit.put(self.program,vp=lens.vp,eye=tuple(lens.pos),lamp=tuple(lamp),bones=matrix.astype('f4'),
                t=t,level=light,letterFold=0.,visibility=.85+.15*emergence)
        self.actors.render()
        obj={"meal":self.bowl,"steady":self.envelope,"carry":self.books}.get(action)
        if obj is not None: obj.render()

    def welcome(self,lens,t,light,lamp):
        if not 242.<t<255.: return
        u=(t-242.)/13.
        anchor=np.array([.48,.175,-.82])
        matrices=pose(t,anchor,.19,"welcome",u)
        # The smaller listener turns into the older correspondent's open arms
        # at the sill. Offset the scale about the soles, in world coordinates.
        matrices[16:32,:3,:]*=.73
        matrices[16:32,3,:3]=anchor+.73*(matrices[16:32,3,:3]-anchor)+[-.01,0,.045]
        kit.put(self.program,vp=lens.vp,eye=tuple(lens.pos),lamp=tuple(lamp),bones=matrices.astype('f4'),
                t=t,level=light,letterFold=0.,visibility=kit.smooth(242.,244.,t)*(1.-kit.smooth(253.,255.,t)))
        self.actors.render()

    def draw(self, lens, t, light, lamp):
        first,last=self.settings['present']
        if t<=first or t>=last:
            return
        emergence=kit.smooth(first,first+4.,t)*(1.-kit.smooth(last-5.,last,t))
        scale=self.settings['scale']*emergence
        if scale<.0001:
            return
        kit.put(self.program,vp=lens.vp,eye=tuple(lens.pos),lamp=tuple(lamp),
                bones=pose(t,np.asarray(self.settings['anchor']),scale).astype('f4'),
                t=t,level=light,letterFold=kit.smooth(72.78,73.5,t),visibility=.65+.35*emergence)
        farewell=1.-kit.smooth(58.9,61.6,t)
        if farewell>.001:
            self.program["visibility"].value=(.65+.35*emergence)*farewell
            self.actors.render()
        self.program["visibility"].value=.65+.35*emergence
        self.envelope.render()
