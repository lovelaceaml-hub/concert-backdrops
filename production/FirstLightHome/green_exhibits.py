"""Dimensional exhibits based on the official ASEZ and WATV presentations."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import craft

REF = Path(__file__).parent / "award_materials"


def build(key):
    if key == "H2177":
        return apple_exhibit()
    if key != "H2184":
        im = Image.open(REF / ("apple.ref" if key == "H2177" else "unccd.ref")).convert("RGBA")
        if key == "H2177":
            im = im.crop((0, 0, im.width, round(im.height * 0.834)))
        e = craft.Exhibit(im)
        e.kind = key
        e.rect((0, 0, 1, 1), -0.13, 4)
        e.frame((0, 0, 1, 1), e.width * (0.050 if key == "H2268" else 0.025))
        e.rect((0.012, 0.012, 0.988, 0.988), 0.006, 5)
        return e, e.img
    # Rebuild the Green World trophy as a lathed sphere and a stepped plinth.
    # Coastlines are carried around the curved front, and the inscription is typeset.
    portrait = Image.open(REF / "green.ref").convert("RGB")
    atlas = Image.new("RGBA", (1400, 1700))
    tile = portrait.crop((391, 271, 537, 419)).resize((1080, 1080), Image.Resampling.LANCZOS)
    mask = Image.new("L", tile.size)
    ImageDraw.Draw(mask).ellipse((0, 0, 1079, 1079), fill=255)
    atlas.paste(tile, (160, 50), mask)
    draw = ImageDraw.Draw(atlas)
    draw.rounded_rectangle(
        (157, 1115, 1243, 1627), radius=20, fill="#18241b", outline="#bfa36f", width=9
    )
    draw.rectangle((218, 1210, 1182, 1560), fill="#d4bc77", outline="#fff1ba", width=7)
    font = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
    for s, y, sz in [
        ("GREEN WORLD AWARDS", 1280, 65),
        ("ENVIRONMENTAL BEST PRACTICE", 1390, 44),
        ("GOLD  •  2020", 1480, 54),
    ]:
        draw.text((700, y), s, font=ImageFont.truetype(font, sz), anchor="mm", fill="#2a271c")
    e = craft.Exhibit(atlas)
    e.img = atlas
    e.kind = key
    lat, lon = np.meshgrid(
        np.linspace(-np.pi / 2, np.pi / 2, 97), np.linspace(-np.pi, np.pi, 161), indexing="ij"
    )
    x = np.cos(lat) * np.sin(lon)
    y = np.sin(lat)
    z = np.cos(lat) * np.cos(lon)
    u = (700 + 540 * x) / 1400
    v = (590 - 540 * y) / 1700
    obj = e.point(u, v, 0.15 + z * 0.99, 7)
    e.quad(obj[:-1, :-1], obj[1:, :-1], obj[1:, 1:], obj[:-1, 1:])
    box = (157 / 1400, 1115 / 1700, 1243 / 1400, 1627 / 1700)
    e.frame(box, e.width * 0.028, 0.22)
    e.panel(box, 0.235)
    return e, atlas


def apple_exhibit():
    # The London citation and the apple with its gold plinth occupy separate depths.
    # The apple itself, including the dimple, lobes and stem, is free-standing geometry.
    scan = Image.open(REF / "apple.ref").convert("RGBA")
    scan = scan.crop((0, 0, scan.width, round(scan.height * 0.834))).resize(
        (1050, 1510), Image.Resampling.LANCZOS
    )
    atlas = Image.new("RGBA", (1872, 1580))
    atlas.alpha_composite(scan, (6, 23))
    img = ImageDraw.Draw(atlas)
    phi = np.linspace(-np.pi / 2, np.pi / 2, 129)
    theta = np.linspace(-np.pi, np.pi, 193)
    lat, lon = np.meshgrid(phi, theta, indexing="ij")
    v = np.sin(lat)
    r = np.cos(lat) * (1.0 + 0.15 * v) * (1.0 + 0.036 * np.cos(5 * lon) * (0.25 + 0.75 * v * v))
    y = v - 0.15 * np.exp(-(1.0 - v) * 13.0) + 0.07 * np.exp(-(1.0 + v) * 15.0)
    cx, cy = 1458, 940
    rx, ry = 322, 318
    coords = np.stack([cx + rx * r * np.sin(lon), cy - ry * y], axis=-1)
    # Draw the atlas silhouette for the constellation pass, independently of its surface.
    contour = np.vstack([coords[:, 48], coords[::-1, 144]])
    img.polygon([tuple(p) for p in contour], fill="#8eba48")
    img.line([(cx, cy - ry * 0.85), (cx + 21, cy - ry * 1.09)], fill="#403524", width=22)
    img.polygon(
        [(1084, 1232), (1785, 1232), (1835, 1295), (1835, 1500), (1059, 1500), (1059, 1295)],
        fill="#c7ac71",
    )
    img.rectangle((1105, 1335, 1790, 1470), fill="#e5cb83", outline="#6d5830", width=5)
    for s, ypos, size in [
        ("THE GREEN APPLE AWARDS", 1373, 38),
        ("INTERNATIONAL  •  GOLD  •  2018", 1426, 29),
    ]:
        font = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf", size
        )
        img.text((1448, ypos), s, font=font, anchor="mm", fill="#3c3522")
    e = craft.Exhibit(atlas)
    e.img = atlas
    e.kind = "H2177"

    def norm(x, y):
        return x / atlas.width, y / atlas.height

    board = (*norm(6, 23), *norm(1056, 1533))
    e.rect(board, -0.13, 4)
    e.frame(board, e.width * 0.012)
    e.rect((*norm(13, 31), *norm(1047, 1526)), 0.015, 5)
    mesh = e.point(
        coords[:, :, 0] / atlas.width,
        coords[:, :, 1] / atlas.height,
        0.26 + 0.72 * r * np.cos(lon),
        9,
    )
    e.quad(mesh[:-1, :-1], mesh[1:, :-1], mesh[1:, 1:], mesh[:-1, 1:])
    # Curved bronze stem fixed into its top dimple.
    s, k = np.meshgrid(np.linspace(0, 1, 12), np.linspace(0, 2 * np.pi, 24), indexing="ij")
    stem = e.point(
        (cx + 21 * s + 10 * np.cos(k)) / atlas.width,
        (cy - ry * (0.81 + 0.28 * s)) / atlas.height,
        0.26 + 0.023 * np.sin(k),
        3,
    )
    e.quad(stem[:-1, :-1], stem[1:, :-1], stem[1:, 1:], stem[:-1, 1:])
    base = (*norm(1059, 1260), *norm(1835, 1500))
    e.rect(base, 0.26, 5)
    e.frame(base, e.width * 0.012, 0.23)

    def vtx(x, y, z):
        return e.point(*norm(x, y), z, 2)

    e.quad(
        vtx(1059, 1260, 0.26), vtx(1835, 1260, 0.26), vtx(1785, 1232, -0.28), vtx(1084, 1232, -0.28)
    )
    return e, atlas
