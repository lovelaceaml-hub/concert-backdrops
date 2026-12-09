"""Build the foreground geometry and engraved ink from the church's master exhibit scans."""

from pathlib import Path
import sys

import moderngl as gl
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
sys.path.extend([str(here.parent / "FirstLightOverture"), str(here.parent / "FirstLightJerusalem")])
import award_surfaces
import craft
from award_surfaces import cv2


def stroke_coverage(density):
    """Recover smooth closed stroke contours, including counters, from a registered ink channel."""
    density = cv2.GaussianBlur(density.astype("f4"), (0, 0), 0.45)
    scale = 4
    field = cv2.resize(density, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    outlines, _ = cv2.findContours(np.uint8(field > 0.37), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    curves = [cv2.approxPolyDP(c, 0.77, True) for c in outlines if cv2.contourArea(c) >= 3]
    ink = np.zeros(field.shape, "u1")
    cv2.drawContours(ink, curves, -1, 255, cv2.FILLED, cv2.LINE_AA)
    return ink.astype("f4") / 255


def citation_plate():
    # This is the 2015 Group Citation. Map its twin phoenixes, actual Hangul and both
    # official stamps to the slate of the existing carved frame, in register with the flag.
    scan = (
        np.asarray(
            Image.open(craft.REF / "KOR3.ref").convert("RGB").crop((74, 77, 383, 531)), dtype="f4"
        )
        / 255
    )
    r, g, b = scan.transpose(2, 0, 1)
    neutral = np.clip((0.86 - np.maximum(r, np.maximum(g, b))) / 0.63, 0, 1)
    red = np.clip((r - g) * 2.2, 0, 1)
    gold = np.clip((np.minimum(r, g) - b) * 2.8, 0, 1)
    letters, seal, foil = map(stroke_coverage, (neutral, red, gold))
    y, x = np.indices(letters.shape, dtype="f4")
    grain = 0.008 * np.sin(y * 1.51 + x * 0.031) + 0.012 * np.cos(y / 126 + x / 213)
    rgb = np.array([0.16, 0.185, 0.21], dtype="f4") + grain[:, :, None]
    for weight, colour in (
        (foil, [0.88, 0.74, 0.42]),
        (letters, [0.91, 0.912, 0.85]),
        (seal, [0.94, 0.36, 0.26]),
    ):
        rgb = rgb * (1 - weight[:, :, None]) + np.array(colour, dtype="f4") * weight[:, :, None]
    return Image.fromarray(np.uint8(np.clip(rgb * 255, 0, 255))).convert("RGBA")


def document_material(im):
    plate = award_surfaces.plate(im)
    raw = np.asarray(im.convert("RGB"))
    # Trace printed edges where ink is surrounded by paper. Preserve the documented pigment
    # and registration, including low-contrast lettering too faint to classify as vector ink.
    if max(raw.shape[:2]) > 950:
        return plate
    luminance = cv2.cvtColor(raw, cv2.COLOR_RGB2GRAY).astype("f4") / 255
    paper = cv2.morphologyEx(luminance, cv2.MORPH_CLOSE, np.ones((9, 9), "u1"))
    density = np.clip((paper - luminance - 0.045) * 2.45, 0, 1) * (paper > 0.68)
    ink = stroke_coverage(density)
    detail = cv2.resize(ink, plate.size, interpolation=cv2.INTER_AREA)
    rgb = np.array(plate.convert("RGB"), dtype="f4")
    local = cv2.erode(rgb, np.ones((3, 3), "u1"))
    rgb += 0.65 * detail[:, :, None] * (local - rgb)
    out = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))
    out.putalpha(plate.getchannel("A"))
    return out


def build_resources(f, honors, contours, keys):
    shader = (here / "surface.frag").read_text().replace("*gain,-5.", "*gain,1.")
    if getattr(f, "ultra", False):
        shader = shader.replace(
            "float strength=metal>3.5?.85:.71;", "float strength=metal>3.5?.58:.14;"
        )
    f.exhibit_shader = f.c.program(
        vertex_shader=(here.parent / "FirstLightHonors/relief.vert").read_text(),
        fragment_shader=shader,
    )
    f.exhibits = {}
    for i, key in enumerate(sorted(keys)):
        if key == "H745":
            im = citation_plate()
            coords = [
                (-1.46, 3.89, 0, 0),
                (-1.46, 0.55, 0, 1),
                (0.76, 0.55, 1, 1),
                (0.76, 3.89, 1, 0),
            ]
            geom = np.array(
                [
                    [coords[j][0], coords[j][1], 0.105, *coords[j][2:], 5.0]
                    for j in (0, 1, 2, 0, 2, 3)
                ],
                "f4",
            )
            sparks = None
        else:
            if f.cards.radiant and key in ("H2177", "H2184", "H2268"):
                import green_exhibits

                e, im = green_exhibits.build(key)
            else:
                e = craft.Exhibit(award_surfaces.archival(key))
                e.kind = key
                im = (
                    document_material(award_surfaces.original(key))
                    if key not in ("H19", "H63")
                    else award_surfaces.plate(award_surfaces.archival(key))
                )
                e.img = im
                if key in ("H19", "H63", "H758", "H2177", "H2184", "H2246", "H2268"):
                    e.mount(key)
                else:
                    e.relief()
            geom = np.concatenate(e.parts).astype("f4")
            rgba = np.asarray(im)
            outline = contours.trace(rgba, 4200 + i, 11600)
            rng = np.random.default_rng(9185 + i)
            # Surface points follow the actual mount in three dimensions. Perimeter
            # points dominate the outline until the illuminated material fills it.
            triangles = geom.reshape(-1, 3, 6)
            areas = np.linalg.norm(
                np.cross(
                    triangles[:, 1, :3] - triangles[:, 0, :3],
                    triangles[:, 2, :3] - triangles[:, 0, :3],
                ),
                axis=1,
            )
            chosen = triangles[rng.choice(len(areas), 3400, p=areas / areas.sum())]
            a, b = rng.random((2, len(chosen)))
            root = np.sqrt(a)
            p = (
                chosen[:, 0] * (1 - root[:, None])
                + chosen[:, 1] * (root * (1 - b))[:, None]
                + chosen[:, 2] * (root * b)[:, None]
            )
            visible = (
                rgba[
                    np.int32(np.clip(p[:, 4], 0, 1) * (im.height - 1)),
                    np.int32(np.clip(p[:, 3], 0, 1) * (im.width - 1)),
                    3,
                ]
                > 128
            )
            points = np.vstack((outline, np.c_[p[visible, :3], rng.random((visible.sum(), 4))]))
            u = np.clip(points[:, 0] / e.width + 0.5, 0, 1)
            v = np.clip(0.5 - points[:, 1] / e.height, 0, 1)
            tint = rgba[np.int32(v * (im.height - 1)), np.int32(u * (im.width - 1)), :3] / 255.0
            streaks = np.repeat(np.c_[points[:, :3], tint, points[:, 3:]].astype("f4"), 6, axis=0)
            sparks = f.c.vertex_array(
                f.lights, [(f.c.buffer(streaks.tobytes()), "3f 3f 4f", "goal", "tint", "randoms")]
            )
        if getattr(f, "ultra", False) and im.getchannel("A").getextrema()[0] == 0:
            # Extend the exhibit's edge colour beneath transparency before GPU
            # mipmapping. This prevents white photographic surrounds at oblique angles.
            from scipy.ndimage import distance_transform_edt

            pix = np.array(im)
            transparent = pix[:, :, 3] < 24
            if transparent.any() and not transparent.all():
                iy, ix = distance_transform_edt(
                    transparent, return_distances=False, return_indices=True
                )
                pix[transparent, :3] = pix[iy[transparent], ix[transparent], :3]
                im = Image.fromarray(pix)
        skin = f.c.texture(im.size, 4, im.tobytes())
        skin.build_mipmaps()
        skin.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        skin.anisotropy = min(16.0, f.c.max_anisotropy)
        skin.repeat_x = skin.repeat_y = False
        vao = f.c.vertex_array(
            f.exhibit_shader, [(f.c.buffer(geom.tobytes()), "3f 2f f", "pos", "tc", "edge")]
        )
        f.exhibits[key] = (skin, vao, sparks)
        print("Built", key, im.size, len(geom) // 3, "triangles", flush=True)


def draw(f, honors, key, matrix, phase, gain):
    skin, face, sparks = f.exhibits[key]
    reveal = float(honors.ease((phase - 0.63) / 0.58))
    if reveal > 0.001:
        f.c.disable(gl.BLEND)
        f.scene.depth_mask = True
        skin.use(0)
        honors.setu(
            f.exhibit_shader,
            skin=0,
            vp=f.vp,
            model=matrix,
            time=f.t,
            eye=f.eye,
            form=reveal,
            gain=gain,
            accent=f.beat,
        )
        face.render()
    if sparks is not None:
        f.c.enable(gl.BLEND)
        f.c.blend_func = (gl.ONE, gl.ONE)
        f.scene.depth_mask = False
        honors.setu(
            f.lights,
            vp=f.vp,
            model=matrix,
            phase=phase,
            seconds=f.t,
            pixels=float(f.h),
            beat=f.beat,
            intensity=gain * (1.0 - 0.965 * reveal),
        )
        sparks.render(gl.POINTS)
