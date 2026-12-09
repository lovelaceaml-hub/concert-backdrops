from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import re, html, json, subprocess as sp, hashlib
from PIL import Image

w = Path("/private/tmp/s10-honors")
w.mkdir(exist_ok=True)


def fetch(url, dest):
    if not dest.exists():
        sp.run(
            ["curl", "-fsSL", "--retry", "2", "--max-time", "35", url, "-o", str(dest)], check=True
        )
    return dest


def page(par):
    typ, i = par
    u = f"https://english.watv.org/awards/list.asp?id={typ}&page={i}"
    s = fetch(u, w / f"list-{typ}-{i}.html").read_bytes().decode("utf-8", "replace")
    rows = []
    for el in re.findall(
        r'<dl>\s*<dt><a href="(content.asp\?idx=\d+[^"]*)"><img src="([^"]*)".*?<dd><a[^>]*>(.*?)</a></dd>.*?class="nation">(.*?)</span>.*?</span>\s*(\d{4}-[\d-]+)',
        s,
        re.S,
    ):
        href, img, title, country, date = map(html.unescape, el)
        key = "A" + re.search(r"idx=(\d+)", href)[1]
        rows.append(
            dict(
                key=key,
                url="https://english.watv.org/awards/" + href,
                image=img,
                title=title,
                country=country,
                date=date,
            )
        )
    return rows


def official(i):
    u = f"https://award.watv.org/en/award/{i}"
    s = fetch(u, w / f"{i}.html").read_text()
    j = json.loads(re.search('id="__NUXT_DATA__">(.*?)</script>', s).group(1))
    o = next(x for x in j if type(x) == dict and "awardDt" in x)
    pic = j[j[o["awardees"]][0]]
    return dict(
        key="H" + str(i),
        url=u,
        title=j[o["title"]],
        country=j[o["countryNm"]],
        date=j[o["awardDt"]],
        image=j[pic["imageUrl"]],
    )


def asset(row):
    try:
        p = fetch(row["image"], w / (row["key"] + ".ref"))
        im = Image.open(p)
        im.load()
        row["hash"] = hashlib.sha256(p.read_bytes()).hexdigest()
        return row
    except Exception as exc:
        print(str(exc)[:90], flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as ex:
        heroes = list(
            ex.map(official, [2246, 19, 63, 745, 758, 2177, 2184, 2268, 1612, 2573, 2655])
        )
        pages = list(
            ex.map(
                page,
                [(2, i) for i in [2, 5, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]]
                + [(1, 41), (3, 35), (3, 45), (1, 18)],
            )
        )
        pool = []
        seen = set()
        for i in range(12):
            for pg in pages:
                if i < len(pg) and pg[i]["key"] not in seen:
                    pool.append(pg[i])
                    seen.add(pg[i]["key"])
        raw = list(ex.map(asset, heroes + pool[:148]))
    rec = []
    imgs = set()
    for r in raw:
        if r and r["hash"] not in imgs:
            rec.append(r)
            imgs.add(r["hash"])
    assert len(rec) >= 110, len(rec)
    (w / "catalog.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(
        len(rec),
        "distinct records and objects",
        [(r["key"], r["title"]) for r in heroes],
        flush=True,
    )
