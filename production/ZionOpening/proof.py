from render import Film, work
from PIL import Image, ImageDraw

f = Film(960, 540)
times = [25.4, 31, 48, 55, 70, 92, 106, 123, 127, 141, 146, 155, 187, 190.9]
out = Image.new("RGB", (3 * 310, ((len(times) + 2) // 3) * 190))
for i, t in enumerate(times):
    im = Image.frombytes("RGB", (f.W, f.H), f.frame(t)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    im.save(work / f"check-{t}.jpg")
    x = i % 3 * 310
    y = i // 3 * 190
    out.paste(im.resize((310, 174)), (x, y))
    ImageDraw.Draw(out).text((x + 4, y + 174), str(t))
out.save(work / "stage.jpg", quality=91)
