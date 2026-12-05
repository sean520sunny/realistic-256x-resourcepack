# -*- coding: utf-8 -*-
"""
蘑菇家族 7 张贴图（纯 Pillow）：
  红色蘑菇 red_mushroom / 棕色蘑菇 brown_mushroom（十字花，透明）
  红色蘑菇方块 red_mushroom_block / 棕色蘑菇方块 brown_mushroom_block（实心伞盖）
  蘑菇柄 mushroom_stem（实心，程序生成米白竖纹）
  菌丝体顶面 mycelium_top / 侧面 mycelium_side（实心无缝）

省积分：红/棕共用一张底图染色；两个蘑菇方块共用一张伞盖底图染色。
"""
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE = r"D:\WorkSpace(WB)\2026-11-17-20-32-26"
SRC = os.path.join(BASE, "_tex_source", "mush_ai")
OUT = os.path.join(BASE, "_mush_out")
os.makedirs(OUT, exist_ok=True)
N = 256

F = {
    "mushroom": "A_single_photorealistic_red_mu_2026-12-05T00-54-33.png",
    "cap":      "A_seamless_tileable_top_down_f_2026-12-05T00-54-41.png",
    "myc_top":  "A_seamless_tileable_top_down_f_2026-12-05T00-54-58.png",
    "myc_side": "A_seamless_tileable_flat_textu_2026-12-05T00-55-04.png",
}


def to_rgba(crop, target=N, lo=24, hi=56):
    g = crop.convert("L"); gp = g.load(); cp = crop.load()
    for y in range(crop.height):
        for x in range(crop.width):
            lum = gp[x, y]
            a = 0 if lum <= lo else (int(255 * (lum - lo) / (hi - lo)) if lum < hi else 255)
            r, gg, b, _ = cp[x, y]
            cp[x, y] = (r, gg, b, a)
    iw, ih = crop.size
    sc = min((target - 8) / iw, (target - 8) / ih)
    nw, nh = max(1, int(iw * sc)), max(1, int(ih * sc))
    crop = crop.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
    canvas.paste(crop, ((target - nw) // 2, (target - nh) // 2), crop)
    return canvas


def crop_nomark(im):
    W, H = im.size
    px = im.load()
    minx = miny = 10**9; maxx = maxy = -1
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            if x > W * 0.78 and y > H * 0.78:
                continue
            if max(px[x, y]) > 42:
                minx = min(minx, x); maxx = max(maxx, x)
                miny = min(miny, y); maxy = max(maxy, y)
    im = im.copy(); ip = im.load()
    for y in range(int(H * 0.78), H):
        for x in range(int(W * 0.78), W):
            ip[x, y] = (0, 0, 0)
    pad = 8
    minx = max(0, minx - pad); miny = max(0, miny - pad)
    maxx = min(W - 1, maxx + pad); maxy = min(H - 1, maxy + pad)
    return im.crop((minx, miny, maxx + 1, maxy + 1)).convert("RGBA")


def dye_red_to_brown(img):
    """红伞 -> 棕伞：只染红色区域，白点与米白柄保留。"""
    out = img.copy(); p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, a = p[x, y]
            if a == 0:
                continue
            # 红色判定：r 明显大于 g/b
            if r > g * 1.25 and r > b * 1.25 and r > 70:
                lum = (r + g + b) / 3 / 255.0
                f = 0.60 + 0.60 * lum
                p[x, y] = (int(138 * f), int(96 * f), int(66 * f), a)
    return out


def make_cap_block(key, brown=False):
    """蘑菇方块伞盖：实心无缝平铺，裁掉水印区。"""
    im = Image.open(os.path.join(SRC, F[key])).convert("RGB")
    w, h = im.size
    # 周期取 256，裁左上角避开水印
    tile = im.crop((0, 0, 256, 256)).resize((N, N), Image.LANCZOS)
    out = tile.convert("RGBA")
    if brown:
        out = dye_red_to_brown_solid(out)
    p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, _ = p[x, y]
            p[x, y] = (r, g, b, 255)
    return out


def dye_red_to_brown_solid(img):
    """红底白点伞盖 -> 棕底伞盖：红底染棕，白点也压成棕色（原版棕色方块无白点）。"""
    out = img.copy(); p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, a = p[x, y]
            lum = (r + g + b) / 3 / 255.0
            f = 0.62 + 0.58 * lum
            if r > g * 1.30 and r > b * 1.30 and r > 70:
                # 红底 -> 棕
                p[x, y] = (int(142 * f), int(104 * f), int(74 * f), a)
            elif min(r, g, b) > 165:
                # 白点 -> 浅棕（融入底色，但留一点明暗）
                p[x, y] = (int(150 * f), int(112 * f), int(82 * f), a)
    return out


def make_myc_top():
    im = Image.open(os.path.join(SRC, F["myc_top"])).convert("RGB")
    tile = im.crop((0, 0, 256, 256)).resize((N, N), Image.LANCZOS)
    out = tile.convert("RGBA"); p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, _ = p[x, y]
            p[x, y] = (r, g, b, 255)
    return out


def make_myc_side():
    im = Image.open(os.path.join(SRC, F["myc_side"])).convert("RGB")
    w, h = im.size
    # 侧面贴图要保留顶部紫边在 y=0 附近，直接裁一个完整周期
    tile = im.crop((0, 0, 256, 256)).resize((N, N), Image.LANCZOS)
    out = tile.convert("RGBA"); p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, _ = p[x, y]
            p[x, y] = (r, g, b, 255)
    return out


def make_stem():
    """程序化生成蘑菇柄：米白色 + 纵向细纹 + 轻微噪点。"""
    rnd = random.Random(20261205)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 255))
    p = out.load()
    # 纵向条纹（周期无缝）
    stripes = []
    for x in range(N):
        v = 0
        for k in (7, 13, 23):
            v += 8 * (0.5 + 0.5 * __import__('math').sin(2 * __import__('math').pi * x * k / N + k))
        stripes.append(v)
    for y in range(N):
        for x in range(N):
            v = stripes[x] + rnd.randint(-6, 6)
            base = 205 + v
            p[x, y] = (int(base), int(base * 0.97), int(base * 0.92), 255)
    # 轻微模糊让它自然
    out = out.filter(ImageFilter.GaussianBlur(0.6))
    return out


def preview(imgs):
    items = list(imgs.items()); cols = 4; cw = 180; ch = 198
    rows = (len(items) + cols - 1) // cols
    prev = Image.new("RGB", (cols * (cw + 6) + 6, rows * (ch + 6) + 6), (244, 244, 246))
    d = ImageDraw.Draw(prev)
    for i, (name, img) in enumerate(items):
        r, c = divmod(i, cols); x = 6 + c * (cw + 6); y = 6 + r * (ch + 6)
        chk = Image.new("RGB", (cw, cw - 18), (255, 255, 255)); dc = ImageDraw.Draw(chk)
        for yy in range(0, cw - 18, 12):
            for xx in range(0, cw, 12):
                if (xx // 12 + yy // 12) % 2:
                    dc.rectangle([xx, yy, xx + 11, yy + 11], fill=(228, 228, 232))
        t = img.resize((cw - 18, cw - 18), Image.LANCZOS); chk.paste(t, (0, 0), t)
        prev.paste(chk, (x, y)); d.text((x, y + cw - 16), name, fill=(30, 30, 30))
    prev.save(os.path.join(OUT, "_mushrooms_preview.png"))


if __name__ == "__main__":
    imgs = {}
    # 小蘑菇（十字花）
    mush = crop_nomark(Image.open(os.path.join(SRC, F["mushroom"])).convert("RGB"))
    red = to_rgba(mush); brown = dye_red_to_brown(red)
    red.save(os.path.join(OUT, "red_mushroom.png")); brown.save(os.path.join(OUT, "brown_mushroom.png"))
    imgs["red_mushroom"] = red; imgs["brown_mushroom"] = brown
    for name, img in [("red_mushroom", red), ("brown_mushroom", brown)]:
        a = img.split()[3]; px = list(a.getdata())
        print("%-24s 不透明 %2.0f%%" % (name, 100 * sum(1 for v in px if v > 128) / len(px)))
    # 蘑菇方块（实心）
    rb = make_cap_block("cap"); bb = make_cap_block("cap", brown=True)
    rb.save(os.path.join(OUT, "red_mushroom_block.png")); bb.save(os.path.join(OUT, "brown_mushroom_block.png"))
    imgs["red_mushroom_block"] = rb; imgs["brown_mushroom_block"] = bb
    print("red/brown_mushroom_block 已生成（实心）")
    # 蘑菇柄
    stem = make_stem(); stem.save(os.path.join(OUT, "mushroom_stem.png")); imgs["mushroom_stem"] = stem
    print("mushroom_stem 已生成（程序化）")
    # 菌丝体
    mt = make_myc_top(); ms = make_myc_side()
    mt.save(os.path.join(OUT, "mycelium_top.png")); ms.save(os.path.join(OUT, "mycelium_side.png"))
    imgs["mycelium_top"] = mt; imgs["mycelium_side"] = ms
    print("mycelium_top/side 已生成（实心）")
    preview(imgs)
    print("preview saved")
