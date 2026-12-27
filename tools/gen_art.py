#!/usr/bin/env python3
"""Generate Tvara OS brand artwork (SVG + PNG) into <repo>/branding."""
import os
import subprocess
import sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

TEAL, INDIGO, NAVY, INK, MIST = "#19E3C2", "#4338CA", "#070B1A", "#0B1020", "#F4F6FB"


def glyph(fill="#fff"):
    return f'''<g transform="translate(256 256) skewX(-14) translate(-256 -256)" fill="{fill}">
<rect x="150" y="140" width="250" height="60" rx="30"/>
<rect x="250" y="140" width="60" height="240" rx="30"/>
<rect x="130" y="238" width="84" height="36" rx="18" opacity=".75"/>
<rect x="158" y="308" width="56" height="36" rx="18" opacity=".5"/>
</g>'''


def mark(p="m"):
    return f'''<defs><linearGradient id="{p}g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{TEAL}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient></defs>
<rect width="512" height="512" rx="116" fill="url(#{p}g)"/>
{glyph()}'''


def lockup(text_fill, p="l"):
    return f'''{mark(p)}
<text x="600" y="356" font-family="Inter Display, Inter, 'Noto Sans', sans-serif" font-size="300"
 font-weight="700" letter-spacing="-8" fill="{text_fill}">tvara<tspan dx="56" font-weight="300"
 letter-spacing="0" opacity=".7">OS</tspan></text>'''


def wallpaper(p="w"):
    bars = ""
    for i, (x, y, w, h, o) in enumerate([
        (1500, 420, 2100, 300, .50), (2350, 420, 300, 1500, .50),
        (900, 980, 760, 180, .30), (1250, 1420, 480, 180, .18),
    ]):
        bars += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(w, h) / 2}" fill="url(#{p}b)" opacity="{o}"/>'
    return f'''<defs>
<linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{NAVY}"/><stop offset="1" stop-color="#131B45"/></linearGradient>
<linearGradient id="{p}b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{TEAL}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient>
<radialGradient id="{p}r1" cx=".78" cy=".2" r=".6"><stop offset="0" stop-color="{INDIGO}" stop-opacity=".55"/><stop offset="1" stop-color="{INDIGO}" stop-opacity="0"/></radialGradient>
<radialGradient id="{p}r2" cx=".15" cy=".95" r=".55"><stop offset="0" stop-color="{TEAL}" stop-opacity=".28"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>
</defs>
<rect width="3840" height="2160" fill="url(#{p}bg)"/>
<rect width="3840" height="2160" fill="url(#{p}r1)"/>
<rect width="3840" height="2160" fill="url(#{p}r2)"/>
<g transform="translate(1920 1080) skewX(-14) translate(-1920 -1080)">{bars}</g>'''


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n{body}\n</svg>\n'


def sheet():
    sw = ""
    for i, (c, n) in enumerate([(TEAL, "Tvara Teal"), (INDIGO, "Deep Indigo"), (NAVY, "Night"), (MIST, "Mist")]):
        x = 80 + i * 230
        sw += f'''<rect x="{x}" y="690" width="200" height="120" rx="20" fill="{c}" stroke="#D5DAE6"/>
<text x="{x}" y="850" font-family="Inter, sans-serif" font-size="24" font-weight="600" fill="{INK}">{n}</text>
<text x="{x}" y="882" font-family="DejaVu Sans Mono, monospace" font-size="20" fill="#5B6478">{c}</text>'''
    icons = ""
    x = 1060
    for s in (160, 96, 64, 40):
        icons += f'<svg x="{x}" y="{850 - s}" width="{s}" height="{s}" viewBox="0 0 512 512">{mark(f"i{s}")}</svg>'
        x += s + 36
    return f'''<rect width="1600" height="1000" fill="{MIST}"/>
<rect x="40" y="40" width="740" height="360" rx="32" fill="{NAVY}"/>
<svg x="110" y="140" width="600" height="167" viewBox="0 0 1840 512">{lockup("#fff", "s1")}</svg>
<rect x="820" y="40" width="740" height="360" rx="32" fill="#fff" stroke="#D5DAE6"/>
<svg x="890" y="140" width="600" height="167" viewBox="0 0 1840 512">{lockup(INK, "s2")}</svg>
<svg x="40" y="440" width="302" height="170" viewBox="0 0 3840 2160" preserveAspectRatio="xMidYMid slice">{wallpaper("s3")}</svg>
<text x="380" y="500" font-family="Inter Display, Inter, sans-serif" font-size="44" font-weight="700" fill="{INK}">Tvara OS</text>
<text x="380" y="545" font-family="Inter, sans-serif" font-size="24" fill="#5B6478">Sanskrit tvar&#257; &#8212; speed, swiftness. A fast, developer-first Debian desktop.</text>
<text x="380" y="585" font-family="Inter, sans-serif" font-size="22" fill="#5B6478">Published by THINGXCLOUD TECHNOLOGIES Ltd</text>
{sw}{icons}
<text x="1060" y="660" font-family="Inter, sans-serif" font-size="24" font-weight="600" fill="{INK}">App / launcher icon</text>
<text x="80" y="950" font-family="Inter, sans-serif" font-size="20" fill="#5B6478">Typeface: Inter (UI) &#183; JetBrains Mono (code)</text>'''


files = {
    "tvara-mark.svg": svg(512, 512, mark()),
    "tvara-glyph-mono.svg": svg(512, 512, glyph("currentColor")),
    "tvara-lockup-dark-bg.svg": svg(1840, 512, lockup("#fff")),
    "tvara-lockup-light-bg.svg": svg(1840, 512, lockup(INK)),
    "tvara-wallpaper.svg": svg(3840, 2160, wallpaper()),
    "brand-sheet.svg": svg(1600, 1000, sheet()),
}
for name, data in files.items():
    with open(os.path.join(OUT, name), "w") as f:
        f.write(data)

png = [("tvara-mark.svg", "tvara-mark-512.png", 512), ("tvara-mark.svg", "tvara-mark-128.png", 128),
       ("tvara-lockup-dark-bg.svg", "tvara-lockup-dark-bg.png", 1840),
       ("tvara-lockup-light-bg.svg", "tvara-lockup-light-bg.png", 1840),
       ("tvara-wallpaper.svg", "tvara-wallpaper-3840x2160.png", 3840),
       ("brand-sheet.svg", "brand-sheet.png", 1600)]
for src, dst, w in png:
    subprocess.run(["rsvg-convert", "-w", str(w), os.path.join(OUT, src), "-o", os.path.join(OUT, dst)], check=True)
print("ok")
