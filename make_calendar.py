#!/usr/bin/env python3
"""
Countdown calendar website builder
==================================

Edit the settings and the 12 cards below, then run:

    python3 make_calendar.py            # builds the site into ./countdown-site/
    python3 make_calendar.py --serve    # builds it AND opens a preview in your browser

The output is one file, countdown-site/index.html. Upload that file to any
static host (GitHub Pages, Netlify Drop, etc.) and send the link.

Tips
- Add #preview to the end of the link to unlock every door for yourself.
  Send the link WITHOUT #preview: doors then open one per day at midnight,
  in the viewer's own time zone.
- Card notes are encoded in the page so they can't be read at a glance in
  "View source". This only discourages peeking; it is not real security.
- Use "\n" inside a note for a line break.
"""

import argparse
import base64
import functools
import http.server
import json
import pathlib
import socketserver
import webbrowser

# ── Settings ────────────────────────────────────────────────────────────────
RECIPIENT = "Johnn Mantou"   # shown as "For ..." in the title
FIRST_NAME = "Johnn"         # used in the preview-mode banner
NICKNAME = "Mantou"          # used in "Patience, Mantou!" when a locked door is tapped
SENDER = "Eileen Kuo"        # shown as "from ..."
YEAR = 2026                  # doors are Dec 13–24 of this year
OUTPUT_DIR = "countdown-site"

# ── Cover colours (the pastels) ─────────────────────────────────────────────
CREAM, PALE_BLUE, LAVENDER = "#f8f4ea", "#d2e1ef", "#dcd3e8"
MINT, PEACH, SLATE = "#cfe5da", "#f5d6c2", "#c9d7da"
INK = "#2b2622"  # dark text/icon colour on the covers

# ── The 12 cards ────────────────────────────────────────────────────────────
# Flip card:  {"bg": colour, "ink": colour, "icon": name, "title": cover text, "note": back text}
# Paper slip: {"slip": True, "note": text}
# Icons available: bell, heart, cat, bow, wreath, house, mitten, candle,
#                  mug, bun, ticket, question, letter, moon, star, gift
CARDS = {
    13: {"bg": CREAM, "ink": INK, "icon": "bell",
         "title": "Hello, welcome to the 2026 countdown calendar.",
         "note": "I believe this might be your first-ever countdown calendar. I tried to make 12 different pieces of content and i hope you like it hehehehe :))\n\n12 doors, 12 days, all of us. No peeking ahead (I'll know)."},
    14: {"bg": PALE_BLUE, "ink": INK, "icon": "heart",
         "title": "Current mood:",
         "note": "Missing you. 100%.\nBattery low."},
    15: {"bg": LAVENDER, "ink": INK, "icon": "cat",
         "title": "COUPON: Good for one forgiveness. Any reason.",
         "note": "Hand this over and\nall is forgiven.\nEven the thing\nyou are thinking of. 😜"},
    16: {"bg": MINT, "ink": INK, "icon": "heart",
         "title": "Reminder:",
         "note": "You've got this.\nI'm very proud of you."},
    17: {"bg": PEACH, "ink": INK, "icon": "bow",
         "title": "Guess the sentence I keep in my heart",
         "note": "“I know you will not feel comfortable staying there, so I will not put you in that situation.”\n☺️"},
    18: {"bg": SLATE, "ink": INK, "icon": "wreath",
         "title": "Which you do I fall for every single time?",
         "note": "Sporty you, smart you, and the you who treats me like a PRINCESS ( I am ).\n👸🏻👧🏻"},
    19: {"slip": True,
         "note": "Name one thing you want to do with me in 2027"},
    20: {"bg": LAVENDER, "ink": INK, "icon": "house",
         "title": "Our relationship, in one word:",
         "note": "Your one word, plus a short line on why"},
    21: {"bg": PALE_BLUE, "ink": INK, "icon": "mitten",
         "title": "If we could replay one day, which?",
         "note": "The day we went to watch odyssey (good food, good time, my good outfit), how about you?"},
    22: {"slip": True,
         "note": "Pick the restaurant for our next date. You have 1 hour. hehehehe"},
    23: {"bg": MINT, "ink": INK, "icon": "candle",
         "title": "Before the last door, tell me one thing.",
         "note": "which of my habits do you secretly love?"},
    24: {"bg": PEACH, "ink": INK, "icon": "heart",
         "title": "What comes after door 12?",
         "note": "More dates, more trips, and more us. Can't wait.\nI love you"},
}

ICONS = {"bell", "heart", "cat", "bow", "wreath", "house", "mitten", "candle",
         "mug", "bun", "ticket", "question", "letter", "moon", "star", "gift"}


def html_escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))


def js_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("'", "\\'")


def check_cards() -> None:
    missing = [d for d in range(13, 25) if d not in CARDS]
    if missing:
        raise SystemExit(f"Missing cards for Dec {missing}")
    for d, c in CARDS.items():
        if "note" not in c:
            raise SystemExit(f"Dec {d}: every card needs a 'note'")
        if not c.get("slip"):
            for key in ("bg", "ink", "icon", "title"):
                if key not in c:
                    raise SystemExit(f"Dec {d}: flip cards need '{key}'")
            if c["icon"] not in ICONS:
                raise SystemExit(f"Dec {d}: unknown icon '{c['icon']}'. Choose from: {', '.join(sorted(ICONS))}")


def build() -> pathlib.Path:
    check_cards()
    cards_json = json.dumps({str(k): v for k, v in CARDS.items()}, ensure_ascii=False)
    encoded = base64.b64encode(cards_json.encode("utf-8")).decode("ascii")
    page = (TEMPLATE
            .replace("__CARDS__", encoded)
            .replace("__RECIPIENT__", html_escape(RECIPIENT))
            .replace("__FIRST__", html_escape(FIRST_NAME))
            .replace("__SENDER__", html_escape(SENDER))
            .replace("__NICK__", js_escape(NICKNAME))
            .replace("__YEAR__", str(int(YEAR))))
    out_dir = pathlib.Path(__file__).resolve().parent / OUTPUT_DIR
    out_dir.mkdir(exist_ok=True)
    out = out_dir / "index.html"
    out.write_text(page, encoding="utf-8")
    print(f"Built {out}")
    return out_dir


def serve(folder: pathlib.Path, port: int) -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        url = f"http://localhost:{port}/#preview"
        print(f"Previewing at {url}  (press Ctrl+C to stop)")
        webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the countdown calendar website.")
    parser.add_argument("--serve", action="store_true", help="preview the site in your browser after building")
    parser.add_argument("--port", type=int, default=8000, help="port for --serve (default 8000)")
    args = parser.parse_args()
    folder = build()
    if args.serve:
        serve(folder, args.port)
    else:
        print("Open countdown-site/index.html in a browser (add #preview to the end of the address to see every door),")
        print("or run:  python3 make_calendar.py --serve")


# ── Page template (no need to edit below) ─────────────────────────────────
TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>For __RECIPIENT__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@500;700&family=Coming+Soon&family=Fredoka:wght@600&family=Special+Elite&display=swap" rel="stylesheet">
<style>
/* VOICE: quiet, handmade, tender — a felt gift hanging on a wall.
   IDEA: a red felt advent house cut with pinking shears, twelve stitched doors, one opens per day.
   PICTURE: the house itself, centred, with flat felt icons on each door; doors swing open on a hinge.
   COLOUR and TYPE: warm paper-grey wall, felt red, felt yellow/green/blue/orange/pink icons; Coming Soon handwriting, Special Elite date stamps, Caveat notes.
   LAYOUT: handwritten title, the house as the whole first screen, a ticking countdown under it. */
:root{color-scheme:light;--wall:#e3e0db;--ink:#2b2622;--mute:#6f6861;--felt:#c62b2e;--feltd:#a92225;--paper:#fbf4e8;--accent:#f6d33c}
*{box-sizing:border-box;min-width:0}
body{margin:0;min-height:100vh;background:var(--wall);color:var(--ink);font:16px/1.55 "Coming Soon",system-ui,sans-serif;overflow-x:clip}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body>

<style>
header{text-align:center;padding:clamp(28px,5vw,48px) 16px 8px}
h1{font:400 clamp(34px,6vw,52px)/1.05 "Coming Soon",cursive;margin:0;letter-spacing:.01em;text-wrap:balance}
.from{margin:10px 0 0;font-size:clamp(17px,2.4vw,21px);color:var(--mute)}
.pv{display:none;max-width:560px;margin:16px auto 0;padding:10px 14px;border-radius:10px;background:#fff7d1;border:1px solid #e9d27a;font:14px/1.45 system-ui,sans-serif;color:#4a3d0a}
.preview .pv{display:block}
</style>
<header>
  <h1>For __RECIPIENT__</h1>
  <p class="from">from __SENDER__</p>
  <p class="pv">Preview mode: every door is unlocked so you can read the notes. Share the link <strong>without</strong> #preview at the end, and __FIRST__'s doors will open one day at a time.</p>
</header>

<style>
main{display:grid;place-items:center;padding:clamp(16px,3vw,32px) 12px 8px}
.house{position:relative;width:min(560px,100%);padding:20% 4% 4.5%;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 1 0 0 0 0 .85 0 0 0 0 .85 0 0 0 .22 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E"),var(--felt);filter:drop-shadow(0 10px 14px #0000002e)}
.hook{position:absolute;left:50%;top:7.5%;width:8%;height:2.6%;transform:translateX(-50%);border-radius:99px;background:var(--wall);box-shadow:inset 0 2px 3px #0003}
.grid{display:grid;width:100%;aspect-ratio:1.157/1;grid-template-columns:repeat(12,minmax(0,1fr));grid-template-rows:15fr 21fr 22fr 20fr;gap:2.2%}
.door{position:relative;perspective:700px;border-radius:2px}
.inside{position:absolute;inset:0;background:var(--paper);box-shadow:inset 0 3px 8px #7a4a2a40;display:grid;place-items:center;text-align:center;color:#a3192d;font:700 clamp(15px,2.6vw,20px)/1.1 Caveat,cursive}
.inside svg{width:28%;max-width:34px;display:block;margin:0 auto 2px}
.leaf{position:absolute;inset:0;border:0;padding:0;margin:0;cursor:pointer;color:inherit;font:inherit;background:inherit;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 1 0 0 0 0 .85 0 0 0 0 .85 0 0 0 .2 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E"),var(--felt);box-shadow:0 0 0 1.5px #00000026,inset 0 0 0 1px #ffffff12;transform-origin:0 50%;transition:transform .8s cubic-bezier(.25,.9,.3,1.05);-webkit-tap-highlight-color:transparent;display:block;backface-visibility:hidden}
.leaf:focus-visible{outline:3px solid var(--accent);outline-offset:2px;z-index:2}
.leaf::after{content:"";position:absolute;right:-1px;top:50%;width:9%;max-width:14px;aspect-ratio:1/2;transform:translateY(-50%);border-radius:99px 0 0 99px;background:var(--feltd);box-shadow:inset 2px 0 2px #0002}
.stamp{position:absolute;left:7%;top:6%;font:clamp(9px,1.7vw,12px)/1 "Special Elite",monospace;color:#f8e3d8;opacity:.85;white-space:nowrap}
.leaf svg{position:absolute;left:50%;top:56%;height:72%;max-width:84%;transform:translate(-50%,-50%);overflow:visible}
.o .leaf{transform:rotateY(-112deg);box-shadow:0 0 0 1.5px #00000026,6px 0 10px #0003}
.u:not(.o) .leaf::after{background:var(--accent);animation:glow 1.6s ease-in-out infinite}
@keyframes glow{50%{box-shadow:0 0 10px 2px #ffe58a}}
.shake .leaf{animation:shake .45s}
@keyframes shake{20%{transform:rotateY(-8deg)}40%{transform:rotateY(4deg)}60%{transform:rotateY(-4deg)}80%{transform:rotateY(1deg)}}
.d13{grid-area:1/4/2/7}.d14{grid-area:1/7/2/10}
.d15{grid-area:2/1/3/4}.d16{grid-area:2/4/3/7}.d17{grid-area:2/7/3/10}.d18{grid-area:2/10/3/13}
.d19{grid-area:3/1/4/6}.d20{grid-area:3/6/4/9}.d21{grid-area:3/9/4/13}
.d22{grid-area:4/1/5/5}.d23{grid-area:4/5/5/10}.d24{grid-area:4/10/5/13}
.count{text-align:center;margin:clamp(22px,4vw,40px) 16px 6px;font-size:clamp(18px,2.6vw,23px);color:var(--mute)}
.count b{font-weight:400;color:var(--ink);font-variant-numeric:tabular-nums;white-space:nowrap}
.hint{text-align:center;margin:0 16px 40px;font:14px/1.4 system-ui,sans-serif;color:var(--mute)}
.toast{position:fixed;left:50%;bottom:22px;transform:translate(-50%,16px);opacity:0;padding:10px 18px;border-radius:999px;background:#2b2622;color:#fff;font:15px/1.3 system-ui,sans-serif;transition:.25s;pointer-events:none;max-width:calc(100vw - 32px);text-align:center;z-index:9}
.toast.on{opacity:1;transform:translate(-50%,0)}
</style>
<main>
  <div class="house" id="house">
    <span class="hook"></span>
    <div class="grid" id="grid" aria-label="Twelve doors, December 13 to 24"></div>
  </div>
</main>
<p class="count" id="count">&nbsp;</p>
<p class="hint">One door opens each day at midnight, your time. Tap an open door to close it.</p>
<div class="toast" id="toast" role="status"></div>

<link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display&display=swap" rel="stylesheet">
<style>
.ov{position:fixed;inset:0;background:#2b2622a6;-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);display:none;place-items:center;align-content:center;gap:18px;padding:20px;z-index:5}
.ov.on{display:grid;animation:fade .25s}
@keyframes fade{from{opacity:0}}
.lbl{margin:0;font:clamp(15px,2.4vw,19px)/1 "Special Elite",monospace;letter-spacing:.12em;color:#f7ede2}
.flip{width:min(340px,78vw,calc((100vh - 190px)*.75));aspect-ratio:3/4;perspective:1400px;border:0;padding:0;background:none;cursor:pointer;animation:pop .45s cubic-bezier(.3,1.4,.5,1);-webkit-tap-highlight-color:transparent}
.flip:focus-visible{outline:3px solid var(--accent);outline-offset:6px;border-radius:16px}
@keyframes pop{from{transform:translateY(30px) scale(.9);opacity:0}}
.inner{position:relative;width:100%;height:100%;transform-style:preserve-3d;transition:transform .75s cubic-bezier(.3,.9,.3,1.05)}
.flip.back .inner{transform:rotateY(180deg)}
.face{position:absolute;inset:0;border-radius:14px;backface-visibility:hidden;-webkit-backface-visibility:hidden;box-shadow:0 20px 50px #0005;display:grid;place-content:center;justify-items:center;text-align:center;padding:12% 10% 18%;overflow:hidden}
.front svg{width:44%;max-width:150px;margin-bottom:9%}
.front h3{margin:0;font:400 clamp(25px,6.4vw,35px)/1.12 "DM Serif Display",Georgia,serif;text-wrap:balance}
.tap{position:absolute;left:0;right:0;bottom:7%;font:clamp(12px,2.2vw,14px)/1 "Special Elite",monospace;letter-spacing:.18em;opacity:.7}
.backf{transform:rotateY(180deg);color:#2b2622;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='p'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.7' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .55 0 0 0 0 .45 0 0 0 0 .3 0 0 0 .09 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23p)'/%3E%3C/svg%3E"),#faf6ec;padding:10%}
.backf p{margin:0;font:clamp(16px,3.6vw,20px)/1.65 "Coming Soon",cursive;white-space:pre-line}
.slip{display:none;width:min(600px,88vw);margin:0;padding:clamp(24px,5vw,44px) clamp(24px,6vw,56px);color:#2b2622;font:clamp(18px,3.4vw,23px)/1.75 "Coming Soon",cursive;text-align:left;white-space:pre-line;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='p'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.7' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .55 0 0 0 0 .45 0 0 0 0 .3 0 0 0 .09 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23p)'/%3E%3C/svg%3E"),#faf6ec;clip-path:polygon(0 2%,100% 0,100.5% 98%,.6% 100%);transform:rotate(-1.3deg);filter:drop-shadow(0 16px 30px #0006);animation:slipin .5s cubic-bezier(.3,1.3,.5,1)}
@keyframes slipin{from{transform:translateY(30px) rotate(3deg);opacity:0}}
.ov.isslip .slip{display:block}.ov.isslip .flip{display:none}
.ctl{display:flex;gap:12px;align-items:center}
.ctl button,.x{min-height:44px;min-width:44px;padding:0 14px;border-radius:999px;border:1.5px solid #f7ede280;background:#0000;color:#f7ede2;font:14px "Special Elite",monospace;letter-spacing:.08em;cursor:pointer}
.ctl button:disabled{opacity:.3;cursor:default}
.ctl button:focus-visible,.x:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.x{position:fixed;top:18px;right:18px;width:52px;height:52px;padding:0;border:2.5px solid #1d1917;background:#3a3431;color:#f7ede2;font:26px/1 system-ui;box-shadow:0 0 0 2px #f7ede240}
</style>
<div class="ov" id="ov" role="dialog" aria-modal="true" aria-labelledby="ndate">
  <button class="x" id="close" aria-label="Close">×</button>
  <p class="lbl" id="ndate"></p>
  <button class="flip" id="flip" aria-label="Flip card">
    <div class="inner">
      <div class="face front" id="front"></div>
      <div class="face backf"><p id="nmsg"></p></div>
    </div>
  </button>
  <p class="slip" id="slip"></p>
  <div class="ctl"><button id="prev" aria-label="Previous door">←</button><button id="nxt" aria-label="Next door">→</button></div>
</div>

<script>
{
const Y = __YEAR__;
const DAYS = [13,14,15,16,17,18,19,20,21,22,23,24];
const SH = (d) => `<path d="${d}" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" opacity=".85"/>`;
const COVER = {
  bell: `<path d="M38 8l12 7 12-7v13l-12-7-12 7z"/><path d="M50 18c-15 0-23 13-23 29v15l-9 12h64l-9-12V47c0-16-8-29-23-29z"/><rect x="12" y="74" width="76" height="5" rx="2"/><circle cx="50" cy="88" r="7"/>${SH('M37 42v20')}`,
  heart: `<path d="M50 90 13 53C1 41 7 14 30 14c9 0 16 6 20 13 4-7 11-13 20-13 23 0 29 27 17 39z"/>${SH('M23 38q2-11 13-13')}`,
  mug: `<path d="M30 26q-5-6 0-12q5-6 0-12M44 26q-5-6 0-12q5-6 0-12M58 26q-5-6 0-12q5-6 0-12" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/><path d="M68 46h6a12 12 0 0 1 0 24h-6" fill="none" stroke="currentColor" stroke-width="8"/><rect x="16" y="34" width="54" height="56" rx="9"/>${SH('M26 46v26')}`,
  bun: `<path d="M36 26q-6-7 0-14M50 22q-6-7 0-14M64 26q-6-7 0-14" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/><path d="M8 82Q10 34 50 32Q90 34 92 82Q50 92 8 82Z"/>${SH('M38 44q12-10 24 0')}`,
  ticket: `<path d="M6 28h88v14a9 9 0 0 0 0 18v14H6V60a9 9 0 0 0 0-18z"/><path d="M32 32v38" stroke="#fff" stroke-width="3" stroke-dasharray="5 5" opacity=".8"/><path d="M62 42l3 7 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z" fill="#fff" opacity=".85"/>`,
  question: `<circle cx="50" cy="50" r="40"/><text x="50" y="68" text-anchor="middle" font-family="DM Serif Display,Georgia,serif" font-size="52" fill="#fff">?</text>`,
  letter: `<rect x="8" y="22" width="84" height="58" rx="5"/><path d="M11 26l39 30 39-30" fill="none" stroke="#fff" stroke-width="3.5" opacity=".85"/><path d="M50 74l-9-9c-4-4-1-10 4-10 2 0 4 1 5 3 1-2 3-3 5-3 5 0 8 6 4 10z" fill="#fff" opacity=".9"/>`,
  moon: `<path d="M60 8a42 42 0 1 0 30 66A36 36 0 0 1 60 8z"/><path d="M84 18l2 5 5 2-5 2-2 5-2-5-5-2 5-2zM78 44l1.5 3.5 3.5 1.5-3.5 1.5-1.5 3.5-1.5-3.5-3.5-1.5 3.5-1.5z"/>${SH('M28 40q0-12 10-18')}`,
  cat: `<path d="M76 90q20 0 16-22" fill="none" stroke="currentColor" stroke-width="8" stroke-linecap="round"/><path d="M24 96q0-36 26-36t26 36z"/><path d="M32 38 30 10 47 25zM68 38l2-28-17 15z"/><circle cx="50" cy="40" r="19"/><path d="M40 40q3-4 6 0M54 40q3-4 6 0M46 47q4 3 8 0M40 82v14M60 82v14" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>`,
  bow: `<path d="M50 44C36 20 6 22 8 42c2 17 28 16 42 2zM50 44c14-24 44-22 42-2-2 17-28 16-42 2z"/><path d="M44 50 28 88l11-6 6 11 7-40zM56 50l16 38-11-6-6 11-7-40z"/><rect x="41" y="32" width="18" height="22" rx="4"/><path d="M18 40q12-9 23-1M59 39q11-8 23 1" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>`,
  wreath: `<circle cx="50" cy="44" r="27" fill="none" stroke="currentColor" stroke-width="7"/>${Array.from({length: 18}, (_, i) => { const a = 115 + i * 17.5; if (a > 425) return ''; const r = a * Math.PI / 180, x = 50 + 32 * Math.cos(r), y = 44 + 32 * Math.sin(r); return `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="9.5" ry="4.6" transform="rotate(${(a + 65).toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})"/>`; }).join('')}<path d="M50 78c-10-11-24-4-17 4 5 5 13 0 17-4zM50 78c10-11 24-4 17 4-5 5-13 0-17-4z"/><path d="M47 79 38 98l7-3 5 5 1-21zM53 79l9 19-7-3-5 5-1-21z"/>`,
  house: `<path d="M71 3q-4 5 0 9t0 9" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/><rect x="66" y="24" width="12" height="22"/><path d="M50 18 4 54h92z"/><rect x="16" y="52" width="68" height="42" rx="2"/><circle cx="50" cy="40" r="5" fill="#fff"/><rect x="24" y="62" width="12" height="12" rx="2" fill="#fff"/><rect x="64" y="62" width="12" height="12" rx="2" fill="#fff"/><path d="M42 94V78a8 8 0 0 1 16 0v16z" fill="#fff"/>`,
  mitten: `<ellipse cx="70" cy="50" rx="12" ry="9.5" transform="rotate(-28 70 50)"/><path d="M22 70V32a21 21 0 0 1 42 0v38z"/><rect x="18" y="66" width="50" height="26" rx="5"/><path d="M29 72v14M37 72v14M45 72v14M53 72v14M61 72v14" stroke="#fff" stroke-width="3" stroke-linecap="round"/><path d="M43 50l-8-8c-4-4-1-10 4-10 2 0 3 1 4 3 1-2 2-3 4-3 5 0 8 6 4 10z" fill="#fff"/>`,
  candle: `<path d="M50 2c-8 12-12 18-12 25a12 12 0 0 0 24 0c0-7-4-13-12-25z"/><path d="M50 16c-3 5-5 8-5 11a5 5 0 0 0 10 0c0-3-2-6-5-11z" fill="#fff"/><rect x="48.5" y="37" width="3" height="9"/><rect x="36" y="44" width="28" height="38" rx="3"/><path d="M42 46v12M58 46v15" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/><path d="M12 80h60q0 12-14 12H28q-16 0-16-12z"/><circle cx="78" cy="83" r="6" fill="none" stroke="currentColor" stroke-width="4"/>`,
  star: `<path d="M50 6 62 36 94 38 70 58 78 90 50 72 22 90 30 58 6 38 38 36Z"/>${SH('M40 42l4-10')}`,
  gift: `<path d="M50 30c-16-18-30 0-9 0M50 30c16-18 30 0 9 0" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"/><rect x="16" y="44" width="68" height="48" rx="3"/><rect x="10" y="30" width="80" height="16" rx="3"/><rect x="45" y="30" width="10" height="62" fill="#c62b2e"/>`
};
const CARDS = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob('__CARDS__'), ch => ch.charCodeAt(0))));
const W = '#fff', dots = (pts, c) => pts.map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r || 1.6}" fill="${c || W}"/>`).join('');
const spark = (x, y, s) => `<path d="M${x} ${y - s}L${x + s * .3} ${y - s * .3}L${x + s} ${y}L${x + s * .3} ${y + s * .3}L${x} ${y + s}L${x - s * .3} ${y + s * .3}L${x - s} ${y}L${x - s * .3} ${y - s * .3}Z" fill="#fff"/>`;
const flake = Array.from({length: 6}, (_, a) => `<g transform="rotate(${a * 60} 50 50)"><path d="M50 50V14M50 24l-8-8M50 24l8-8M50 36l-7-6M50 36l7-6"/></g>`).join('');
const ICONS = {
  13: `<text x="50" y="74" text-anchor="middle" font-family="Fredoka,sans-serif" font-weight="600" font-size="64" fill="#f6d33c" stroke="#d9a516" stroke-width="1.2">13</text>${dots([[12, 28], [90, 20], [86, 70, 1.2], [8, 82, 1.2]])}`,
  14: `<path d="M50 10 61 37 90 39 68 58 75 87 50 71 25 87 32 58 10 39 39 37Z" fill="#3f9b4c"/><path d="M50 30 55 43 69 44 58 53 62 67 50 59 38 67 42 53 31 44 45 43Z" fill="none" stroke="#bfe3b5" stroke-width="2"/>`,
  15: `<path d="M50 14 70 42H60L77 64H63L82 86H18L37 64H23L40 42H30Z" fill="#3a9447"/><rect x="45" y="86" width="10" height="9" fill="#8a5a2b"/><path d="M50 4l3 6 6 1-5 4 1 6-5-3-5 3 1-6-5-4 6-1z" fill="#f6d33c"/><path d="M38 44q12 8 24 0M30 66q20 10 40 0" fill="none" stroke="#f6e7a5" stroke-width="2" stroke-dasharray="3 4"/>${dots([[44, 54, 2.2], [58, 74, 2.2], [36, 78, 2.2]], '#f6d33c')}`,
  16: `<path d="M38 26q-6-7 0-14M50 22q-6-7 0-14M62 26q-6-7 0-14" fill="none" stroke="#fbf3e4" stroke-width="3" stroke-linecap="round"/><path d="M14 76Q16 34 50 32Q84 34 86 76Q50 86 14 76Z" fill="#fbf3e4"/><path d="M40 42q10-9 20 0" fill="none" stroke="#e2cfac" stroke-width="2.5" stroke-linecap="round"/><circle cx="41" cy="60" r="2.6" fill="#3b1a12"/><circle cx="59" cy="60" r="2.6" fill="#3b1a12"/><path d="M46 66q4 4 8 0" fill="none" stroke="#3b1a12" stroke-width="2" stroke-linecap="round"/><circle cx="33" cy="66" r="4" fill="#f4a3a8"/><circle cx="67" cy="66" r="4" fill="#f4a3a8"/>`,
  17: `<path d="M34 30q-5-6 0-12q5-6 0-12M46 30q-5-6 0-12q5-6 0-12M58 30q-5-6 0-12q5-6 0-12" fill="none" stroke="#b9d0ee" stroke-width="3" stroke-linecap="round"/><path d="M66 48h6a11 11 0 0 1 0 22h-6" fill="none" stroke="#8fb1dc" stroke-width="7"/><rect x="22" y="38" width="46" height="48" rx="9" fill="#8fb1dc"/><path d="M45 56c-4-6-13-2-9 6l9 9 9-9c4-8-5-12-9-6z" fill="#fff"/>`,
  18: `<path d="M64 82q22 2 16-20" fill="none" stroke="#ec8a3a" stroke-width="7" stroke-linecap="round"/><ellipse cx="46" cy="70" rx="20" ry="19" fill="#ec8a3a"/><path d="M32 38l1-20 12 11zM60 38l-1-20-12 11z" fill="#ec8a3a"/><circle cx="46" cy="42" r="15" fill="#ec8a3a"/><path d="M38 42q3 3 6 0M48 42q3 3 6 0M43 49q3 2 6 0" fill="none" stroke="#7a3d10" stroke-width="2" stroke-linecap="round"/><path d="M40 70v14M52 70v14" stroke="#fff" stroke-width="1.6" opacity=".7"/>`,
  19: `<path d="M50 46C30 18 6 32 16 50 25 64 44 55 50 46ZM50 46C70 18 94 32 84 50 75 64 56 55 50 46Z" fill="#5b8fd6"/><path d="M50 46C36 30 22 34 22 44M50 46C64 30 78 34 78 44" fill="none" stroke="#dbe7f7" stroke-width="2"/><path d="M46 52 32 86l9-4 6 9 3-37ZM54 52l14 34-9-4-6 9-3-37Z" fill="#4f80c6"/><circle cx="50" cy="47" r="7" fill="#4f80c6"/>${spark(86, 22, 4)}${spark(14, 84, 3)}`,
  20: `<g fill="#e08a3c"><circle cx="50" cy="26" r="13"/><rect x="36" y="38" width="28" height="32" rx="12"/><rect x="18" y="42" width="64" height="12" rx="6"/><path d="M40 62 32 86a6 6 0 0 0 11 3L50 72l7 17a6 6 0 0 0 11-3L60 62Z"/></g><g fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"><path d="M45 31q5 4 10 0M23 45q2 3 0 6M77 45q-2 3 0 6M35 80q3 1 5 4M65 80q-3 1-5 4"/></g>${dots([[45, 23, 2], [55, 23, 2], [50, 48, 2.4], [50, 58, 2.4]], '#fff')}`,
  21: `<g stroke="#fff" stroke-width="4.5" stroke-linecap="round" fill="none">${flake}</g>${spark(90, 12, 4)}${spark(10, 74, 4)}`,
  22: `<circle cx="50" cy="70" r="19" fill="#f0a6c3"/><circle cx="50" cy="40" r="13" fill="#f0a6c3"/><rect x="40" y="16" width="20" height="13" fill="#e58db0"/><rect x="35" y="28" width="30" height="4" rx="2" fill="#e58db0"/><path d="M33 60 16 50M67 60l17-10" stroke="#8a5a2b" stroke-width="3" stroke-linecap="round"/>${dots([[45, 39, 2], [55, 39, 2], [50, 64, 2.2], [50, 74, 2.2]], '#a2456b')}<g stroke="#fff" stroke-width="2" stroke-linecap="round"><path d="M10 26v10M5 31h10M88 34v10M83 39h10M12 76v8M8 80h8M88 78v8M84 82h8"/></g>`,
  23: `<path d="M50 36c-14-16-26 0-8 0M50 36c14-16 26 0 8 0" fill="none" stroke="#c9e3a5" stroke-width="4" stroke-linecap="round"/><rect x="24" y="46" width="52" height="40" fill="#79a64a"/><rect x="20" y="36" width="60" height="12" fill="#8cb858"/><rect x="46" y="36" width="8" height="50" fill="#c9e3a5"/>${dots([[10, 20], [88, 14], [92, 50, 1.2], [6, 60, 1.2], [84, 86]])}`,
  24: `<text x="50" y="74" text-anchor="middle" font-family="Caveat,cursive" font-weight="700" font-size="70" fill="#4f8de0">24</text>${dots([[14, 20], [86, 16], [90, 80, 1.2], [10, 86, 1.2], [70, 92]])}`
};
const HEART = `<svg viewBox="0 0 24 22"><path d="M12 21 2.5 11.5C-1 8 1.5 1 7 1c2.3 0 4 1.5 5 3 1-1.5 2.7-3 5-3 5.5 0 8 7 4.5 10.5Z" fill="#c62b2e"/></svg>`;

const $ = id => document.getElementById(id);
const grid = $('grid'), ov = $('ov'), house = $('house');
let preview = false, cur = null, unlockedKey = '';
let opened = [];
try { opened = JSON.parse(localStorage.getItem('mantou-opened') || '[]'); } catch (e) { opened = []; }
const save = () => { try { localStorage.setItem('mantou-opened', JSON.stringify(opened)); } catch (e) {} };
const at = d => new Date(Y, 11, d);
const isOpen = d => preview || Date.now() >= at(d).getTime();
const pad = n => String(n).padStart(2, '0');

function render() {
  unlockedKey = DAYS.map(isOpen).join();
  grid.innerHTML = DAYS.map(d => {
    const u = isOpen(d), o = opened.includes(d) && u;
    const state = u ? (o ? 'opened' : 'ready to open') : 'locked';
    return `<div class="door d${d}${u ? ' u' : ''}${o ? ' o' : ''}" data-d="${d}">
      <div class="inside">${HEART}<span>Dec ${d}</span></div>
      <button class="leaf" aria-label="December ${d}, ${state}"><span class="stamp">DEC ${d}</span><svg viewBox="0 0 100 100" aria-hidden="true">${ICONS[d]}</svg></button></div>`;
  }).join('');
}

function tick() {
  const now = Date.now(), nx = DAYS.find(d => !isOpen(d)), el = $('count');
  if (preview) el.textContent = 'Preview mode: all twelve doors are unlocked';
  else if (nx) {
    const s = Math.floor((at(nx) - now) / 1000), dd = Math.floor(s / 86400);
    el.innerHTML = `Door ${DAYS.indexOf(nx) + 1} opens in <b>${dd ? dd + 'd ' : ''}${pad(Math.floor(s / 3600) % 24)}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}</b>`;
  } else el.textContent = 'Every door is open. Merry Christmas!';
  if (DAYS.map(isOpen).join() !== unlockedKey) render();
}

function pink() {
  const w = house.clientWidth, h = house.clientHeight, r = h * .3, a = 6, t = 3.5;
  const P = [[w / 2, 0], [w, r], [w, h], [0, h], [0, r]];
  const out = [];
  P.forEach((p, i) => {
    const q = P[(i + 1) % P.length], dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy), n = Math.max(2, Math.round(L / a));
    const nx = -dy / L, ny = dx / L;
    for (let k = 0; k < n; k++) { const f = k / n, o = k % 2 ? t : 0; out.push(`${(p[0] + dx * f + nx * o).toFixed(1)}px ${(p[1] + dy * f + ny * o).toFixed(1)}px`); }
  });
  house.style.clipPath = `polygon(${out.join(',')})`;
}
const ro = new ResizeObserver(pink); ro.observe(house);

let tt;
function toast(t) { const el = $('toast'); el.textContent = t; el.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => el.classList.remove('on'), 2200); }

function show(d) {
  cur = d;
  const c = CARDS[d], f = $('front'), fl = $('flip'), sl = $('slip');
  $('ndate').textContent = `DOOR ${DAYS.indexOf(d) + 1} · DEC ${d}`;
  const open = DAYS.filter(isOpen), i = open.indexOf(d);
  $('prev').disabled = i <= 0; $('nxt').disabled = i < 0 || i >= open.length - 1;
  ov.classList.toggle('isslip', !!c.slip);
  if (c.slip) {
    sl.textContent = c.note;
    sl.style.animation = 'none'; void sl.offsetWidth; sl.style.animation = '';
    ov.classList.add('on'); $('close').focus();
    return;
  }
  f.style.background = c.bg; f.style.color = c.ink;
  f.innerHTML = `<svg viewBox="0 0 100 100" fill="currentColor" aria-hidden="true">${COVER[c.icon].replaceAll('#fff', c.bg).replaceAll('#c62b2e', c.bg)}</svg><h3></h3><span class="tap">TAP TO OPEN</span>`;
  f.querySelector('h3').textContent = c.title;
  $('nmsg').textContent = c.note;
  fl.classList.remove('back'); fl.style.animation = 'none'; void fl.offsetWidth; fl.style.animation = '';
  ov.classList.add('on'); fl.focus();
}
$('flip').addEventListener('click', () => $('flip').classList.toggle('back'));
function hide() { ov.classList.remove('on'); const b = grid.querySelector(`.d${cur} .leaf`); if (b) b.focus(); cur = null; }
function step(k) { const open = DAYS.filter(isOpen), i = open.indexOf(cur) + k; if (open[i]) show(open[i]); }

grid.addEventListener('click', e => {
  const door = e.target.closest('.door'); if (!door) return;
  const d = +door.dataset.d;
  if (!isOpen(d)) {
    door.classList.remove('shake'); void door.offsetWidth; door.classList.add('shake');
    toast('Patience, __NICK__! This door opens on Dec ' + d + '.');
    return;
  }
  if (door.classList.contains('o')) {
    door.classList.remove('o');
    opened = opened.filter(x => x !== d); save();
    door.querySelector('.leaf').setAttribute('aria-label', `December ${d}, ready to open`);
    return;
  }
  if (!opened.includes(d)) { opened.push(d); save(); }
  door.classList.add('o');
  door.querySelector('.leaf').setAttribute('aria-label', `December ${d}, opened`);
  setTimeout(() => show(d), 750);
});
$('close').addEventListener('click', hide);
$('prev').addEventListener('click', () => step(-1));
$('nxt').addEventListener('click', () => step(1));
ov.addEventListener('click', e => { if (e.target === ov) hide(); });
document.addEventListener('keydown', e => {
  if (cur === null) return;
  if (e.key === 'Escape') hide();
  else if (e.key === 'ArrowLeft') step(-1);
  else if (e.key === 'ArrowRight') step(1);
});

function route() { preview = location.hash === '#preview'; document.body.classList.toggle('preview', preview); render(); tick(); }
window.addEventListener('hashchange', route);
route();
setInterval(tick, 1000);
}
</script>
</body>
</html>
'''


if __name__ == "__main__":
    main()
