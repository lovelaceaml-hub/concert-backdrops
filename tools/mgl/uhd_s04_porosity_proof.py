"""Prototype the recovered light-figure reference without changing the active Song 4 render source."""
from pathlib import Path
import sys

source = Path(sys.argv[1])
code = source.read_text()
replacements = [
    ("uniform vec3 realEye; uniform float t,mirror,pxScale,light;",
     "uniform vec3 realEye,castHue; uniform float t,mirror,pxScale,light;"),
    (" float edge=pow(clamp(1.-abs(dot(N,V)),0.,1.),8.);",
     " float view=abs(dot(N,V));\n float edge=pow(clamp(1.-view,0.,1.),2.7);"),
    (" float graphite=float(joint==2 && kind==2)*.14;",
     " float head=float(joint==2), shoulder=float(joint==0 || joint==3 || joint==6);"),
    (" float rose=hem*(.04+.26*pow(lace,3.))+.038*hand+.38*tailoring+.014*face+.035*graphite;\n float power=.0008+1.40*edge+rose+.105*smoothstep(.989,1.,pin);",
     " float anchor=.18*head+.15*shoulder+.31*hand+.08*face;\n float seam=hem*(.06+.19*pow(lace,3.))+.17*tailoring;\n float trace=pow(.5+.5*cos(st.y*37.+6.*sin(7.*st.x)),9.);\n float aperture=smoothstep(.12,.58,.69*phase+.31*trace);\n float power=(.115+.62*edge+anchor+seam+.15*trace)*aperture;\n w+=N*(.002+.011*pin)+vec3(0.,.006*sin(t*.68+phase*6.283),0.);"),
    (" float radius=(.0021+.0034*pin+.012*flare)*(1.+.16*hand);",
     " float radius=(.0024+.0052*pin+.007*flare)*(1.+.15*hand);"),
    (" radiance=mix(vec3(1.13,.79,.42),vec3(1.68,1.52,1.28),.25+.75*pin)\n          *light*power*coverage*(.56+1.2*pin)*pulse;",
     " radiance=mix(castHue,vec3(1.84,1.68,1.64),.24+.58*pin)\n          *light*power*coverage*(.65+1.13*pin)*pulse;"),
    ("pxScale=target.height/(2.*lens_values['tanfov']))",
     "pxScale=target.height/(2.*lens_values['tanfov']),\n                        castHue=(.83,.58,1.37) if i else (1.38,.67,.65))"),
]
for before, after in replacements:
    if code.count(before) != 1:
        raise SystemExit("The Song 4 source does not match this experiment's pinned revision.")
    code = code.replace(before, after)
source.write_text(code)
