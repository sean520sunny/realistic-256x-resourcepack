# -*- coding: utf-8 -*-
"""五种珊瑚植株：AI 底图 -> 256 镂空透明贴图，抠黑底 + 提亮饱和。"""
import os, colorsys
from PIL import Image, ImageDraw

BASE = r"D:\WorkSpace(WB)\2026-11-17-20-32-26"
SRC = os.path.join(BASE, "_tex_source", "coralplant_ai")
OUT = os.path.join(BASE, "_coralplants_out")
os.makedirs(OUT, exist_ok=True)
N = 256

ITEMS = [
    ("tube_coral",   "A_single_photorealistic_blue_t_2026-12-06T02-42-47.png", (49, 87, 206),  1.12, 1.15),
    ("brain_coral",  "A_single_photorealistic_pink_b_2026-12-06T02-42-46.png", (207, 91, 159), 1.10, 1.20),
    ("bubble_coral", "A_single_photorealistic_purple_2026-12-06T02-42-45.png", (165, 26, 162), 1.05, 1.20),
    ("fire_coral",   "A_single_photorealistic_red_fi_2026-12-06T02-43-11.png", (163, 35, 46),  1.20, 1.20),
    ("horn_coral",   "A_single_photorealistic_yellow_2026-12-06T02-43-10.png", (216, 199, 66), 1.00, 1.10),
]


def crop_nomark(im):
    W, H = im.size
    wm_x, wm_y = int(W * 0.78), int(H * 0.90)  # 水印在右下底部
    px = im.load()
    minx = miny = 10**9; maxx = maxy = -1
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            if x > wm_x and y > wm_y:
                continue
            if max(px[x, y]) > 42:
                minx = min(minx, x); maxx = max(maxx, x)
                miny = min(miny, y); maxy = max(maxy, y)
    im = im.copy(); ip = im.load()
    for y in range(wm_y, H):
        for x in range(wm_x, W):
            ip[x, y] = (0, 0, 0)
    pad = 8
    minx = max(0, minx - pad); miny = max(0, miny - pad)
    maxx = min(W - 1, maxx + pad); maxy = min(H - 1, maxy + pad)
    return im.crop((minx, miny, maxx + 1, maxy + 1)).convert("RGBA")


def to_rgba(crop, target, bright, satmul, lo=22, hi=52):
    g = crop.convert("L"); gp = g.load(); cp = crop.load()
    for y in range(crop.height):
        for x in range(crop.width):
            lum = gp[x, y]
            a = 0 if lum <= lo else (int(255 * (lum - lo) / (hi - lo)) if lum < hi else 255)
            r, gg, b, _ = cp[x, y]
            if a > 0 and (bright != 1.0 or satmul != 1.0):
                hh, ll, ss = colorsys.rgb_to_hls(r / 255, gg / 255, b / 255)
                ss = min(1.0, ss * satmul); ll = min(1.0, ll * bright)
                r, gg, b = colorsys.hls_to_rgb(hh, ll, ss)
                r, gg, b = int(r * 255), int(gg * 255), int(b * 255)
            cp[x, y] = (max(0, min(255, r)), max(0, min(255, gg)), max(0, min(255, b)), a)
    iw, ih = crop.size
    sc = min((target - 8) / iw, (target - 8) / ih)
    nw, nh = max(1, int(iw * sc)), max(1, int(ih * sc))
    crop = crop.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
    canvas.paste(crop, ((target - nw) // 2, (target - nh) // 2), crop)
    return canvas


def thicken_fire(img):
    """火珊瑚底图枝太细：alpha 膨胀 + 红色提亮，贴近原版粗枝。"""
    p = img.load()
    src = [(x, y) for y in range(N) for x in range(N) if p[x, y][3] > 100]
    out = img.copy(); op = out.load()
    for x, y in src:
        r, g, b, _ = p[x, y]
        nr, ng, nb = min(255, int(r * 1.15)), min(255, int(g * 1.1)), min(255, int(b * 1.1))
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                nx, ny = x + dx, y + dy
                if 0 <= nx < N and 0 <= ny < N and dx * dx + dy * dy <= 4:
                    a = int(255 * (1 - 0.22 * (dx * dx + dy * dy) / 4))
                    if a > op[nx, ny][3]:
                        op[nx, ny] = (nr, ng, nb, a)
    return out


def preview(imgs):
    cols = 5; cw = 220
    prev = Image.new("RGB", (cols * (cw + 4) + 4, cw + 24), (244, 244, 246))
    d = ImageDraw.Draw(prev)
    for i, (name, img) in enumerate(imgs.items()):
        x = 4 + i * (cw + 4)
        chk = Image.new("RGB", (cw, cw), (255, 255, 255)); dc = ImageDraw.Draw(chk)
        for yy in range(0, cw, 12):
            for xx in range(0, cw, 12):
                if (xx // 12 + yy // 12) % 2:
                    dc.rectangle([xx, yy, xx + 11, yy + 11], fill=(228, 228, 232))
        t = img.resize((cw, cw), Image.LANCZOS); chk.paste(t, (0, 0), t)
        prev.paste(chk, (x, 4)); d.text((x, cw + 6), name, fill=(30, 30, 30))
    prev.save(os.path.join(OUT, "_coralplants_preview.png"))


if __name__ == "__main__":
    imgs = {}
    for name, src, target, bright, satmul in ITEMS:
        im = Image.open(os.path.join(SRC, src)).convert("RGB")
        img = to_rgba(crop_nomark(im), N, bright, satmul)
        if name == "fire_coral":
            img = thicken_fire(img)
        img.save(os.path.join(OUT, name + ".png"))
        a = img.split()[3]; px = list(a.getdata())
        print("%-18s 不透明 %.0f%%" % (name, 100 * sum(1 for v in px if v > 128) / len(px)))
        imgs[name] = img
    preview(imgs)
    print("preview saved")
