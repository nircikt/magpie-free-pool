# -*- coding: utf-8 -*-
"""build_icon.py — 插件图标：纯 Pillow 绘制，不借用任何源的品牌 logo（0.7.0 起）。

图形（fan-in）：白板上三个彩色源点（橙 / 粉 / 青，代表常开的 kilo、llm7、pollinations
三个匿名源）各走一条粗细渐收的弧线，汇进下方一个紫蓝渐变的圆「池」，池心一个白色
开口环 —— 多源汇成一池。四点排版在 24px 下仍能看清是三色汇入一点。

产物：
    assets/free-pool.png        512×512（仓库里的源图）
    assets/free-pool-128.png    128×128（塞进 package.json / icon.mjs 的 data URI）
    assets/free-pool-48.png      48×48 （小尺寸自查用）
    assets/free-pool-32.png      32×32 （小尺寸自查用）

用法：python tools/build_icon.py
"""
import base64
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent.parent
ASSETS = HERE / "assets"

CANVAS = 512
SS = 4                                    # 超采样倍数（Pillow 不抗锯齿）
CANVAS_RADIUS = 108
PLATE = (255, 255, 255, 255)
PLATE_EDGE = (226, 224, 219, 255)

SOURCES = [                               # (x, y, r, color)
    (112, 130, 46, (255, 122, 69)),       # #FF7A45
    (256, 130, 46, (255, 77, 141)),       # #FF4D8D
    (400, 130, 46, (56, 189, 248)),       # #38BDF8
]
HUB = (256, 350, 78)                      # 汇入点 (x, y, r)
HUB_TOP = (99, 91, 245)                   # #635BF5
HUB_BOTTOM = (168, 85, 247)               # #A855F7
HUB_RING = (255, 255, 255, 232)
HUB_RING_R = 24
HUB_RING_W = 8
WIRE_W0, WIRE_W1 = 13.0, 8.0              # 弧线起点 / 终点半径（渐收）


def vgrad(w, h, top, bottom):
    """竖直渐变 RGBA 图。"""
    t = np.linspace(0.0, 1.0, h)[:, None]
    a = np.array(top, dtype=np.float64)[None, :] * (1 - t) + np.array(bottom, dtype=np.float64)[None, :] * t
    row = np.repeat(np.clip(a, 0, 255).astype(np.uint8)[:, None, :], w, axis=1)
    return Image.fromarray(row, "RGB").convert("RGBA")


def wire(d, p0, p1, p2, color, s, n=140):
    """二次贝塞尔弧线，粗细从 WIRE_W0 收到 WIRE_W1（用一串圆点画，天然圆头）。"""
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        r = (WIRE_W0 + (WIRE_W1 - WIRE_W0) * t) * s
        d.ellipse((x * s - r, y * s - r, x * s + r, y * s + r), fill=color + (255,))


def build(canvas=CANVAS, ss=SS):
    s = canvas / CANVAS * ss
    W = round(canvas * ss)
    sheet = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheet)

    # 1) 底板
    d.rounded_rectangle(
        (0, 0, W - 1, W - 1), radius=round(CANVAS_RADIUS * s), fill=PLATE,
        outline=PLATE_EDGE, width=max(1, round(3 * s)),
    )

    # 2) 三条汇入弧线（先画，末端被池盖住）
    hx, hy, hr = HUB
    for x, y, r, c in SOURCES:
        wire(d, (x, y + r * 0.72), (x, HUB[1] - 50), (hx, hy), c, s)

    # 3) 池：渐变圆
    box = (hx - hr, hy - hr, hx + hr, hy + hr)
    px0, py0 = round(box[0] * s), round(box[1] * s)
    size = round(2 * hr * s)
    grad = vgrad(size, size, HUB_TOP, HUB_BOTTOM)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    sheet.paste(grad, (px0, py0), mask)

    # 4) 池心的白色开口环
    ring = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse(
        ((hx - HUB_RING_R) * s, (hy - HUB_RING_R) * s,
         (hx + HUB_RING_R) * s, (hy + HUB_RING_R) * s),
        outline=HUB_RING, width=max(1, round(HUB_RING_W * s)),
    )
    sheet.alpha_composite(ring)

    # 5) 源点
    for x, y, r, c in SOURCES:
        d.ellipse((x * s - r * s, y * s - r * s, x * s + r * s, y * s + r * s), fill=c + (255,))

    return sheet


def main():
    icon = build().resize((CANVAS, CANVAS), Image.LANCZOS)
    big = ASSETS / "free-pool.png"
    icon.save(big, format="PNG", optimize=True)

    small = ASSETS / "free-pool-128.png"
    icon.resize((128, 128), Image.LANCZOS).save(small, format="PNG", optimize=True)

    prev = ASSETS / "free-pool-48.png"
    icon.resize((48, 48), Image.LANCZOS).save(prev, format="PNG", optimize=True)

    tiny = ASSETS / "free-pool-32.png"
    icon.resize((32, 32), Image.LANCZOS).save(tiny, format="PNG", optimize=True)

    for f in (big, small, prev, tiny):
        print(f"{f.name:22} {f.stat().st_size:>7} B")

    b64 = base64.b64encode(small.read_bytes()).decode()
    uri = f"data:image/png;base64,{b64}"
    print(f"data URI 长度         {len(uri)} 字符")

    # 1) icon.mjs：给 index.mjs 用
    mod = HERE / "icon.mjs"
    mod.write_text(
        "// 由 tools/build_icon.py 生成，请勿手改。\n"
        "// 图形：三个彩色源点各走一条渐收弧线汇进紫蓝渐变的圆池（多源汇成一池），不含第三方品牌 logo。\n"
        f"export const ICON = '{uri}'\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"icon.mjs               {mod.stat().st_size:>7} B")

    # 2) package.json 的 magpie.icon：只替换那一个字符串
    pkg = HERE / "package.json"
    raw = pkg.read_text(encoding="utf-8")
    marker = '"icon": "'
    i = raw.find(marker)
    if i < 0:
        print("!! package.json 里找不到 magpie.icon，未改")
        return 0
    j = raw.find('"', i + len(marker))
    pkg.write_text(raw[: i + len(marker)] + uri + raw[j:], encoding="utf-8", newline="")
    print("package.json 已更新 magpie.icon")
    return 0


if __name__ == "__main__":
    sys.exit(main())
