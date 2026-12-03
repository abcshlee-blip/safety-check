#!/usr/bin/env python3
"""SafetyCheck 앱 아이콘 생성기

- icon-192.png / icon-512.png           : 일반(any) 아이콘 — 화면을 꽉 채우는 사각형
- icon-maskable-192.png / -512.png      : maskable 아이콘 — 안전 영역(가운데 80% 원) 안에 내용 배치
색: 앰버(#f59e0b ~ #fbbf24) 방패 + 다크 슬레이트(#0f172a) 배경·체크

실행: python3 make_icons.py
"""
from PIL import Image, ImageDraw, ImageFilter

SS = 4  # 슈퍼샘플링 배율


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(size, top, bottom, diagonal=True):
    """위→아래(또는 대각선) 선형 그라디언트."""
    img = Image.new("RGB", (size, size), top)
    px = img.load()
    for y in range(size):
        for x in range(0, size, max(1, size // 256)):
            t = (y / (size - 1)) if not diagonal else ((x + y) / (2 * (size - 1)))
            c = lerp(top, bottom, t)
            for dx in range(max(1, size // 256)):
                if x + dx < size:
                    px[x + dx, y] = c
    return img


def bezier(p0, p1, p2, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def shield_points(cx, cy, w, h):
    """방패 외곽선(정점 목록). 위는 살짝 오목한 곡선, 아래는 뾰족한 끝."""
    top = cy - h / 2
    left = cx - w / 2
    right = cx + w / 2
    shoulder = top + h * 0.10

    pts = []
    # 위쪽 곡선 (왼쪽 → 오른쪽)
    pts += bezier((left, shoulder), (cx, top - h * 0.05), (right, shoulder))
    # 오른쪽 옆면 → 아래 끝
    pts += bezier((right, shoulder), (right, top + h * 0.62), (cx, cy + h / 2))
    # 왼쪽 옆면 (아래 끝 → 왼쪽 어깨)
    pts += bezier((cx, cy + h / 2), (left, top + h * 0.62), (left, shoulder))
    return pts, (left, top, right, cy + h / 2)


def check_points(box):
    """방패 안 체크 표시 좌표."""
    left, top, right, bottom = box
    w = right - left
    h = bottom - top
    return [
        (left + w * 0.28, top + h * 0.50),
        (left + w * 0.44, top + h * 0.65),
        (left + w * 0.74, top + h * 0.35),
    ]


def make_icon(size, maskable=False):
    S = size * SS
    # 배경: 다크 슬레이트 대각선 그라디언트
    img = gradient(S, (30, 41, 59), (15, 23, 42), diagonal=True).convert("RGBA")

    # 방패 뒤 앰버 빛무리
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    r = S * (0.30 if maskable else 0.40)
    gd.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=(245, 158, 11, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.09))
    img = Image.alpha_composite(img, glow)

    # 방패 크기: maskable 은 안전 영역 안쪽으로 축소
    scale = 0.50 if maskable else 0.66
    w = S * scale
    h = w * 1.16
    pts, box = shield_points(S / 2, S / 2, w, h)

    # 방패 그림자
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.polygon([(x, y + S * 0.015) for x, y in pts], fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(S * 0.02))
    img = Image.alpha_composite(img, shadow)

    # 방패: 앰버 그라디언트 마스크
    amber = gradient(S, (251, 191, 36), (217, 119, 6), diagonal=False)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    img.paste(amber, (0, 0), mask)

    # 방패 테두리(살짝 밝은 앰버)
    d = ImageDraw.Draw(img)
    d.line(pts + [pts[0]], fill=(253, 224, 71, 255), width=max(2, int(S * 0.008)), joint="curve")

    # 체크 표시(다크 슬레이트)
    cp = check_points(box)
    lw = max(4, int(w * 0.155))
    d.line(cp, fill=(15, 23, 42, 255), width=lw, joint="curve")
    for p in cp:  # 둥근 끝
        d.ellipse([p[0] - lw / 2, p[1] - lw / 2, p[0] + lw / 2, p[1] + lw / 2], fill=(15, 23, 42, 255))

    return img.convert("RGB").resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    for size, maskable, name in [
        (192, False, "icon-192.png"),
        (512, False, "icon-512.png"),
        (192, True, "icon-maskable-192.png"),
        (512, True, "icon-maskable-512.png"),
    ]:
        make_icon(size, maskable).save(name, "PNG", optimize=True)
        print("saved", name)
    # 미리보기용(저장소에 포함하지 않아도 됨)
    sheet = Image.new("RGB", (1024, 256), (226, 232, 240))
    for i, n in enumerate(["icon-192.png", "icon-512.png", "icon-maskable-192.png", "icon-maskable-512.png"]):
        im = Image.open(n).convert("RGB")
        im.thumbnail((240, 240), Image.LANCZOS)
        sheet.paste(im, (16 + i * 252, 8))
    sheet.save("icon-preview.png")
    print("saved icon-preview.png")
