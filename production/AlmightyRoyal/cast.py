from pathlib import Path
import sys, numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "AlmightyProcession"))
from materials import city, shell, song, work
from PIL import ImageFont
from source import root

song.S_CHURCH._font = lambda size: ImageFont.truetype(
    str(root / "tools/mgl/type/jost-latin-500-normal.ttf"), size
)
city()
np.save(work / "beats.npy", song.BEATS)
for tag in ["pilgrim", "king"]:
    shell(tag)
print("Church, timeline and cast ready", flush=True)
