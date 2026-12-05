# -*- coding: utf-8 -*-
"""
新一批花类 + 枯叶堆（纯 Pillow）：
  孢子花、紫颂花、盛开的杜鹃花丛(top/side)、盛开的杜鹃树叶、红树胎生苗、
  樱花树叶、粉红色花簇、野花簇、仙人掌花、枯叶堆

分类处理：
  A 十字花/地面覆盖（抠黑底+居中缩放）：spore_blossom, cactus_flower, mangrove_propagule,
       pink_petals, wildflowers, leaf_litter
  B 实心方块（紫颂花）：chorus_flower —— 整片不透明，无缝平铺
  C 双片花丛：flowering_azalea_top / _side —— 从同一底图取顶/侧
  D 树叶（单层+散乱重排）：cherry_leaves, flowering_azalea_leaves
"""
import os
import random
from collections import deque
from PIL import Image, ImageDraw, ImageFilter

BASE = r"D:\WorkSpace(WB)\2026-11-17-20-32-26"
SRC = os.path.join(BASE, "_tex_source", "new_plants_ai")
OUT = os.path.join(BASE, "_new_plants_out")
os.makedirs(OUT, exist_ok=True)
N = 256

F = {
    "spore":   "A_single_photorealistic_spore__2026-11-29T10-02-49.png",
    "chorus":  "A_photorealistic_top_down_flat_2026-11-29T10-02-55.png",
    "cactus":  "A_single_photorealistic_cactus_2026-11-29T10-02-51.png",
    "mangrove":"A_single_photorealistic_mangro_2026-11-29T10-02-50.png",
    "azalea_bush":"A_photorealistic_flowering_aza_2026-11-29T10-03-20.png",
    "pink_petals":"A_photorealistic_scattering_of_2026-11-29T10-03-22.png",
    "wildflowers":"A_photorealistic_cluster_of_wi_2026-11-29T10-03-22.png",
    "leaf_litter":"A_photorealistic_pile_of_dry_f_2026-11-29T10-03-21.png",
    "cherry_leaves":"A_seamless_tileable_top_down_f_2026-11-29T10-03-54.png",
    "azalea_leaves":"A_seamless_tileable_top_down_f_2026-11-29T10-03-50.png",
}


def crop_nomark(im):
    W, H = im.size
    wm_x, wm_y = int(W * 0.78), int(H * 0.78)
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
    pad = 10
    minx = max(0, minx - pad); miny = max(0, miny - pad)
    maxx = min(W - 1, maxx + pad); maxy = min(H - 1, maxy + pad)
    return im.crop((minx, miny, maxx + 1, maxy + 1)).convert("RGBA")


def to_rgba(crop, target=N, lo=24, hi=56, region=None):
    if region == "top":
        crop = crop.crop((0, 0, crop.width, crop.height * 2 // 3))
    elif region == "side":
        crop = crop.crop((0, crop.height // 3, crop.width, crop.height))
    g = crop.convert("L"); gp = g.load(); cp = crop.load()
    for y in range(crop.height):
        for x in range(crop.width):
            lum = gp[x, y]
            a = 0 if lum <= lo else (int(255 * (lum - lo) / (hi - lo)) if lum < hi else 255)
            r, gg, b, _ = cp[x, y]
            cp[x, y] = (r, gg, b, a)
    iw, ih = crop.size
    sc = min((target - 4) / iw, (target - 4) / ih)
    nw, nh = max(1, int(iw * sc)), max(1, int(ih * sc))
    crop = crop.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
    canvas.paste(crop, ((target - nw) // 2, (target - nh) // 2), crop)
    return canvas


def build_cross(key):
    return to_rgba(crop_nomark(Image.open(os.path.join(SRC, F[key])).convert("RGB")))


def build_chorus():
    """紫颂花：实心紫色晶体方块，裁中心区无缝平铺，全不透明。"""
    im = Image.open(os.path.join(SRC, F["chorus"])).convert("RGB")
    w, h = im.size
    side = min(w, h) * 0.72
    x0 = (w - side) // 2; y0 = (h - side) // 2
    tile = im.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((N, N), Image.LANCZOS)
    out = tile.convert("RGBA"); p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, _ = p[x, y]
            p[x, y] = (r, g, b, 255)
    return out


def build_azalea():
    im = Image.open(os.path.join(SRC, F["azalea_bush"])).convert("RGB")
    crop = crop_nomark(im)
    return to_rgba(crop, region="top"), to_rgba(crop, region="side")


# ---- 树叶：散乱重排（复用之前验证过的工艺） ----
def noise_periodic(cx, cy, seed):
    import random
    r = random.Random(seed)
    grid = [[r.randint(0, 255) for _ in range(cx)] for _ in range(cy)]
    out = Image.new("L", (N, N)); px = out.load()
    for y in range(N):
        fy = y * cy / N; y0 = int(fy); ty = fy - y0; ty = ty * ty * (3 - 2 * ty)
        gy0, gy1 = grid[y0 % cy], grid[(y0 + 1) % cy]
        for x in range(N):
            fx = x * cx / N; x0 = int(fx); tx = fx - x0; tx = tx * tx * (3 - 2 * tx)
            top = gy0[x0 % cx] * (1 - tx) + gy0[(x0 + 1) % cx] * tx
            bot = gy1[x0 % cx] * (1 - tx) + gy1[(x0 + 1) % cx] * tx
            px[x, y] = int(top * (1 - ty) + bot * ty)
    return out


def extract_leaf_sprites(src_path, analyze_size=512, thresh=60, erode=5, min_area=600):
    im = Image.open(src_path).convert("RGB")
    work = im.resize((analyze_size, analyze_size), Image.LANCZOS)
    g = work.convert("L")
    binary = g.point(lambda v: 255 if v > thresh else 0)
    er = binary.filter(ImageFilter.MinFilter(erode))
    W, H = er.size; ep = er.load()
    seen = [[0] * W for _ in range(H)]; labels = []
    for y in range(H):
        for x in range(W):
            if ep[x, y] > 128 and seen[y][x] == 0:
                q = deque([(x, y)]); seen[y][x] = 1
                pts = []; area = 0
                while q:
                    cx, cy = q.popleft(); area += 1; pts.append((cx, cy))
                    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        nx, ny = cx+dx, cy+dy
                        if 0<=nx<W and 0<=ny<H and seen[ny][nx]==0 and ep[nx,ny]>128:
                            seen[ny][nx]=1; q.append((nx,ny))
                if area >= min_area:
                    labels.append(pts)
    bp = binary.load(); spans = []
    for pts in labels:
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
        pad=erode+2
        bx0,bx1=max(0,x0-pad),min(W-1,x1+pad)
        by0,by1=max(0,y0-pad),min(H-1,y1+pad)
        w,h=bx1-bx0+1, by1-by0+1
        sprite=Image.new("RGBA",(w,h),(0,0,0,0)); sp=sprite.load()
        for (px,py) in pts:
            for dy in range(-pad,pad+1):
                for dx in range(-pad,pad+1):
                    nx,ny=px+dx,py+dy
                    if 0<=nx<W and 0<=ny<H and bp[nx,ny]>128 and dx*dx+dy*dy<=pad*pad:
                        r,g,b=work.getpixel((nx,ny))
                        sp[nx-bx0,ny-by0]=(r,g,b,255)
        spans.append(sprite)
    return spans


def paste_wrap(canvas, sprite, x, y):
    for ox in (-N,0,N):
        for oy in (-N,0,N):
            canvas.paste(sprite,(x+ox,y+oy),sprite)


def overlap_ratio(occ, sa, x, y):
    sw,sh=sa.size; sp=sa.load(); cp=occ.load()
    inter=0; tot=0
    for yy in range(0,sh,2):
        for xx in range(0,sw,2):
            if sp[xx,yy]>128:
                tot+=1
                cx=(x+xx)%N; cy=(y+yy)%N
                if cp[cx,cy]>128: inter+=1
    return inter/tot if tot else 1.0


def build_leaf_scatter(key, seed, target_cov=0.68, max_overlap=0.20, scale_range=(0.45,0.72)):
    sprites = extract_leaf_sprites(os.path.join(SRC, F[key]))
    rnd = random.Random(seed)
    canvas = Image.new("RGBA",(N,N),(0,0,0,0))
    occ = Image.new("L",(N,N),0)
    placed=0; attempts=0; covered=0
    target_px=int(N*N*target_cov)
    while covered<target_px and attempts<3000:
        attempts+=1
        sp=rnd.choice(sprites)
        sc=rnd.uniform(*scale_range)
        w=max(8,int(sp.width*sc)); h=max(8,int(sp.height*sc))
        s=sp.resize((w,h),Image.LANCZOS)
        s=s.rotate(rnd.uniform(0,360),expand=True,resample=Image.BICUBIC)
        x=rnd.randint(0,N-1); y=rnd.randint(0,N-1)
        sa=s.split()[3]
        if overlap_ratio(occ,sa,x,y)>max_overlap: continue
        paste_wrap(canvas,s,x,y)
        tmp=Image.new("L",(N,N),0)
        for ox in (-N,0,N):
            for oy in (-N,0,N):
                tmp.paste(sa,(x+ox,y+oy))
        op=occ.load(); tp=tmp.load()
        for yy in range(N):
            for xx in range(N):
                if tp[xx,yy]>op[xx,yy]: op[xx,yy]=tp[xx,yy]
        covered=sum(1 for yy in range(N) for xx in range(N) if op[xx,yy]>128)
        placed+=1
    return canvas, placed


def build_leaves_tiled(key, period=256, ox=0, oy=0):
    """满铺树叶：按周期裁块无缝平铺，避开右下水印。"""
    im = Image.open(os.path.join(SRC, F[key])).convert("RGB")
    w, h = im.size
    tile = im.crop((ox, oy, ox + period, oy + period))
    if period != N:
        times = N // period
        big = Image.new("RGB", (N, N))
        for ty in range(times):
            for tx in range(times):
                big.paste(tile, (tx * period, ty * period))
        tile = big
    out = tile.convert("RGBA")
    # 树叶几乎不透明，只把极暗缝隙做成半透明（模拟叶隙透光）
    p = out.load()
    for y in range(N):
        for x in range(N):
            r, g, b, _ = p[x, y]
            lum = (r + g + b) / 3
            a = 0 if lum < 22 else (int(255 * (lum - 22) / 30) if lum < 52 else 255)
            p[x, y] = (r, g, b, a)
    return out


def preview(imgs):
    items=list(imgs.items()); cols=4; cw=160; ch=178
    rows=(len(items)+cols-1)//cols
    prev=Image.new("RGB",(cols*(cw+6)+6,rows*(ch+6)+6),(244,244,246));d=ImageDraw.Draw(prev)
    for i,(name,img) in enumerate(items):
        r,c=divmod(i,cols);x=6+c*(cw+6);y=6+r*(ch+6)
        chk=Image.new("RGB",(cw,cw-18),(255,255,255));dc=ImageDraw.Draw(chk)
        for yy in range(0,cw-18,12):
            for xx in range(0,cw,12):
                if (xx//12+yy//12)%2: dc.rectangle([xx,yy,xx+11,yy+11],fill=(228,228,232))
        t=img.resize((cw-18,cw-18),Image.LANCZOS);chk.paste(t,(0,0),t)
        prev.paste(chk,(x,y));d.text((x,y+cw-16),name,fill=(30,30,30))
    prev.save(os.path.join(OUT,"_new_plants_preview.png"))


if __name__=="__main__":
    imgs={}
    for key,name in [("spore","spore_blossom"),("cactus","cactus_flower"),
                     ("mangrove","mangrove_propagule"),("pink_petals","pink_petals"),
                     ("wildflowers","wildflowers"),("leaf_litter","leaf_litter")]:
        img=build_cross(key);img.save(os.path.join(OUT,name+".png"));imgs[name]=img
        a=img.split()[3];px=list(a.getdata())
        print("%-24s 不透明 %2.0f%%"%(name,100*sum(1 for v in px if v>128)/len(px)))
    chor=build_chorus();chor.save(os.path.join(OUT,"chorus_flower.png"));imgs["chorus_flower"]=chor
    print("chorus_flower 已生成（实心）")
    top,side=build_azalea()
    top.save(os.path.join(OUT,"flowering_azalea_top.png"));side.save(os.path.join(OUT,"flowering_azalea_side.png"))
    imgs["flowering_azalea_top"]=top;imgs["flowering_azalea_side"]=side
    print("flowering_azalea top/side 已生成")
    # 满铺树叶：原版本来就是密集叶片，直接周期平铺最自然
    cherry = build_leaves_tiled("cherry_leaves", period=128, ox=0, oy=0)
    cherry.save(os.path.join(OUT,"cherry_leaves.png"));imgs["cherry_leaves"]=cherry
    azalea_lv = build_leaves_tiled("azalea_leaves", period=256, ox=0, oy=0)
    azalea_lv.save(os.path.join(OUT,"flowering_azalea_leaves.png"));imgs["flowering_azalea_leaves"]=azalea_lv
    for name,img in [("cherry_leaves",cherry),("flowering_azalea_leaves",azalea_lv)]:
        a=img.split()[3];px=list(a.getdata())
        print("%-24s 不透明 %2.0f%%"%(name,100*sum(1 for v in px if v>128)/len(px)))
    preview(imgs)
    print("preview saved")
