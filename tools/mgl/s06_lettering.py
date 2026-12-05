"""Lettering carried by the air just above the wheat, with the curve of a bowed ear."""
import numpy as np

import lettering


def world_vertex(source):
    # Keep the kit's pen, grain gathering and word-by-word easing. Project the
    # resulting strokes and their loose grains through the same world surface.
    return source.replace("void main(){", "void placeGlyph(){", 1) + """
uniform mat4 sheet;
uniform float inField;
void main(){
 placeGlyph();
 if(inField>.5){
  vec2 p=gl_Position.xy;
  float bend=.07*p.x*p.x-.035*p.y;
  vec4 onField=sheet*vec4(p,bend,1.);
  vec2 drift=onField.xy/max(.02,onField.w)-p;
  // The wind carries the sheet along with the camera. Keep the whole thought inside the safe area.
  p+=.14*clamp(drift,vec2(-.37,-.22),vec2(.37,.22));
  p.y+=.014*(1.-p.x*p.x);
  gl_Position=vec4(p,0.,1.);
 }
}
"""


class FieldLetters(lettering.Lettering):
    def __init__(self,stage):
        super().__init__(stage)
        self.quad.release()
        self.p_piece.release()
        self.p_grain.release()
        # A little light on the upturned lip of the cream stroke. Preserve its opaque core.
        frag = lettering.PIECE_FRAG.replace("void main(){", "void ink(){", 1) + """
uniform float inField; uniform vec3 reflected;
void main(){
 ink();
 if(inField>.5 && picture==0 && o.a>.01){
  vec2 texel=1./vec2(textureSize(tex,0));
  float face=texture(tex,uv).r;
  float ridge=clamp(face-texture(tex,uv+texel*vec2(-1.,1.)).r,0.,1.);
  o.rgb+=reflected*ridge*alpha*.30;
 }
}
"""
        self.p_piece=self.ctx.program(vertex_shader=world_vertex(lettering.PIECE_VERT),fragment_shader=frag)
        self.p_grain=self.ctx.program(vertex_shader=world_vertex(lettering.GRAIN_VERT),fragment_shader=lettering.GRAIN_FRAG)
        self.quad=self.ctx.vertex_array(self.p_piece,[])

    def field(self,lens,reference,distance,colour):
        world=np.eye(4)
        world[:3,0]=reference.r*reference.tan*reference.aspect*distance
        world[:3,1]=reference.u*reference.tan*distance
        world[:3,2]=reference.f*distance
        world[:3,3]=reference.pos+reference.f*distance
        lens_projection=np.frombuffer(lens.vp,dtype="f4").reshape(4,4).T
        sheet=(lens_projection@world).T.astype("f4").tobytes()
        for program in (self.p_piece,self.p_grain):
            program["inField"].value=1.
            program["sheet"].write(sheet)
        self.p_piece["reflected"].value=tuple(colour)

    def screen(self):
        self.p_piece["inField"].value=0.
        self.p_grain["inField"].value=0.
