"""Lit lettering in the garden's upper air, shaped from the approved campaign copy."""
from dataclasses import dataclass
import math

import moderngl as gl
import numpy as np
import kit


VERT = """#version 330
uniform mat4 vp;
uniform vec3 centre,right,down;
uniform vec4 rect;
out vec2 uv;
out float cameraDepth;
void main(){
    const vec2 corners[6]=vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),
                                  vec2(0,0),vec2(1,1),vec2(0,1));
    uv=corners[gl_VertexID];
    vec2 at=rect.xy+uv*rect.zw;
    gl_Position=vp*vec4(centre+at.x*right+at.y*down,1.);
    cameraDepth=gl_Position.w;
}
"""

FRAG = """#version 330
uniform sampler2D glyph,setDepth;
uniform vec2 glyphRange;
uniform vec3 ink,accent;
uniform float progress,opacity,glint;
in vec2 uv;
in float cameraDepth;
out vec4 pixel;
void main(){
    float depth=texelFetch(setDepth,ivec2(gl_FragCoord.xy),0).a;
    float visible=smoothstep(-.015,.035,depth-cameraDepth);
    vec2 masks=texture(glyph,uv).rg;
    float letterX=(uv.x-glyphRange.x)/max(.001,glyphRange.y-glyphRange.x);
    float head=mix(-.09,1.10,progress);
    float reveal=1.-smoothstep(head-.07,head,letterX);
    float edge=exp(-100.*abs(head-.045-letterX))*glint*(1.-progress);
    float alpha=masks.r*opacity*reveal*visible;
    float shade=masks.g*.65*opacity*reveal*visible*(1.-alpha);
    pixel=vec4(alpha*mix(ink,accent,edge)+shade*vec3(.003,.006,.018),alpha+shade);
}
"""


@dataclass
class Beat:
    text: str
    kind: str
    start: float
    fade: float
    end: float
    reference: object = None
    texture: object = None


class Inscription:
    rise = .78
    exit = .48

    def __init__(self, spec, colour, campaign):
        self.spec = spec
        self.accent = tuple((int(colour[i:i+2],16)/255.)**2.2 for i in (1,3,5))
        self.bounce = self.accent
        name = spec["id"]
        cue = campaign["edit"][name]
        phrases = campaign["phrases"][name]
        self.beats = [Beat(line,"spoken",start,fade,fade+self.exit)
                      for line,(start,fade) in zip(phrases,cue["phrases"],strict=True)]
        start,fade = cue["meaning"]
        self.beats.append(Beat(" ".join(campaign["meanings"][name]),"meaning",start,fade,fade+self.exit))
        for beat in self.beats:
            if math.ceil(beat.fade*60)-math.ceil((beat.start+self.rise)*60)<240:
                raise ValueError(f"{name}: {beat.text} holds for under four full seconds")
        if self.beats[-1].start-self.beats[-2].end<2.:
            raise ValueError(f"{name} needs an unobstructed gesture between quote and meaning")
        self.start=self.beats[0].start
        self.end=self.beats[-1].end

    def prepare(self,letters,lens_at):
        self.label=self.image(letters,self.spec["id"].upper(),"sans-medium",32.,820.,.20)
        for beat in self.beats:
            beat.reference=lens_at((beat.start+beat.fade)*.5,letters.aspect,(0,0))
            font="serif-italic" if beat.kind=="spoken" else "serif"
            beat.texture=self.image(letters,beat.text,font,110. if beat.kind=="spoken" else 69.,1500.)

    @staticmethod
    def image(letters,text,font,size,max_width,tracking=0.):
        face=letters.font(font,size)
        estimate=face.getlength(text)/letters.k+tracking*size*len(text)
        size*=min(1.,max_width/max(estimate,.01))
        piece,_=letters.word(text,font,size,track=tracking)
        ys,xs=np.where(piece["cover"]>.12)
        return (piece["tex"],piece["w"],piece["h"],(xs.min()+xs.max())/(2*letters.k),
                (ys.min()+ys.max())/(2*letters.k),(xs.min()/(piece["w"]*letters.k),xs.max()/(piece["w"]*letters.k)))

    def current(self,t):
        return next((beat for beat in self.beats if beat.start<=t<beat.end),None)

    def presence(self,t):
        beat=self.current(t)
        return (float(kit.smooth(beat.start,beat.start+self.rise,t)*(1-kit.smooth(beat.fade,beat.end,t)))
                if beat else 0.)

    @staticmethod
    def rail(lens,x,y):
        depth=min(lens.focus*.68,5.6)
        scale=2.*depth*lens.tan/1080
        centre=lens.pos+depth*lens.f+scale*((x-540*lens.aspect)*lens.r+(540-y)*lens.u)
        return centre,scale

    def pose(self,lens,t):
        beat=self.current(t)
        if not beat:
            return None
        # Each inscription occupies a tilted plane above the action. The dolly rig
        # carries it partway through the camera move, retaining the nearer rail's parallax.
        x=958.
        y=210. if beat.kind=="spoken" else 203.
        centre,scale=self.rail(lens,x,y)
        fixed,_=self.rail(beat.reference,x,y)
        delta=fixed-centre
        centre+=lens.r*scale*58.*np.tanh(float(delta@lens.r)/(290.*scale))
        centre+=lens.u*scale*28.*np.tanh(float(delta@lens.u)/(180.*scale))
        centre+=lens.f*.12*np.tanh(float(delta@lens.f)/.75)
        across=kit.unit(lens.r+self.spec["yaw"]*1.05*lens.f+.018*lens.u)
        down=-kit.unit(np.cross(across,lens.f))
        return centre,across*scale,down*scale

    def draw(self,stage,lens,t,program,quad):
        beat=self.current(t)
        if not beat:
            return
        centre,right,down=self.pose(lens,t)
        enter=float(kit.smooth(beat.start,beat.start+self.rise,t))
        leave=float(kit.smooth(beat.fade,beat.end,t))
        # The crest gathers once on the first utterance; the finished word is quiet cream.
        sheen=float(self.spec["id"]=="gratitude" and beat is self.beats[0])
        ink=(1.21,1.005,.74) if beat.kind=="spoken" else (1.075,.95,.79)
        right*=.983+.017*enter
        common=dict(vp=lens.vp,centre=tuple(centre),right=tuple(right),down=tuple(down),
                    glyph=0,setDepth=1,accent=self.accent,opacity=1.-leave)
        stage.hdr.use(1)
        def paint(image,y,colour,reveal,glint):
            tex,w,h,mx,my,bounds=image
            tex.use(0)
            kit.put(program,**common,rect=(-mx,y-my,w,h),glyphRange=bounds,ink=colour,
                    progress=reveal,glint=glint)
            quad.render(gl.TRIANGLES,vertices=6)
        if beat.kind=="spoken":
            paint(self.label,-94.,(1.03,.81,.56),min(1.,enter*1.65),0.)
        paint(beat.texture,11.*(1.-enter)-4.*leave,ink,enter,sheen)
