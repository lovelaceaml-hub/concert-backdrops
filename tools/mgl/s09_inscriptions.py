"""Embossed cream glyphs on shallow curved surfaces, focused separately for projection."""
from pathlib import Path
import math
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import kit
from s09_reading import READING

VERT="""#version 330
uniform mat4 vp;uniform vec3 centre,side,above,front;uniform vec2 span;
in vec2 pt;out vec2 uv;
void main(){
    uv=vec2(pt.x,1.-pt.y);
    vec2 xy=(pt-.5)*span;
    vec3 p=centre+side*xy.x+above*xy.y+front*(.055*xy.x*xy.x/span.x-.042*xy.x);
    gl_Position=vp*vec4(p,1.);
}"""
FRAG="""#version 330
in vec2 uv;out vec4 o;uniform sampler2D print;uniform vec2 px;uniform vec3 colour;
uniform float rise,gone,t,hasName,level;
void main(){
    vec4 a=texture(print,uv);
    float form=smoothstep(-.045,.015,rise*1.09-uv.x);
    if(rise>=.999)form=1.;
    float face=a.r;
    float under=a.g*(1.-face);
    float ink=max(face,under*.93)*form*(1.-gone);
    if(ink<.002)discard;
    float slope=(texture(print,uv-px*vec2(.85,1.12)).r-texture(print,uv+px*vec2(.85,1.12)).r);
    float varnish=exp(-pow((uv.x-.36-.29*sin(.62*t))/.105,2.));
    vec3 ivory=vec3(1.80,1.56,1.12)*(.87+.12*level);
    vec3 c=mix(ivory,colour*1.28+vec3(.23,.14,.08),a.b*hasName);
    c+=vec3(.32,.23,.075)*slope+varnish*.10*abs(slope);
    c=mix(vec3(.002,.004,.009),c,face);
    o=vec4(c*ink,ink);
}"""

class Inscriptions:
    def __init__(self,stage,names,colors):
        self.stage=stage;self.names=names;self.colors=colors;self.cache={}
        c=stage.ctx;self.program=c.program(vertex_shader=VERT,fragment_shader=FRAG)
        strips=np.array([(x,y) for x in np.linspace(0,1,34) for y in (0,1)],'f4')
        self.vao=c.vertex_array(self.program,[(c.buffer(strips.tobytes()),'2f','pt')])

    def texture(self,i,j,page):
        key=(i,j)
        if key in self.cache:return self.cache[key]
        fontdir=Path(__file__).parent/'type'
        q=page["kind"]=="saying"; lmax=max(map(len,page["lines"]))
        size=min(page.get("sizeLimit") or (96 if q else 66),(1450 if q else 2115)/lmax)
        font=ImageFont.truetype(str(fontdir/'cormorant-garamond-latin-600-italic.ttf'),int(size*2))
        has_name=float(q and j==0)
        name_font=ImageFont.truetype(str(fontdir/'jost-latin-500-normal.ttf'),60)
        lines=page['lines']; widths=[font.getlength(l) for l in lines]
        label=self.names[i].upper();ls=13
        label_width=sum(name_font.getlength(v)+ls for v in label)-ls
        w=math.ceil(max(max(widths),label_width if has_name else 0))+60
        h=int(len(lines)*size*2*1.18+54+has_name*74)
        glyph=Image.new('L',(w,h));mask=Image.new('L',(w,h));pen=ImageDraw.Draw(glyph)
        if has_name:
            xx=(w-label_width)/2
            for letter in label:
                ImageDraw.Draw(mask).text((xx,1),letter,font=name_font,fill=255)
                pen.text((xx,1),letter,font=name_font,fill=255);xx+=name_font.getlength(letter)+ls
        for row,line in enumerate(lines):
            by=23+has_name*67+row*size*2*1.18
            pen.text((w/2,by),line,font=font,anchor='mt',fill=255)
        shadow=glyph.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(4.5))
        buf=Image.merge('RGB',(glyph,shadow,mask))
        tex=self.stage.ctx.texture((w,h),3,buf.tobytes());tex.build_mipmaps()
        tex.repeat_x=tex.repeat_y=False
        self.cache[key]=(tex,w,h,has_name)
        return self.cache[key]

    def draw(self,stage,lens,t,level):
        for i,group in enumerate(READING):
            for j,page in enumerate(group['pages']):
                start,full,fade,end=page['beat']
                if not start<=t<end:continue
                tx,w,h,name=self.texture(i,j,page);tx.use(0)
                x,y=page.get("anchor") or group['anchor']
                # Rake the face around a shallow arc. The rig moves with the actor's
                # reading station; the cue locks once the leading light arrives.
                rise=kit.smooth(start,full,t);gone=kit.smooth(fade,end,t)
                depth=max(2.0,lens.focus*.89);pitch=2.*depth*lens.tan/1080
                x+=(-11 if x<960 else 11)*(1.-rise)
                y+=8.*(1.-rise)
                centre=lens.pos+lens.f*depth+lens.r*(x-960)*pitch+lens.u*(540-y)*pitch
                kit.put(self.program,vp=lens.vp,centre=centre,side=lens.r,above=lens.u,front=-lens.f,
                        span=(w*.5*pitch,h*.5*pitch),px=(1/w,1/h),print=0,rise=rise,gone=gone,
                        colour=self.colors[i],level=level,t=t,hasName=name)
                self.vao.render(gl.TRIANGLE_STRIP)
                return
