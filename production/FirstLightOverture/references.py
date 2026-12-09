from pathlib import Path
import json, re, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw

w = Path("/private/tmp/s10-overture/references")
w.mkdir(exist_ok=True)
h = Path("/private/tmp/s10-honors")
records = json.loads((h / "catalog.json").read_text())
assets = {}
for r in records:
    if not r["key"].startswith("H"):
        continue
    html = (h / (r["key"][1:] + ".html")).read_text()
    j = json.loads(re.search('id="__NUXT_DATA__">(.*?)</script>', html)[1])
    obj = next(v for v in j if type(v) == dict and "awardDt" in v)
    urls = [
        s
        for s in j
        if type(s) == str
        and s.startswith("https://ws2.watv.org/")
        and s.rsplit(".", 1)[-1].lower() in ("png", "jpg", "jpeg", "webp")
    ]
    for i, u in enumerate(dict.fromkeys(urls)):
        assets[r["key"] + "-" + str(i)] = u
for key, file in [
    ("KOR", "award_korea1_v241121@2x.jpg"),
    ("KOR2", "award_korea2_v241121@2x.jpg"),
    ("KOR3", "award_korea3_v241121@2x.jpg"),
    ("BRA", "award_brazil1@2x.png"),
    ("US", "award_us_group@2x.png"),
    ("PER", "award_peru1@2x.png"),
]:
    assets[key] = "https://watv.org/wp-content/themes/watv/images/" + file


def get(row):
    key, url = row
    p = w / (key + ".ref")
    if not p.exists():
        sp.run(["curl", "-fsSL", "--retry", "2", "--max-time", "20", url, "-o", str(p)], check=True)
    with Image.open(p) as im:
        return key, im.size


with ThreadPoolExecutor(6) as pool:
    sizes = list(pool.map(get, assets.items()))
sheet = Image.new("RGB", (5 * 170, (len(sizes) + 4) // 5 * 129), "#5c5864")
draw = ImageDraw.Draw(sheet)
for i, (key, size) in enumerate(sizes):
    im = Image.open(w / (key + ".ref")).convert("RGBA")
    im.thumbnail((158, 99))
    x = i % 5 * 170
    y = i // 5 * 129
    sheet.paste(im, (x, y), im)
    draw.text((x, y + 99), key + " " + str(size))
sheet.save(w / "refs.jpg")
print(sizes)
