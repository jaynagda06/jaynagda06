#!/usr/bin/env python3
"""Generate the Light & Dark Transit & Boarding Pass SVG suite + README for @jaynagda06.

All profile data below is real data read from the public GitHub API for
github.com/jaynagda06 (user id 232826658). The 48x48 passport portrait is
produced from the real avatar URL (``?s=96``) with ``tools/pixelize_avatar.py``
(Pillow: center crop -> portrait zoom -> LANCZOS downsample to 48x48 ->
tone adjust -> median-cut quantize to 32 colours, no dither).

Run:  python generator.py
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

FONT_MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
FONT_SANS = "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

# ---------------------------------------------------------------------------
# Real GitHub identity (auto-detected from gh/git config + api.github.com)
# ---------------------------------------------------------------------------
PROFILE = {
    "login": "jaynagda06",
    "handle_upper": "JAYNAGDA06",
    "display_name": "Jay Nagda",
    "bio": "Nothing , Just Nothing",
    "bio_line": "Nothing, Just Nothing · Python · Web · Offline AI",
    "avatar_url": "https://avatars.githubusercontent.com/u/232826658?v=4",
    "avatar_url_96": "https://avatars.githubusercontent.com/u/232826658?v=4&s=96",
    "user_id": "232826658",
    "profile_url": "https://github.com/jaynagda06",
    "profile_url_short": "github.com/jaynagda06",
    "repos_url": "https://github.com/jaynagda06?tab=repositories",
    "public_repos": 7,
    "active_repos": 6,
    "followers": 2,
    "following": 4,
    "total_stars": 1,
    "total_forks": 0,
    "account_year": "2025",
    "created_at": "2025-09-17",
    "primary_languages": ["Python", "HTML", "JavaScript", "TypeScript"],
    "lang_pill": "PY · HTML · JS",
    "flight": "JN-07",
    "pnr": "JN-2025",
    "stub_seq": "007",
    "flagship_count": 4,
}

FLAGSHIPS = [
    {
        "id": "scholarship",
        "repo": "-Scholarship-Eligibility-Assistant",
        "name": "Scholarship Eligibility",
        "line_code": "L1",
        "tag": "EDTECH",
        "route_tag": "DEV → WEB",
        "desc1": "AI scholarship matching platform with",
        "desc2": "ranked picks & a FastAPI + SQLite core.",
        "stack": "React · FastAPI · SQLite",
        "href": "https://scholarship-eligibility-assistant.vercel.app",
        "live": True,
        "aria": "ST-01 Scholarship Eligibility — AI scholarship matching platform",
    },
    {
        "id": "vitalink",
        "repo": "vitalink",
        "name": "Vitalink",
        "line_code": "L2",
        "tag": "HEALTH",
        "route_tag": "DEV → CARE",
        "desc1": "Telemedicine prototype that works online",
        "desc2": "or offline via one lossless React toggle.",
        "stack": "JavaScript · React · CSS",
        "href": "https://vitalink-topaz.vercel.app",
        "live": True,
        "aria": "ST-02 Vitalink — online/offline telemedicine prototype",
    },
    {
        "id": "portable-ai",
        "repo": "Portable-AI",
        "name": "Portable AI",
        "line_code": "L3",
        "tag": "LOCAL AI",
        "route_tag": "DEV → USB",
        "desc1": "Self-contained offline AI workstation",
        "desc2": "for Windows that runs straight from USB.",
        "stack": "Python · JS · PowerShell",
        "href": "https://github.com/jaynagda06/Portable-AI",
        "live": False,
        "aria": "ST-03 Portable AI — self-contained offline AI workstation",
    },
    {
        "id": "pdf-editor",
        "repo": "pdf-editor",
        "name": "PDF Editor",
        "line_code": "L4",
        "tag": "TOOLING",
        "route_tag": "DEV → PDF",
        "desc1": "Browser-based PDF editor scaffolded",
        "desc2": "with Vite, TypeScript & modern tooling.",
        "stack": "TypeScript · Vite · CSS",
        "href": "https://github.com/jaynagda06/pdf-editor",
        "live": False,
        "aria": "ST-04 PDF Editor — browser-based PDF editor",
    },
]

BUTTONS = [
    {
        "id": "site-scholarship",
        "line_code": "L1",
        "text": "Scholarship Live",
        "color": "accent",
        "primary": True,
        "href": "https://scholarship-eligibility-assistant.vercel.app",
    },
    {
        "id": "site-vitalink",
        "line_code": "L2",
        "text": "Vitalink Live",
        "color": "secondary",
        "primary": False,
        "href": "https://vitalink-topaz.vercel.app",
    },
    {
        "id": "github",
        "line_code": "L3",
        "text": "@jaynagda06",
        "color": "tertiary",
        "primary": False,
        "href": "https://github.com/jaynagda06",
    },
    {
        "id": "repos",
        "line_code": "L4",
        "text": "7 Public Repositories",
        "color": "highlight",
        "primary": False,
        "href": "https://github.com/jaynagda06?tab=repositories",
    },
]

SECTIONS = [
    {
        "id": "work",
        "line_code": "L1",
        "title": "PLATFORM 01 · SELECTED SYSTEMS",
        "right": "ST-01 → ST-04 · 04 LINES",
        "color": "accent",
        "alt": "Platform 01 — Selected Systems (ST-01 to ST-04)",
    },
    {
        "id": "activity",
        "line_code": "L2",
        "title": "PLATFORM 02 · DAILY DEPARTURE LOG",
        "right": "@JAYNAGDA06 · TIMETABLE →",
        "color": "secondary",
        "alt": "Platform 02 — Daily Departure Log",
    },
]

# Real public-repository departure log (stars / pushed dates from api.github.com)
REPO_LOG = [
    ("L1", "Scholarship Eligibility", "https://github.com/jaynagda06/-Scholarship-Eligibility-Assistant",
     "HTML · Python · TS", "2026-11-18", "[Live ↗](https://scholarship-eligibility-assistant.vercel.app)"),
    ("L2", "Vitalink", "https://github.com/jaynagda06/vitalink",
     "JavaScript · CSS", "2026-09-07", "[Live ↗](https://vitalink-topaz.vercel.app)"),
    ("L3", "Portable AI", "https://github.com/jaynagda06/Portable-AI",
     "Python · JavaScript", "2026-10-25", "Public repo"),
    ("L4", "PDF Editor", "https://github.com/jaynagda06/pdf-editor",
     "TypeScript · CSS", "2026-10-09", "Public repo"),
    ("L5", "APP-SY-2", "https://github.com/jaynagda06/APP-SY-2",
     "Python", "2026-11-30", "★ 1 · Public repo"),
    ("L6", "PL-II-Assignment", "https://github.com/jaynagda06/PL-II-Assignment",
     "Python", "2026-04-24", "Public repo"),
]

PALETTES = {
    "light": {
        "bg": "#FAF6EE",
        "surface": "#FFFDF9",
        "ink": "#15171A",
        "sub": "#444952",
        "muted": "#727885",
        "border": "#181B20",
        "borderSoft": "#D8D0C2",
        "accent": "#D93829",
        "accentFg": "#FFFFFF",
        "secondary": "#1B56B5",
        "tertiary": "#168052",
        "highlight": "#C98212",
        "patternBg": "#EFE9DC",
        "patternFg": "#D4CCBC",
    },
    "dark": {
        "bg": "#111317",
        "surface": "#181B21",
        "ink": "#F4F1EA",
        "sub": "#B9B5AC",
        "muted": "#827F78",
        "border": "#363B46",
        "borderSoft": "#262A33",
        "accent": "#F59E0B",
        "accentFg": "#111317",
        "secondary": "#60A5FA",
        "tertiary": "#34D399",
        "highlight": "#FB7185",
        "patternBg": "#0D0F13",
        "patternFg": "#242830",
    },
}

# ---------------------------------------------------------------------------
# 48x48 Passport-Style Pixel Portrait — quantized from the real @jaynagda06 avatar
# Source: https://avatars.githubusercontent.com/u/232826658?v=4&s=96
# Produced by tools/pixelize_avatar.py (32-colour median-cut, zoom 1.18, no dither)
# Rendered at 2px/cell = 96x96 inside the hero passport frame (678..774, 81..177)
# ---------------------------------------------------------------------------
AVATAR_PALETTE = {
    "0": "#112041",
    "1": "#010818",
    "2": "#091828",
    "3": "#1E3050",
    "4": "#1D1009",
    "5": "#010807",
    "6": "#1A2848",
    "7": "#070607",
    "8": "#535A36",
    "9": "#111E2A",
    "A": "#000514",
    "B": "#181B1B",
    "C": "#202933",
    "D": "#383D27",
    "E": "#000505",
    "F": "#B38D60",
    "G": "#F0C190",
    "H": "#8E6546",
    "I": "#283420",
    "J": "#010A0E",
    "K": "#33281E",
    "L": "#0D1115",
    "M": "#070D11",
    "N": "#081219",
    "O": "#59412C",
    "P": "#010213",
    "Q": "#152847",
    "R": "#000106",
    "S": "#0E1A26",
    "T": "#1B2421",
    "U": "#020D12",
    "V": "#132225",
}

PASSPORT_AVATAR_48 = [
    "RRPPPAAAAAAAAA11111111NN1122222229999CCCCCC33333",
    "PPPAAAAAAAAAA11111111111N1NN2222299999CCCCCC3333",
    "PPPAAAAAAAAAA1111111111NNNNN2222S9S999CCCCC66333",
    "PPPAAAAAAAAAA1111111111111111NNSSSSS999CCCCCC666",
    "PPPAAAAAAAAAA11111111111SCCC9S1NSSSS9999CCCCC6CC",
    "PPP1APPA11AA111JU111ALCD88H88H8K77SS99999CCCCCCC",
    "PPPPPAPPAAAA111JUU1AJBTK88888HHFHOCLSN99990CCCCC",
    "PPPPPAAAAAAAJUUU111NLLLKKLT888DB8HHHLBS9999990CC",
    "PPPPPPP1RAAAA111111NLLM77B8DBKK7748G8LS229990000",
    "RRPPNCPP11AA111UJA1NL777BC88CBL4B44H8BN222999999",
    "RE5RMBPP11A1P1AJJJMMLBB7LLC88DDKBT4K8BN222229229",
    "TBEE7MRRJRE5R5REEEM7BB74BBCCD88DB74KOBMN22222222",
    "IIB4IIB4BIB74I45BBE7LKKKKTMTD88TLRLD8I555NS22222",
    "4IIIIIDDD88DD8DI8DE774KDDKKDKDDKBMD8H88DILLNNNNS",
    "B444IDIIIIDDIIID8I7RRR7B44KBKDD8KMC8888888DDIBLN",
    "44474II444IDDIIDDD78DDDT444444K8474D8DOO88888DDI",
    "447747447444444I4K48HOKKOOHFOOH8K44D8DIIID8888DI",
    "754I4FFOKEEEE5M77KOKHOOOOOGGHOHHFFOD8IIIIIDDDDDI",
    "7IFI8FH88KKEE5E77KOOHFFFFHGGFHHFFHOO4ITBBBBBBTID",
    "DF8RIKFODKD444M574KHFGGGFFGGGGGGGFFK75LLLMMLLBTI",
    "487744HKK444I44LE4KOHFGFFFGGGGGGGGF475MMMLLBBBIB",
    "84E7D7OD8844D84BM4OOHHFHOOFFFFGGGGH74MBBBTIBTBBB",
    "84748488BBBD4D75574OHHOOOHFFGFHGGG47MLBBLBIIDTLM",
    "8544HBTDEEL87R7E577OHFO4HGGFHHHGFH7NUUNLLLBII4LM",
    "8IH5IE8HR44T4D77E5EKHHFOHGGGFFFGH7MJJ5MMMLL4ITLM",
    "R8GEHBBK747RKF7775RKOOFFFFGGGGGFDMLM5MM5BITBIIBM",
    "4D858BE77E777BEE5UEKOKHFGGGGGGFO7LL5E555BTBLLBBL",
    "77R7EEMM77777755JJEKKKKHFGGGGFO77MJJMLLLMM555MLL",
    "7M77475EE5EE5E5J574KK444OHHFHHKR5E5JMLMJJ555MMJJ",
    "ERRR755EEE5EEE55774OOK444444HF4RJJ55JJ5E555JJJJU",
    "RPPEEEEEEE5555MMR4KOOOKK44OFGFRJJ5555JJJJJJJ555J",
    "ERREMM5MNS99SNU5E7KOHOOKOHGGGHRJUE555JJJ55J55555",
    "EERJBC960666002N1R4OHHHHFGGGGHBJ5EE555J5EEJ55555",
    "E5JUV9200006600921J7KHGGGGGGGHDC2UEE5E555JJJ5MJJ",
    "75JN9022666Q6Q00020217OHFGGGFD6Q339M5I5EJJ5JJ5JR",
    "B7M92002633366090QQ669R744KTC360033888LJE5EE7758",
    "BLN920020336Q660900Q66CV900Q33006929CC3CS5B44478",
    "BMA902092333Q63Q00030Q6Q33333Q00629226063VDB74TE",
    "LNN20020263336366026Q330Q3Q3Q0Q03Q2203003CITBLTB",
    "LA222029203Q3QQ663006330Q30360603Q0193063CCCCTDT",
    "B51912022232360Q63606Q3Q06C600303361236632CDB4I4",
    "NUR921099262Q30066300033036600303330NCQ6006TDDDD",
    "MNR2C122920023Q003660066Q33Q0Q303366NNC00604HHHH",
    "N21AVN12N2961660033606066Q3Q0Q30633321S9622CHFFF",
    "U02PN912NNSC2036003600006Q630030Q33391N992008FFF",
    "R002AC2121N921330263Q0Q20603023QQ33301N91206DFFF",
    "R262P2Q121JNSAC3002360602Q6Q0236Q3360N1N1966IFFF",
    "R160110922JNSMN300206006223Q0263633602112966CHFF",
]

assert len(PASSPORT_AVATAR_48) == 48 and all(len(r) == 48 for r in PASSPORT_AVATAR_48)
assert set("".join(PASSPORT_AVATAR_48)) <= set(AVATAR_PALETTE)


def fmt(n: float) -> str:
    s = f"{n:.1f}"
    return s[:-2] if s.endswith(".0") else s


def grid_to_paths(
    grid: list[str],
    palette: dict[str, str],
    ox: float,
    oy: float,
    cell: float,
) -> str:
    """Convert a square character pixel grid into color-grouped crisp SVG <path> runs."""
    by_color: dict[str, list[str]] = {}
    for r, row in enumerate(grid):
        c = 0
        n = len(row)
        while c < n:
            sym = row[c]
            if sym != "." and sym in palette:
                start = c
                while c < n and row[c] == sym:
                    c += 1
                rx = ox + start * cell
                ry = oy + r * cell
                rw = (c - start) * cell
                by_color.setdefault(palette[sym], []).append(
                    f"M{fmt(rx)} {fmt(ry)}h{fmt(rw)}v{fmt(cell)}h-{fmt(rw)}z"
                )
            else:
                c += 1
    paths = [f'<path fill="{color}" d="{"".join(segs)}"/>' for color, segs in by_color.items()]
    return '<g shape-rendering="crispEdges">' + "".join(paths) + "</g>"


def badge_fg(col_key: str, mode: str, p: dict[str, str]) -> str:
    """Guarantee >= 4.9:1 foreground ink contrast on any colored transit line badge."""
    if mode == "dark":
        return p["accentFg"]  # #111317 on bright amber/sky/emerald/rose
    if col_key == "highlight":
        return p["ink"]  # #15171A on warm ochre #C98212 (~6.4:1)
    return "#FFFFFF"  # on vermilion/cobalt/emerald (>= 4.9:1)


def barcode_path(ox: int, oy: int, max_w: int, h: int, pattern: list[int]) -> str:
    """Generate a single merged crisp SVG path for a Code-128 style vector barcode."""
    segs: list[str] = []
    cx = ox
    for idx, width in enumerate(pattern):
        if cx + width > ox + max_w:
            break
        if idx % 2 == 0:  # even indices = ink bars, odd = spaces
            segs.append(f"M{cx} {oy}h{width}v{h}h-{width}z")
        cx += width
    return "".join(segs)


def make_barcode_pattern(seed: str, target: int = 194) -> list[int]:
    """Deterministic bar/space widths (1..3 px) derived from a SHA-256 seed."""
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    widths: list[int] = []
    total = 0
    i = 0
    while total < target:
        w = 1 + (digest[i % len(digest)] % 3)
        if total + w > target:
            w = target - total
        widths.append(w)
        total += w
        i += 1
    return widths


def hero_ticket_path(w: int, h: int, notch_x: int, notch_r: int = 11, corner_r: int = 8) -> str:
    """Closed SVG path for a boarding pass with top & bottom semicircular punch notches."""
    x0, y0, x1, y1 = 1, 1, w - 1, h - 1
    return (
        f"M {x0 + corner_r} {y0} "
        f"H {notch_x - notch_r} "
        f"A {notch_r} {notch_r} 0 0 0 {notch_x + notch_r} {y0} "
        f"H {x1 - corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x1} {y0 + corner_r} "
        f"V {y1 - corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x1 - corner_r} {y1} "
        f"H {notch_x + notch_r} "
        f"A {notch_r} {notch_r} 0 0 0 {notch_x - notch_r} {y1} "
        f"H {x0 + corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x0} {y1 - corner_r} "
        f"V {y0 + corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x0 + corner_r} {y0} Z"
    )


def card_ticket_path(w: int, h: int, notch_y: int, notch_r: int = 6, corner_r: int = 6) -> str:
    """Closed SVG path for a station transfer card with left & right fare-stub notches."""
    x0, y0, x1, y1 = 1, 1, w - 1, h - 1
    return (
        f"M {x0 + corner_r} {y0} "
        f"H {x1 - corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x1} {y0 + corner_r} "
        f"V {notch_y - notch_r} "
        f"A {notch_r} {notch_r} 0 0 0 {x1} {notch_y + notch_r} "
        f"V {y1 - corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x1 - corner_r} {y1} "
        f"H {x0 + corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x0} {y1 - corner_r} "
        f"V {notch_y + notch_r} "
        f"A {notch_r} {notch_r} 0 0 0 {x0} {notch_y - notch_r} "
        f"V {y0 + corner_r} "
        f"A {corner_r} {corner_r} 0 0 1 {x0 + corner_r} {y0} Z"
    )


def build_hero(mode: str, p: dict[str, str]) -> str:
    w, h = 846, 300
    nx = 608
    uid = f"tb-{mode}"
    outline = hero_ticket_path(w, h, nx, notch_r=11, corner_r=8)

    pr = PROFILE
    display_alt = f"{pr['display_name']} (@{pr['login']}) — Transit & Boarding Pass GitHub Profile"

    # Top header styling: Shinkansen thermal dual-color banner (Light) vs Split-Flap board (Dark)
    if mode == "light":
        left_hdr_fill = p["accent"]
        left_hdr_ink = p["accentFg"]
        left_hdr_sub = "#FFE4E0"
        stub_hdr_fill = p["secondary"]
        stub_hdr_ink = "#FFFFFF"
        stub_body_fill = p["patternBg"]
        top_bars = ""
        header_rule = ""
        box_fill = p["surface"]
        flap_line = ""
    else:
        left_hdr_fill = p["patternBg"]
        left_hdr_ink = p["accent"]
        left_hdr_sub = p["ink"]
        stub_hdr_fill = p["patternBg"]
        stub_hdr_ink = p["secondary"]
        stub_body_fill = "#14171D"
        top_bars = (
            f'<rect x="1" y="1" width="{nx - 1}" height="4" fill="{p["accent"]}"/>'
            f'<rect x="{nx}" y="1" width="{w - nx - 1}" height="4" fill="{p["secondary"]}"/>'
        )
        header_rule = f'<line x1="1" y1="44.5" x2="{w - 1}" y2="44.5" stroke="{p["border"]}" stroke-width="1.2"/>'
        box_fill = p["patternBg"]
        flap_line = "yes"

    # 48x48 pixel portrait rendered at 2px/cell = 96x96 inside right passport box (678..774, 81..177)
    avatar_grid = len(PASSPORT_AVATAR_48)
    avatar_cell = 96 / avatar_grid
    avatar_svg = grid_to_paths(PASSPORT_AVATAR_48, AVATAR_PALETTE, 678, 81, avatar_cell)

    # Deterministic Code-128 style vector barcode derived from the real handle
    bc_pattern = make_barcode_pattern(f"{pr['login']}|transit-boarding|barcode|194", 194)
    bc_d = barcode_path(629, 224, 194, 38, bc_pattern)

    # 4 Boarding Boxes mapped transparently to real profile stats:
    # GATE  = 4 flagship repositories selected on this README
    # SEAT  = 7 public repositories (6 active + 1 empty)
    # CLASS = OSS / primary language mix
    # MILES = 1 total star / 2 followers / 0 forks
    boarding_boxes = [
        ("GATE", f"{pr['flagship_count']:02d}", "Flagship Systems", p["accent"]),
        ("SEAT", f"{pr['public_repos']:02d}", "Public Repositories", p["secondary"]),
        ("CLASS", "OSS", "Python · Web · AI", p["tertiary"]),
        ("MILES", f"{pr['total_stars']:02d}★", f"{pr['followers']} Followers · {pr['total_forks']} Forks", p["highlight"]),
    ]
    boxes_svg: list[str] = []
    for idx, (lbl, val, sub, col) in enumerate(boarding_boxes):
        bx = 24 + idx * 143
        bw = 133
        boxes_svg.append(
            f'<rect x="{bx}" y="210" width="{bw}" height="72" rx="4" fill="{box_fill}" stroke="{p["borderSoft"]}" stroke-width="1.1"/>'
            f'<rect x="{bx + 1}" y="211" width="{bw - 2}" height="3" rx="1" fill="{col}"/>'
            f'<text x="{bx + 10}" y="228" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="0.9" fill="{p["muted"]}">{lbl}</text>'
            f'<text x="{bx + 10}" y="254" font-family="{FONT_MONO}" font-size="20" font-weight="800" fill="{p["ink"]}">{escape(val)}</text>'
            + (
                f'<line x1="{bx + 8}" y1="246.5" x2="{bx + bw - 8}" y2="246.5" stroke="{p["bg"]}" stroke-opacity="0.55" stroke-width="0.9"/>'
                if flap_line
                else ""
            )
            + f'<text x="{bx + 10}" y="272" font-family="{FONT_SANS}" font-size="9.6" fill="{p["sub"]}">{escape(sub)}</text>'
        )

    # Boarding status badge colors
    status_bg = p["tertiary"] if mode == "light" else "#102820"
    status_fg = "#FFFFFF" if mode == "light" else p["tertiary"]
    status_stroke = p["tertiary"]
    led_color = "#FFFFFF" if mode == "light" else p["tertiary"]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label={quoteattr(display_alt)}>
  <title>{escape(display_alt)}</title>
  <defs>
    <clipPath id="clip-{uid}">
      <path d="{outline}"/>
    </clipPath>
    <pattern id="dots-{uid}" width="12" height="12" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.7" fill="{p["patternFg"]}" fill-opacity="{0.55 if mode == 'light' else 0.45}"/>
    </pattern>
  </defs>
  <style>
    @keyframes led_{uid} {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.22; }} }}
    .led-{uid} {{ animation: led_{uid} 1.8s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{ .led-{uid} {{ animation: none !important; }} }}
  </style>

  <!-- Clipped Ticket Stock Interior -->
  <g clip-path="url(#clip-{uid})">
    <rect x="0" y="0" width="{nx}" height="{h}" fill="{p["bg"]}"/>
    <rect x="0" y="44" width="{nx}" height="{h - 44}" fill="url(#dots-{uid})"/>
    <rect x="{nx}" y="0" width="{w - nx}" height="{h}" fill="{stub_body_fill}"/>

    <!-- Top Boarding Pass Header Band -->
    <rect x="0" y="0" width="{nx}" height="44" fill="{left_hdr_fill}"/>
    <rect x="{nx}" y="0" width="{w - nx}" height="44" fill="{stub_hdr_fill}"/>
    {top_bars}
    {header_rule}

    <!-- Left Airline / Rail Emblem & Masthead -->
    <g transform="translate(22, 14)" fill="{left_hdr_ink}" aria-hidden="true">
      <polygon points="0,8 14,2 10,8 14,14"/>
      <rect x="16" y="6.5" width="7" height="3" rx="1"/>
    </g>
    <text x="52" y="27" font-family="{FONT_MONO}" font-size="11" font-weight="800" letter-spacing="1.1" fill="{left_hdr_ink}">GITSKINS EXPRESS · BOARDING PASS</text>
    <text x="{nx - 22}" y="27" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="0.8" fill="{left_hdr_sub}">FLIGHT {escape(pr["flight"])} · INTL</text>

    <!-- Right Detachable Stub Header -->
    <text x="{nx + 18}" y="27" font-family="{FONT_MONO}" font-size="10.2" font-weight="800" letter-spacing="1" fill="{stub_hdr_ink}">PASSENGER STUB</text>
    <text x="{w - 20}" y="27" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" font-weight="800" fill="{stub_hdr_ink}">{pr["public_repos"]:02d}</text>

    <!-- Main Left Route Header: DEV -> OSS -->
    <text x="26" y="64" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="1" fill="{p["muted"]}">ORIGIN // LOCAL</text>
    <text x="24" y="100" font-family="{FONT_SANS}" font-size="34" font-weight="800" letter-spacing="-0.5" fill="{p["ink"]}">DEV</text>

    <!-- Crisp Vector Flight Path & Airplane Icon -->
    <circle cx="114" cy="86" r="3.5" fill="none" stroke="{p["accent"]}" stroke-width="1.8"/>
    <line x1="121" y1="86" x2="152" y2="86" stroke="{p["borderSoft"]}" stroke-width="1.5" stroke-dasharray="3 3"/>
    <path d="M 157 86 L 169 86 L 164 78 L 167 78 L 175 86 L 182 86 C 184 86 184 88 182 88 L 175 88 L 167 96 L 164 96 L 169 88 L 157 88 L 154 91 L 152 91 L 154 87 L 152 83 L 154 83 Z" fill="{p["accent"]}"/>
    <line x1="188" y1="86" x2="219" y2="86" stroke="{p["borderSoft"]}" stroke-width="1.5" stroke-dasharray="3 3"/>
    <circle cx="226" cy="86" r="3.5" fill="{p["accent"]}"/>
    <text x="170" y="106" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.2" font-weight="700" letter-spacing="0.8" fill="{p["muted"]}">NON-STOP · 2026</text>

    <text x="242" y="64" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="1" fill="{p["muted"]}">DEST // OPEN SOURCE</text>
    <text x="240" y="100" font-family="{FONT_SANS}" font-size="34" font-weight="800" letter-spacing="-0.5" fill="{p["ink"]}">OSS</text>

    <!-- Boarding LED Status Pill & Live Profile URL -->
    <rect x="466" y="56" width="120" height="22" rx="11" fill="{status_bg}" stroke="{status_stroke}" stroke-width="1.1"/>
    <circle class="led-{uid}" cx="481" cy="67" r="3.5" fill="{led_color}"/>
    <text x="492" y="70.5" font-family="{FONT_MONO}" font-size="9.5" font-weight="800" letter-spacing="0.8" fill="{status_fg}">BOARDING</text>
    <text x="586" y="99" text-anchor="end" font-family="{FONT_MONO}" font-size="9.8" font-weight="700" fill="{p["sub"]}">{escape(pr["profile_url_short"])}</text>

    <line x1="24" y1="116.5" x2="586" y2="116.5" stroke="{p["borderSoft"]}" stroke-width="1"/>

    <!-- Passenger Name & Bio -->
    <text x="26" y="134" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="1" fill="{p["muted"]}">PASSENGER / GITHUB HANDLE</text>
    <text x="586" y="134" text-anchor="end" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="0.8" fill="{p["muted"]}">PNR · {escape(pr["pnr"])}</text>
    <text x="25" y="169" font-family="{FONT_MONO}" font-size="31" font-weight="800" letter-spacing="1.2" fill="{p["ink"]}">{escape(pr["handle_upper"])}</text>
    <rect x="478" y="148" width="108" height="20" rx="3" fill="{p["patternBg"]}" stroke="{p["borderSoft"]}" stroke-width="1"/>
    <text x="532" y="161.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="{p["sub"]}">{escape(pr["lang_pill"])}</text>
    <text x="26" y="193" font-family="{FONT_SANS}" font-size="12.5" font-weight="600" fill="{p["sub"]}">{escape(pr["bio_line"])}</text>

    <!-- 4 Boarding Stat Boxes -->
    {"".join(boxes_svg)}

    <!-- Right Detachable Tear-Off Stub Content (x=608..845) -->
    <text x="726" y="63" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="1" fill="{p["muted"]}">PASSPORT ID · {avatar_grid}×{avatar_grid}</text>

    <!-- Framed Passport Pixel Portrait Box -->
    <rect x="668" y="71" width="116" height="116" rx="4" fill="{p["surface"]}" stroke="{p["border"]}" stroke-width="1.4"/>
    <rect x="674" y="77" width="104" height="104" fill="{p["bg"]}" stroke="{p["borderSoft"]}" stroke-width="0.9"/>
    <!-- Passport Photo Corner Mount Ticks -->
    <path d="M 671 82 V 74 H 679" fill="none" stroke="{p["accent"]}" stroke-width="1.8"/>
    <path d="M 773 74 H 781 V 82" fill="none" stroke="{p["accent"]}" stroke-width="1.8"/>
    <path d="M 671 176 V 184 H 679" fill="none" stroke="{p["accent"]}" stroke-width="1.8"/>
    <path d="M 773 184 H 781 V 176" fill="none" stroke="{p["accent"]}" stroke-width="1.8"/>
    {avatar_svg}
    <!-- Calm Boarding Status LED on Passport Badge -->
    <circle class="led-{uid}" cx="772" cy="83" r="3" fill="{p["tertiary"]}"/>

    <!-- Stub Mini Route & Sequence -->
    <text x="628" y="206" font-family="{FONT_MONO}" font-size="10.2" font-weight="800" fill="{p["ink"]}">DEV → OSS</text>
    <text x="824" y="206" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{p["accent"]}">SEQ {escape(pr["stub_seq"])}</text>
    <line x1="628" y1="214.5" x2="824" y2="214.5" stroke="{p["borderSoft"]}" stroke-width="1" stroke-dasharray="3 2"/>

    <!-- Sharp Vector Barcode Strip -->
    <rect x="624" y="220" width="204" height="46" rx="3" fill="{p["surface"]}" stroke="{p["borderSoft"]}" stroke-width="0.9"/>
    <path fill="{p["ink"]}" shape-rendering="crispEdges" d="{bc_d}"/>
    <text x="726" y="281" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" letter-spacing="1.2" fill="{p["muted"]}">JN07 · 2026 · {escape(pr["handle_upper"])}</text>

    <!-- Vertical Dashed Perforation Line -->
    <line x1="{nx}" y1="15" x2="{nx}" y2="{h - 15}" stroke="{p["borderSoft"]}" stroke-width="1.6" stroke-dasharray="4 4"/>
  </g>

  <!-- Crisp Outer Notched Ticket Border -->
  <path d="{outline}" fill="none" stroke="{p["border"]}" stroke-width="1.5"/>
</svg>"""


def build_button(line_code: str, text: str, col_key: str, primary: bool, mode: str, p: dict[str, str]) -> str:
    h = 30
    w = max(148, int(len(text) * 7.2) + 74)
    line_col = p[col_key]
    line_fg = badge_fg(col_key, mode, p)

    if primary:
        bg = p["accent"]
        fg = p["accentFg"]
        pill_bg = p["accentFg"]
        pill_fg = p["accent"]
        div_col = p["accentFg"]
        border_col = p["border"] if mode == "light" else p["accent"]
    else:
        bg = p["surface"]
        fg = p["ink"]
        pill_bg = line_col
        pill_fg = line_fg
        div_col = p["borderSoft"]
        border_col = p["border"]

    # Ticket pill path with right semicircular validation punch notch
    x0, y0, x1, y1, r, nr = 1, 1, w - 1, h - 1, 5, 4
    btn_path = (
        f"M {x0 + r} {y0} H {x1 - r} A {r} {r} 0 0 1 {x1} {y0 + r} "
        f"V {15 - nr} A {nr} {nr} 0 0 0 {x1} {15 + nr} "
        f"V {y1 - r} A {r} {r} 0 0 1 {x1 - r} {y1} "
        f"H {x0 + r} A {r} {r} 0 0 1 {x0} {y1 - r} "
        f"V {y0 + r} A {r} {r} 0 0 1 {x0 + r} {y0} Z"
    )
    aria = f"[{line_code}] {text}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label={quoteattr(aria)}>
  <path d="{btn_path}" fill="{bg}" stroke="{border_col}" stroke-width="1.3"/>
  <rect x="6" y="5" width="28" height="20" rx="10" fill="{pill_bg}"/>
  <text x="20" y="18.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="800" fill="{pill_fg}">{escape(line_code)}</text>
  <line x1="40" y1="6" x2="40" y2="24" stroke="{div_col}" stroke-opacity="0.55" stroke-width="1" stroke-dasharray="2 2"/>
  <text x="48" y="19" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{fg}">{escape(text)}</text>
  <text x="{w - 11}" y="19" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{fg}" fill-opacity="0.72">↗</text>
</svg>"""


def build_section(line_code: str, title: str, right: str, col_key: str, mode: str, p: dict[str, str]) -> str:
    w, h = 846, 40
    col = p[col_key]
    fg = badge_fg(col_key, mode, p)
    aria = f"{line_code} — {title}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label={quoteattr(aria)}>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="5" fill="{p["surface"]}" stroke="{p["border"]}" stroke-width="1.4"/>
  <rect x="2" y="34" width="{w - 4}" height="4" rx="1" fill="{col}"/>
  <!-- Metro Line Badge Circle -->
  <circle cx="24" cy="18.5" r="11.5" fill="{col}"/>
  <text x="24" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="800" fill="{fg}">{escape(line_code)}</text>
  <!-- Wayfinding Route Arrow -->
  <path d="M 44 18.5 H 58 M 53 13.5 L 59 18.5 L 53 23.5" fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <text x="68" y="22.5" font-family="{FONT_SANS}" font-size="13.5" font-weight="800" letter-spacing="0.4" fill="{p["ink"]}">{escape(title)}</text>
  <line x1="628" y1="9" x2="628" y2="28" stroke="{p["borderSoft"]}" stroke-width="1"/>
  <text x="{w - 16}" y="22" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="0.6" fill="{p["muted"]}">{escape(right)}</text>
</svg>"""


def build_card(
    idx: int,
    name: str,
    line_code: str,
    tag: str,
    route_tag: str,
    desc1: str,
    desc2: str,
    stack: str,
    mode: str,
    p: dict[str, str],
) -> str:
    w, h = 417, 196
    ny = 148
    uid = f"tc-{idx}-{mode}"
    col_keys = ["accent", "secondary", "tertiary", "highlight"]
    ck = col_keys[idx % 4]
    col = p[ck]
    fg = badge_fg(ck, mode, p)
    station_code = f"ST-0{idx + 1}"
    outline = card_ticket_path(w, h, ny, notch_r=6, corner_r=6)

    # Adaptive station title size so every real project name clears the route badge
    if len(name) <= 15:
        title_size = 22
    elif len(name) <= 20:
        title_size = 20
    else:
        title_size = 18.5

    # Compact 27px stub barcode glyph on right side of bottom fare row
    mini_bc = barcode_path(312, 162, 28, 16, [2, 1, 1, 2, 3, 1, 1, 1, 2, 2, 1, 1, 2, 1, 2, 1, 3])

    aria = f"{station_code} {name} — {tag.title()} station"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label={quoteattr(aria)}>
  <title>{station_code} {escape(name)} — Transit Station Card</title>
  <defs>
    <clipPath id="clip-{uid}">
      <path d="{outline}"/>
    </clipPath>
  </defs>
  <g clip-path="url(#clip-{uid})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{p["surface"]}"/>
    <!-- Top Transit Route Bar -->
    <rect x="0" y="0" width="{w}" height="44" fill="{p["patternBg"]}"/>
    <line x1="0" y1="44.5" x2="{w}" y2="44.5" stroke="{p["borderSoft"]}" stroke-width="1"/>

    <!-- Station Code Pill -->
    <rect x="14" y="11" width="52" height="22" rx="11" fill="{col}"/>
    <text x="40" y="25.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="800" fill="{fg}">{station_code}</text>

    <!-- Colored Horizontal Metro Route Bar + Circular Interchange Nodes (○—●—○) -->
    <line x1="80" y1="22" x2="262" y2="22" stroke="{col}" stroke-width="3" stroke-linecap="round"/>
    <circle cx="84" cy="22" r="4.5" fill="{p["surface"]}" stroke="{col}" stroke-width="2.2"/>
    <circle cx="172" cy="22" r="6.5" fill="{p["surface"]}" stroke="{col}" stroke-width="2.4"/>
    <circle cx="172" cy="22" r="3" fill="{col}"/>
    <circle cx="260" cy="22" r="4.5" fill="{p["surface"]}" stroke="{col}" stroke-width="2.2"/>

    <!-- Right Line Category Tag (high-contrast ink) -->
    <text x="401" y="25.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="0.5" fill="{p["ink"]}">{escape(line_code)} · {escape(tag)}</text>

    <!-- Station Title & Route Code -->
    <text x="18" y="79" font-family="{FONT_SANS}" font-size="{title_size}" font-weight="800" fill="{p["ink"]}">{escape(name)}</text>
    <rect x="316" y="61" width="84" height="20" rx="3" fill="{p["bg"]}" stroke="{p["borderSoft"]}" stroke-width="1"/>
    <text x="358" y="74.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="{p["sub"]}">{escape(route_tag)}</text>

    <!-- Crisp 2-Line Description -->
    <text x="18" y="106" font-family="{FONT_SANS}" font-size="12.3" fill="{p["sub"]}">{escape(desc1)}</text>
    <text x="18" y="126" font-family="{FONT_SANS}" font-size="12.3" fill="{p["sub"]}">{escape(desc2)}</text>

    <!-- Perforated Bottom Fare / Spec Ticket Stub -->
    <rect x="0" y="{ny}" width="{w}" height="{h - ny}" fill="{p["bg"]}"/>
    <line x1="12" y1="{ny + 0.5}" x2="{w - 12}" y2="{ny + 0.5}" stroke="{p["borderSoft"]}" stroke-width="1.3" stroke-dasharray="4 3"/>
    <rect x="18" y="167" width="6" height="6" rx="1" fill="{col}"/>
    <text x="30" y="174" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{p["sub"]}">SPEC // {escape(stack)}</text>
    <path fill="{p["muted"]}" shape-rendering="crispEdges" d="{mini_bc}"/>
    <text x="400" y="174" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="800" fill="{p["ink"]}">BOARD ↗</text>
  </g>
  <path d="{outline}" fill="none" stroke="{p["border"]}" stroke-width="1.4"/>
</svg>"""


def alt_attr(text: str) -> str:
    return escape(text, {'"': "&quot;"})


def picture_block(asset_base: str, alt: str, attrs: str, indent: str = "") -> str:
    return (
        f'{indent}<picture>\n'
        f'{indent}  <source media="(prefers-color-scheme: dark)" srcset="./assets/{asset_base}-dark.svg">\n'
        f'{indent}  <img src="./assets/{asset_base}-light.svg" alt="{alt_attr(alt)}" {attrs}>\n'
        f'{indent}</picture>'
    )


def build_readme(all_asset_names: set[str]) -> str:
    pr = PROFILE
    hero_alt = f"{pr['display_name']} (@{pr['login']}) — Transit & Boarding Pass GitHub Profile"
    lines: list[str] = [
        "<!-- Transit & Boarding Pass profile skin · generated by generator.py from live GitHub data -->",
        "",
        "<p>",
        f'  <a href="{pr["profile_url"]}">',
        picture_block("hero", hero_alt, 'width="100%"', "    "),
        "  </a>",
        "</p>",
        "",
        "<p>",
    ]
    for b in BUTTONS:
        alt = f'[{b["line_code"]}] {b["text"]}'
        lines.append(
            f'  <a href="{b["href"]}"><picture><source media="(prefers-color-scheme: dark)" '
            f'srcset="./assets/btn-{b["id"]}-dark.svg"><img src="./assets/btn-{b["id"]}-light.svg" '
            f'alt="{alt_attr(alt)}" height="30"></picture></a>'
        )
    lines += ["</p>", ""]

    # Work section signboard
    work_sec = next(s for s in SECTIONS if s["id"] == "work")
    lines += [
        "<p>",
        picture_block("sec-work", work_sec["alt"], 'width="100%"', "  "),
        "</p>",
        "",
    ]

    # 2x2 project transfer cards
    for row in (FLAGSHIPS[0:2], FLAGSHIPS[2:4]):
        cards_html = []
        for c in row:
            cards_html.append(
                f'<a href="{c["href"]}"><picture><source media="(prefers-color-scheme: dark)" '
                f'srcset="./assets/card-{c["id"]}-dark.svg"><img src="./assets/card-{c["id"]}-light.svg" '
                f'alt="{alt_attr(c["aria"])}" width="49%"></picture></a>'
            )
        lines += ["<p>", "  " + "&nbsp;".join(cards_html), "</p>"]
    lines.append("")

    # Activity section signboard + zero-503 real Markdown departure log
    act_sec = next(s for s in SECTIONS if s["id"] == "activity")
    lines += [
        "<p>",
        picture_block("sec-activity", act_sec["alt"], 'width="100%"', "  "),
        "</p>",
        "",
        "| LINE | STATION | STACK | LAST DEPARTURE | STATUS |",
        "| :--- | :--- | :--- | :---: | :--- |",
    ]
    for line_code, name, url, stack, pushed, status in REPO_LOG:
        lines.append(f"| `{line_code}` | [{name}]({url}) | {stack} | `{pushed}` | {status} |")
    lines += [
        "",
        "---",
        "",
        "<p align=\"center\"><sub>Transit &amp; Boarding Pass · 22 local SVG modules · Light / Dark via "
        "<code>&lt;picture&gt;</code> · zero external widgets</sub></p>",
        "",
    ]

    readme = "\n".join(lines)

    # Ensure every referenced asset actually exists in the generated set
    refs = set(re.findall(r"\./assets/([A-Za-z0-9._-]+\.svg)", readme))
    missing = refs - all_asset_names
    if missing:
        raise SystemExit(f"[transit-boarding] README references missing assets: {sorted(missing)}")
    return readme


def audit_text(name: str, text: str) -> list[str]:
    """Strict XML/GitHub-safety + zero-demo-leakage gate."""
    errors: list[str] = []
    if re.search(r"<script[\s>]", text, re.I):
        errors.append("forbidden <script> tag")
    if re.search(r"\son[a-z]+\s*=", text, re.I):
        errors.append("forbidden inline on*= handler")
    if re.search(r"<image[^>]+href\s*=\s*[\"']https?:", text, re.I):
        errors.append("external remote <image> URL")
    if re.search(r"@keyframes\b", text) and not re.search(r"prefers-reduced-motion\s*:\s*reduce", text):
        errors.append("@keyframes without prefers-reduced-motion guard")
    # Banned template/demo strings, assembled so this source file itself carries none.
    banned = [
        "Furina" + "-he",
        "Never" + "GiveUp",
        "cloud" + "link",
        "open" + "pet",
        "my" + "furina",
        "blessc" + ".com",
    ]
    for token in banned:
        if token.lower() in text.lower():
            errors.append(f"demo string leak: {token}")
    return errors


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Clean stale SVGs so removed demo assets cannot linger
    for old in OUT_DIR.glob("*.svg"):
        old.unlink()

    files: dict[str, str] = {}
    for mode, pal in PALETTES.items():
        files[f"hero-{mode}.svg"] = build_hero(mode, pal)
        for sec in SECTIONS:
            files[f"sec-{sec['id']}-{mode}.svg"] = build_section(
                sec["line_code"], sec["title"], sec["right"], sec["color"], mode, pal
            )
        for b in BUTTONS:
            files[f"btn-{b['id']}-{mode}.svg"] = build_button(
                b["line_code"], b["text"], b["color"], b["primary"], mode, pal
            )
        for idx, c in enumerate(FLAGSHIPS):
            files[f"card-{c['id']}-{mode}.svg"] = build_card(
                idx, c["name"], c["line_code"], c["tag"], c["route_tag"],
                c["desc1"], c["desc2"], c["stack"], mode, pal
            )

    for fname, svg in files.items():
        # Strict XML parse
        ET.fromstring(svg)
        errs = audit_text(fname, svg)
        if errs:
            raise SystemExit(f"[transit-boarding] audit failed for {fname}: {errs}")
        (OUT_DIR / fname).write_text(svg, encoding="utf-8")

    readme = build_readme(set(files))
    errs = audit_text("README.md", readme)
    if errs:
        raise SystemExit(f"[transit-boarding] audit failed for README.md: {errs}")
    README_PATH.write_text(readme, encoding="utf-8")

    print(f"[transit-boarding] Generated, strict-XML-validated and demo-audited {len(files)} SVGs + README.md")


if __name__ == "__main__":
    main()
