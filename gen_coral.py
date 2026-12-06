# -*- coding: utf-8 -*-
"""五种珊瑚块：AI 底图 -> 256 实心无缝，提亮加饱和贴近原版色板。"""
import os, colorsys
from PIL import Image

BASE = r"D:\WorkSpace(WB)\2026-11-17-20-32-26"
SRC = os.path.join(BASE, "_tex_source", "coral_ai")
OUT = os.path.join(BASE, "_coral_out")
os.makedirs(OUT, exist_ok=True)
N = 256

# (文件, 原版目标均值色, 提亮系数, 饱和倍率)
ITEMS = [
    ("tube_coral_block",   "A_seamless_tileable_top_down_f_2026-12-06T02-17-23.png", (49, 87, 206),  1.35, 1.30),
    ("brain_coral_block",  "A_seamless_tileable_top_down_f_2026-12-06T02-17-24.png", (207, 91, 159), 1.40, 1.35),
    ("bubble_coral_block", "A_seamless_tileable_top_down_f_2026-12-06T02-17-20.png", (165, 26, 162), 1.45, 1.45),
    ("fire_coral_block",   "A_seamless_tileable_top_down_f_2026-12-06T02-17-49.png", (163, 35, 46),  1.45, 1.40),
    ("horn_coral_block",   "A_seamless_tileable_top_down_f_2026-12-06T02-17-46.png", (216, 199, 66), 1.30, 1.35),
]


def build(src, target, bright, satmul):
    im = Image.open(os.path.join(SRC, src)).convert("RGB")
    # 裁中心 256 无缝块（避开四角水印）
    w, h = im.size
    x0 = (w - N) // 2; y0 = (h - N) // 2
    tile = im.crop((x0, y0, x0 + N, y0 + N))
    p = tile.load()
    for y in range(N):
        for x in range(N):
            r, g, b = p[x, y]
            # 转 HSV 加饱和、提亮
            hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            ss = min(1.0, ss * satmul)
            ll = min(1.0, ll * bright)
            r2, g2, b2 = colorsys.hls_to_rgb(hh, ll, ss)
            # 朝目标色微调色相（保留纹理明暗）
            r2 = r2 * 0.75 + (target[0] / 255) * (r2 / max(ll, 0.01)) * 0.25
            g2 = g2 * 0.75 + (target[1] / 255) * (g2 / max(ll, 0.01)) * 0.25
            b2 = b2 * 0.75 + (target[2] / 255) * (b2 / max(ll, 0.01)) * 0.25
            p[x, y] = (max(0, min(255, int(r2 * 255))),
                       max(0, min(255, int(g2 * 255))),
                       max(0, min(255, int(b2 * 255))))
    out = tile.convert("RGBA")
    op = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, _ = op[x, y]
            op[x, y] = (r, g, b, 255)
    return out


def preview(imgs):
    from PIL import ImageDraw
    cols = 5; cw = 220
    prev = Image.new("RGB", (cols * (cw + 4) + 4, cw + 24), (238, 238, 242))
    d = ImageDraw.Draw(prev)
    for i, (name, img) in enumerate(imgs.items()):
        x = 4 + i * (cw + 4)
        prev.paste(img.convert("RGB").resize((cw, cw), Image.LANCZOS), (x, 4))
        d.text((x, cw + 6), name, fill=(30, 30, 30))
    prev.save(os.path.join(OUT, "_coral_preview.png"))


if __name__ == "__main__":
    imgs = {}
    for name, src, target, bright, satmul in ITEMS:
        img = build(src, target, bright, satmul)
        img.save(os.path.join(OUT, name + ".png"))
        p = img.load()
        avg = tuple(sum(p[x, y][k] for x in range(0, N, 8) for y in range(0, N, 8)) // (N // 8) ** 2 for k in range(3))
        print("%-24s 均值%s (原版%s)" % (name, avg, target))
        imgs[name] = img
    preview(imgs)
    print("preview saved")
