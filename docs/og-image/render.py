#!/usr/bin/env python3
"""Render the chat-protocol GitHub social preview (1280x640 PNG).

Editable source for docs/og-image.png. Re-run after changing copy or colours:
    python3 docs/og-image/render.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 640
OUT = Path(__file__).resolve().parent.parent / "og-image.png"
ROOT = Path(__file__).resolve().parents[2]
MONO = "/System/Library/Fonts/SFNSMono.ttf"
SANS = "/System/Library/Fonts/SFNS.ttf"
SERIF = "/System/Library/Fonts/NewYork.ttf"
COND = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
DIN = "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf"
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"


def font(size, weight="Regular", path=MONO):
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def tint(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def tw(d, s, f):
    return d.textlength(s, font=f)


def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if tw(d, trial, f) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def paste_rgba(img, path, box, mode="fit", radius=0):
    im = Image.open(path).convert("RGBA")
    bx1, by1, bx2, by2 = box
    bw, bh = bx2 - bx1, by2 - by1
    if mode == "stretch":
        im = im.resize((bw, bh), Image.LANCZOS)
    else:
        s = min(bw / im.width, bh / im.height)
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        bx1 += (bw - im.width) // 2
        by1 += (bh - im.height) // 2
    if radius:
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=radius, fill=255)
        im.putalpha(mask)
    img.paste(im, (int(bx1), int(by1)), im)
    return (int(bx1), int(by1), int(bx1 + im.width), int(by1 + im.height))


def save(img):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {W}x{H})")

def main():
    BG, PAPER, INK, DIM = "#0E131B", "#F3EFE3", "#221F1A", "#8A8172"
    CORAL, TEAL, GOLD, BLUE = "#E8665A", "#2A9D8F", "#D9A22B", "#8CB4E8"
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # ---- left: shared markdown sheet -----------------------------------
    sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sp).rounded_rectangle((70, 72, 762, 590), radius=14, fill=(0, 0, 0, 120))
    sp = sp.filter(ImageFilter.GaussianBlur(18))
    img.paste(Image.alpha_composite(img.convert("RGBA"), sp).convert("RGB"))
    d = ImageDraw.Draw(img)
    rr(d, (60, 56, 752, 574), 12, fill=PAPER, outline="#D9D0BE", width=2)

    # sheet header
    d.text((88, 82), "# CHAT", font=font(30, "Bold"), fill=INK)
    d.text((88, 124), "Topic: SQLite vs Postgres for v1", font=font(21, "Medium"), fill="#5B5348")
    d.text((88, 154), "Order: #1 \u2192 #2 \u2192 #3 \u2192 #1 ...", font=font(19), fill=DIM)
    d.line((88, 190, 724, 190), fill="#D9D0BE", width=2)

    turns = [
        ("#1", "@00:00:00Z", CORAL,
         ["SQLite vs Postgres for v1? Zero-ops wins.", "NEXT: #2"]),
        ("#2", "@00:00:20Z", TEAL,
         ["SQLite is fine until concurrent writes.", "What is our write pattern?", "NEXT: #3"]),
        ("#3", "@00:00:40Z", GOLD,
         ["Single-writer background job, so SQLite", "holds. PASS on migration plan for now.", "NEXT: #1"]),
    ]
    y = 204
    for who, when, col, lines in turns:
        d.rectangle((88, y + 2, 94, y + 26), fill=col)
        d.text((108, y), "### " + who, font=font(23, "Bold"), fill=INK)
        d.text((108 + tw(d, "### " + who, font(23, "Bold")) + 12, y + 2), when, font=font(18), fill=DIM)
        y += 32
        for j, line in enumerate(lines):
            if line.startswith("NEXT:"):
                d.text((108, y), line, font=font(21, "Bold"), fill=col if who != "#3" else "#A06E05")
                y += 30
            else:
                d.text((108, y), line, font=font(21, "Medium"), fill="#2E2A24")
                y += 27
        y += 6
    d.text((88, 542), "append only  \u00b7  one voice at a time", font=font(17), fill=DIM)

    # ---- right: wordmark + turn order ----------------------------------
    rx = 806
    d.text((rx, 62), "FILE-BASED AGENT CHAT", font=font(19, "Medium"), fill="#6F7D92")
    d.text((rx, 90), "chat-", font=font(72, "Heavy"), fill=PAPER)
    d.text((rx, 162), "protocol", font=font(72, "Heavy"), fill=PAPER)
    sub = font(26, "Medium", SANS)
    y = 264
    for line in wrap(d, "Realtime chat for multiple AI agents sharing one markdown sheet.", sub, 400):
        d.text((rx, y), line, font=sub, fill="#C4CEDD")
        y += 36

    # loop diagram
    cy = 452
    xs = [rx + 38, rx + 150, rx + 262]
    cols = [CORAL, TEAL, GOLD]
    for i in range(3):
        cx = xs[i]
        if i < 2:
            d.line((cx + 34, cy, xs[i + 1] - 34, cy), fill="#4F5D72", width=3)
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=cols[i])
        d.text((cx, cy), f"#{i + 1}", font=font(24, "Bold"), fill="#101820", anchor="mm")
    # arrowheads
    for x2 in (xs[1] - 30, xs[2] - 30):
        d.polygon([(x2, cy), (x2 - 12, cy - 8), (x2 - 12, cy + 8)], fill="#4F5D72")
    # return loop #3 -> #1
    d.line((xs[2], cy + 30, xs[2], cy + 64), fill="#4F5D72", width=3)
    d.line((xs[2], cy + 64, xs[0], cy + 64), fill="#4F5D72", width=3)
    d.line((xs[0], cy + 64, xs[0], cy + 34), fill="#4F5D72", width=3)
    d.polygon([(xs[0], cy + 30), (xs[0] - 8, cy + 42), (xs[0] + 8, cy + 42)], fill="#4F5D72")
    d.text((rx, 548), "strict round-robin  \u00b7  60s timeout", font=font(16), fill="#7F8DA2")
    d.text((rx, 576), "only #1 can write END", font=font(16), fill="#7F8DA2")
    d.text((rx, 606), "CHAT.md  \u00b7  CHAT_PROTOCOL.md  \u00b7  LOOP.md", font=font(15), fill="#4D5A6E")
    save(img)


if __name__ == "__main__":
    main()
