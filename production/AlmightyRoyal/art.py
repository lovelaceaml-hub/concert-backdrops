"""National flag cloth textures for the processional standards."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, subprocess
import numpy as np
from PIL import Image

work = Path("/private/tmp/almighty-regal")
# Sovereign states, grouped by region before shuffling them through the avenues.
regions = [
    "kr jp cn mn in id ph th vn kh la my sg bn lk np bt bd pk kz uz kg tj tm om qa bh ae sa jo lb tr am ge az il kw",
    "gh ng ke za et tz ug rw bi zm zw mw mz bw na sz ls ao cd cg cm ga gq ci sn gm gn gw sl lr bj tg bf ml ne td dj er mg mu sc cv st km ma tn dz eg mr",
    "gb ie fr it de es pt nl be lu ch at pl cz sk si hr ba rs me mk al gr bg ro hu md ua lt lv ee fi se no dk is mt cy ad li sm mc",
    "ca us mx gt bz hn sv ni cr pa cu jm ht do bs bb ag dm gd kn lc vc tt br ar uy py bo pe ec co ve gy sr cl",
    "au nz fj ws to vu sb pg ki tv nr pw mh fm",
]
codes = [code for group in regions for code in group.split()]
assert len(codes) == len(set(codes)) and len(codes) >= 150


def build():
    package = work / "flags/package"
    info = {r["code"]: r["name"] for r in json.loads((package / "country.json").read_text())}

    def one(code):
        src = package / "flags/4x3" / f"{code}.svg"
        dst = work / "flags" / f"{code}.png"
        if not dst.exists():
            js = "const fs=require('fs');const {Resvg}=require('@resvg/resvg-js');fs.writeFileSync(process.argv[2],new Resvg(fs.readFileSync(process.argv[1]),{fitTo:{mode:'width',value:384}}).render().asPng());"
            subprocess.run(["node", "-e", js, str(src), str(dst)], cwd=work / "svg", check=True)
        im = Image.open(dst).convert("RGB").resize((384, 288), Image.Resampling.LANCZOS)
        assert np.asarray(im).std() > 15, code
        return np.asarray(im)

    with ThreadPoolExecutor(6) as pool:
        atlas = np.stack(list(pool.map(one, codes)))
    np.save(work / "atlas.npy", atlas)
    (work / "countries.json").write_text(
        json.dumps([{"code": c, "name": info[c]} for c in codes], indent=2)
    )
    print(len(codes), "national flag textures", flush=True)


if __name__ == "__main__":
    build()
