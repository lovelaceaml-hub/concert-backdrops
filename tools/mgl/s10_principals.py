"""Satin, carved amber and spun-metal contours underneath the string players' light."""

import numpy as np
import kit


def shell(rings, material, centre=(0, 0, 0), sides=32):
    """Stack elliptical sections. Each ring gives height, two radii and chin offset."""
    theta = np.linspace(0, 2 * np.pi, sides + 1)
    rows = [[(rx*np.cos(a), y, z+rz*np.sin(a)) for a in theta] for y, rx, rz, z in rings]
    return kit.sheet(np.array(rows) + centre, material)


def ellipsoid(centre, radii, material, direction=None):
    latitude = np.linspace(-np.pi/2 + .002, np.pi/2 - .002, 17)
    rx, ry, rz = radii
    mesh, triangles = shell([(ry*np.sin(a), rx*np.cos(a), rz*np.cos(a), 0)
                             for a in latitude], material)
    if direction is not None:
        y = kit.unit(direction)
        x = kit.unit(np.cross(y, [0, 0, 1] if abs(y[2]) < .9 else [1, 0, 0]))
        basis = np.column_stack((x, y, np.cross(x, y)))
        mesh[:, :3] = mesh[:, :3] @ basis.T
        mesh[:, 3:6] = mesh[:, 3:6] @ basis.T
    mesh[:, :3] += centre
    return mesh, triangles


def seated_player(instrument='violin'):
    coat, silk, head, hair, cuffs, hand, violin = range(7)
    elements = [shell([(.46,.215,.146,0),(.57,.211,.145,0),(.74,.209,.145,0),
                       (.91,.213,.145,0),(1.01,.216,.144,0),(1.068,.178,.122,0),
                       (1.108,.058,.056,0)], coat),
                shell([(1.087,.042,.040,0),(1.13,.053,.050,.005),(1.146,.065,.062,.012)], silk),
                shell([(1.115,.018,.024,.042),(1.126,.048,.055,.032),(1.155,.072,.077,.016),
                       (1.2,.087,.091,.005),(1.247,.088,.096,.001),(1.284,.071,.077,-.003),
                       (1.309,.043,.048,-.008),(1.318,.003,.004,0)], head),

                ellipsoid((0,1.198,.099),(.017,.025,.023),head)]
    # Strands follow the skull from the temples to the nape, tapering into the coat.
    for angle in np.linspace(-3.45,.45,23):
        path=[]
        for u in np.linspace(.03,1.,16):
            polar=.09+u*(1.48+.48*max(0.,-np.sin(angle)))
            twist=angle-.23*(1.-u)**2
            path.append((.091*np.sin(polar)*np.cos(twist),
                         1.214+.106*np.cos(polar),
                         .003+.093*np.sin(polar)*np.sin(twist)))
        elements.append(kit.tube(path,.0042,6,hair))
    def link(a, b, width, depth, material):
        a, b = np.array(a), np.array(b)
        elements.append(ellipsoid((a+b)/2, (width, np.linalg.norm(b-a)*.54, depth), material, b-a))
    for sign in (-1, 1):
        hip, knee, ankle = (sign*.10,.53,0),(sign*.125,.50,.42),(sign*.125,.05,.45)
        link(hip,knee,.083,.082,coat)
        link(knee,ankle,.054,.063,coat)
        elements.append(ellipsoid((sign*.125,.04,.50),(.05,.038,.108),hair))
        brow = [(sign*x,y,z) for x,y,z in [(.017,1.233,.093),(.041,1.236,.086),(.067,1.229,.070)]]
        elements.append(kit.tube(brow,.0028,7,hair))
    poses = {
        'violin': [((-.36,.84,.22),(-.38,.99,.47)),((.37,.86,.20),(.13,1.06,.36))],
        'cello': [((-.33,.90,.16),(-.03,1.29,.24)),((.42,.80,.22),(.36,.62,.50))],
        'trumpet': [((-.30,.90,.18),(-.05,1.16,.34)),((.30,.90,.18),(.05,1.16,.34))],
        'harp': [((-.28,.90,.24),(.06,.92,.60)),((.33,.92,.22),(.17,1.05,.50))],
    }
    for sign, (elbow, wrist) in zip((-1,1),poses[instrument]):
        link((sign*.194,1.035,0),elbow,.066,.06,coat)
        link(elbow,wrist,.055,.05,cuffs if sign == 1 else coat)
        elements.append(ellipsoid(wrist,(.035,.043,.032),hand if sign==1 else silk))
    if instrument != 'violin':
        return kit.join(elements)
    axis = kit.unit((-.52,-.10,.85))
    centre = np.array([-.16,1.07,.16]) + axis*.19
    across = kit.unit((.85,0,.52))
    normal = kit.unit(np.cross(axis,across))
    u = np.linspace(-1,1,33)
    outline = .095*np.sqrt(np.maximum(.0001,1-u*u))*(1-.38*np.exp(-(u/.24)**2))
    theta = np.linspace(0,2*np.pi,49)
    belly = (centre + u[:,None,None]*.184*axis
             + outline[:,None,None]*np.cos(theta)[None,:,None]*across
             + np.sqrt(np.maximum(.0001,1-u*u))[:,None,None]*.025*np.sin(theta)[None,:,None]*normal)
    elements.append(kit.sheet(belly,violin))
    elements.append(kit.tube([centre+axis*.13,centre+axis*.46],.011,12,violin))
    return kit.join(elements)


def standing_conductor():
    coat=shell([(.49,.237,.160,0),(.88,.228,.156,0),(1.34,.219,.154,0),
                (1.45,.21,.14,0),(1.50,.06,.053,0)],0)
    neck=ellipsoid((0,1.49,0),(.052,.083,.052),2)
    head=ellipsoid((0,1.60,0),(.089,.114,.094),2)
    pieces=[coat,neck,head]
    for side in (-1,1):
        pieces.append(ellipsoid((side*.10,.45,0),(.064,.43,.067),0))
        pieces.append(ellipsoid((side*.10,.04,.055),(.050,.033,.11),3))
    return kit.join(pieces)


def chorister(pose):
    """A ribbed silk mantle, neck, face and articulated songbook silhouette."""
    angle = np.linspace(0,2*np.pi,65)
    rings = [(.035,.32,.25),(.11,.325,.247),(.57,.235,.174),(.96,.216,.150),
             (1.13,.215,.148),(1.32,.221,.148),(1.405,.225,.144),(1.455,.071,.071)]
    body=[]
    for y,rx,rz in rings:
        flute=1.+.085*max(0.,1.-y/.90)**2*np.cos(12*angle+.44*y)
        body.append(np.column_stack((rx*flute*np.cos(angle),np.full_like(angle,y),rz*flute*np.sin(angle))))
    pieces=[kit.sheet(np.asarray(body),0),
            ellipsoid((0,1.458,.005),(.05,.087,.047),2),
            shell([(1.472,.027,.042,.032),(1.503,.067,.068,.021),(1.566,.082,.084,.009),
                   (1.615,.085,.088,0),(1.654,.063,.071,-.006),(1.678,.002,.003,-.011)],2),
            ellipsoid((0,1.57,.093),(.015,.023,.023),2)]
    for sign in (-1,1):
        shoulder=np.array([sign*.19,1.375,0]);elbow=np.array([sign*.266,1.115,.055])
        wrist=np.array([sign*(.139 if pose==0 else .048),1.07 if pose==0 else .96,.263 if pose==0 else .18])
        for a,b,r in [(shoulder,elbow,.065),(elbow,wrist,.047)]:
            pieces.append(ellipsoid((a+b)/2,(r,np.linalg.norm(a-b)*.55,r*.91),0,b-a))
        pieces.append(ellipsoid(wrist,(.032,.045,.026),2))
        if pose==0:
            spine=np.array([0,1.07,.335]); right=np.array([sign*.157,0.,-.050])
            up=np.array([0,.17,.091])
            pieces.append(kit.quad(spine,spine+right,spine+right+up,spine+up,6))
    return kit.join(pieces)


VERT = """#version 330
in vec3 pos,nrm; in float mat; in vec4 fa,fb,fc;
uniform mat4 vp; uniform float t,mirror;
out vec3 normal,world; flat out float surface,colour,role; out vec3 local;
mat3 yaw(float a){float c=cos(a),s=sin(a);return mat3(c,0,-s,0,1,0,s,0,c);}
mat3 pitch(float a){float c=cos(a),s=sin(a);return mat3(1,0,0,0,c,s,0,-s,c);}
void main(){
 vec3 q=pos,n=nrm; role=fc.y; surface=mat; colour=fb.z; local=pos;
 float cue=smoothstep(19.4,21.8,t)*(1.-smoothstep(25.9,28.,t));
 float ans=smoothstep(21.9,23.7,t)*(1.-smoothstep(26.4,28.5,t));
 if(abs(role)>.5 && mat>1.5 && mat<3.5 && pos.y>1.10){
   float nod=smoothstep(23.5,24.1,t)*(1.-smoothstep(24.2,25.1,t));
   mat3 R=pitch(role<0.?.32*nod:0.)*yaw(role*.89*(role>0.?cue:ans));
   vec3 pivot=vec3(0,1.115,.005);q=pivot+R*(q-pivot);n=R*n;
 }
 if(abs(role)>.5 && (mat==4.||mat==5.)){
   vec3 pivot=vec3(.37,.86,.20);mat3 R=pitch(role>0.?-.92*cue:-.30*ans);
   q=pivot+R*(q-pivot);n=R*n;
 }
 float breathing=.008*sin(t*1.9+fb.y)*smoothstep(.82,1.42,q.y);
 q.y+=breathing;
 q.x+=(.007*sin(t*.72+fb.y)+.005*sin(t*.45+fb.y*1.3))*q.y;
 world=fa.xyz+yaw(fa.w)*q*fb.x;normal=yaw(fa.w)*n;
 gl_Position=vp*vec4(world.x,world.y*mirror,world.z,1);
}"""
FRAG = """#version 330
uniform vec3 eye,nine[10];uniform float level,fade,t;
in vec3 normal,world,local; flat in float surface,colour,role; out vec4 pixel;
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
 vec3 v=normalize(eye-world),n=normalize(normal);
 if(dot(n,v)<0.)n=-n;
 vec3 key=normalize(vec3(-.48,.76,.38));
 float diffuse=.12+.88*max(0.,dot(n,key));
 float rim=pow(1.-abs(dot(n,v)),2.5);
 vec3 dye=nine[int(colour+.5)];
 vec3 base=mix(vec3(.095,.138,.20),dye,.16);
 if(surface==1.||surface==5.)base=vec3(.45,.28,.125);
 if(surface==2.)base=mix(vec3(.37,.31,.36),dye,.13);
 if(surface==3.)base=vec3(.17,.106,.062);
 if(surface==6.)base=mix(vec3(.22,.049,.009),vec3(.54,.19,.033),.5+.5*sin(92.*local.z+8.*sin(15.*local.x)));
 vec3 h=normalize(v+key);float spec=pow(max(dot(h,n),0.),surface==6.?42.:18.);
 bool cloth=surface==0.;
 vec3 lit=base*(.42+.58*diffuse)*(.86+level*.37)
          + vec3(.63,.46,.28)*spec*(cloth?.016:.23) + (dye*.24+vec3(.50,.34,.20))*rim;
 // Fine metal threads wrap the shadow side too. fwidth fades fine
 // engraving into the surface when it is smaller than a screen pixel.
 float around=atan(local.z-.004,local.x)*1.91;
 float strand=around+.7*sin(4.*local.y)+local.y*7.;
 float aa=max(.04,fwidth(strand));
 float line=(1.-smoothstep(.035,.035+aa,abs(fract(strand+.5)-.5)))/(1.+3.*aa);
 lit+=mix(dye,vec3(.95,.76,.50),.40)*line*(cloth?.075*rim:.12+.30*rim);
 float grazing=pow(1.-max(dot(n,v),0.),3.8);
 vec3 hem=mix(vec3(1.,.62,.26),vec3(.68,.80,1.),.22+.26*max(0.,n.y));
 lit+=hem*grazing*(.62+level*.40);
 // Strings, bows and songbooks keep solid surfaces so the gesture reads through the light.
 if(surface!=6.){
   float edge=1.-smoothstep(.055,.39,abs(dot(n,v)));
   vec2 speck=stellarField(local,n,t);
   float filigree=line*smoothstep(.16,.91,speck.y)*.26;
   float strength=edge*(.40+1.65*speck.x)+speck.x*smoothstep(.45,.96,speck.y)*(.46+.87*edge)+filigree;
   vec3 champagne=mix(vec3(1.42,.79,.38),vec3(1.10,1.09,.99),.27+.56*speck.x);
   if(cloth) {
     // Soft fill across the tunic. The heaviest glints stay near its silhouette.
     lit+=champagne*(.22*strength*edge+.032*speck.x)*(.56+.42*level);
   } else {
     lit+=champagne*strength*(.24+.26*level)+dye*.06*edge;
   }
 }
 pixel=vec4(lit*fade,length(eye-world));
}"""


class ForgedHearts:
    """Two cambered metal shells, using the campaign mark's actual outer curves."""

    def __init__(self, stage, centre, right, up, forward, height):
        from p3d import brand
        pieces = []
        for index, (tip, lobes) in enumerate([(.5, (False, True)), (-.5, (True, False))]):
            edge = brand.to_logo_units(brand.heart_outline((tip, 0), lobes=lobes))
            hub = brand.to_logo_units((tip, 1.0))
            tilt = .003 if index else .012
            sections = []
            coords = []
            for u in np.linspace(.001, 1., 19):
                xy = hub + (edge - hub) * u
                relief = (.025 * u**4 + tilt) * height
                sections.append(centre + (xy[:, :1] * right + xy[:, 1:] * up) * height + relief * forward)
                coords.append(xy)
            pieces.append(kit.sheet(sections, index, uv=np.asarray(coords)))
        self.program = stage.ctx.program(vertex_shader="""#version 330
            in vec3 pos,nrm; in vec2 st; in float mat; uniform mat4 vp; uniform float mirror;
            out vec2 brandXY; out vec3 normal; flat out float side;
            void main(){brandXY=st; normal=nrm; side=mat;
                gl_Position=vp*vec4(pos.x,pos.y*mirror,pos.z,1.);}""",
            fragment_shader="""#version 330
            in vec2 brandXY; in vec3 normal; flat in float side;
            uniform float front,fade; out vec4 pixel;
            void main(){
                float coverage=1.-smoothstep(front-.065,front+.025,brandXY.y+.5);
                float a=coverage*fade;
                vec3 rose=mix(vec3(.34,.024,.071),vec3(.83,.095,.17),brandXY.y+.5);
                vec3 gold=mix(vec3(.55,.16,.018),vec3(.97,.61,.14),brandXY.y+.5);
                vec3 dye=mix(rose,gold,side);
                float reflectance=.76+.24*abs(dot(normalize(normal),normalize(vec3(-.4,.55,.8))));
                pixel=vec4(dye*reflectance*a,a);}""")
        self.mesh = stage.mesh(self.program, kit.join(pieces))

    def draw(self, lens_values, t, shapes):
        progress = float(kit.smooth(shapes['heart_at']+shapes['heart_takes']-.6,
                                    shapes['heart_at']+shapes['heart_takes']+shapes['heart_spread']+1.1, t))
        fade = 1. - float(kit.smooth(shapes['mark_at'], shapes['card_at']+1.1, t))
        if progress > 0 and fade > 0:
            kit.put(self.program, **lens_values, front=progress*1.14-.065, fade=fade)
            self.mesh.render()
