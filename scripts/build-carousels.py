#!/usr/bin/env python3
"""Build the swipeable Instagram carousels, one folder of slides per post.

Same paper, type, icons, and burgundy bar as the single graphics, all read from
build-social.py so the two can't drift apart. The slide copy lives in
carousel_copy.py, next to this file.

Every slide is 1080x1350 (4:5). Instagram's profile grid shows a 3:4 crop, which
takes 34px off each side of slide 1, so nothing that matters sits in that strip.

Usage, from the repository root:
    python scripts/build-carousels.py             # build and check every carousel
    python scripts/build-carousels.py 2 14        # just posts 2 and 14

Slides land in social/carousels-v2/<post>/ as <post>-1.jpg, <post>-2.jpg, and so on,
which is the order to upload them in. The HTML is thrown away afterwards: with the
fonts embedded it would be 260KB a slide, and it can always be rebuilt from here.

The build fails, and writes nothing for that post, if any text runs out of room.
"""

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
# carousels/ holds the first version, which had no icons or boxes on the inner
# slides and a sentence-case footer. It's kept as it was, and isn't rebuilt.
OUT = HERE.parent / "social" / "carousels-v2"
W, H, BAR = 1080, 1350, 92


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


social = _load("build_social", "build-social.py")
copy = _load("carousel_copy", "carousel_copy.py")

# The book with rain falling on it, from the intro graphic.
LOGO = re.search(
    r'<svg class="mark"[^>]*>(.*?)</svg>', social.INTRO.read_text(encoding="utf-8"), re.S
).group(1)

ARROW = ('<svg class="arrow" viewBox="0 0 40 24" aria-hidden="true">'
         '<path d="M2 12h34M26 3l10 9-10 9"/></svg>')

CSS = """
  :root {
    --bg: #faf5ec; --bg-alt: #f2ead9; --ink: #2b2118; --ink-soft: #56483a;
    --ink-faint: #7d6b57; --accent: #6d1f2a; --rule: #e0d4c0; --cream: #f6ece0;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { width: 1080px; background: var(--bg); }
  body { font-family: 'Lora', Georgia, serif; color: var(--ink); -webkit-font-smoothing: antialiased; }

  .slide { position: relative; width: 1080px; height: 1350px; overflow: hidden; background: var(--bg); }
  .grain {
    position: absolute; inset: 0; z-index: 5; pointer-events: none; opacity: 0.05;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)'/%3E%3C/svg%3E");
  }

  /* The bar sits at the same height on every slide, so it reads as one unbroken
     strip while you swipe, and then fills the whole of the last one. */
  .bar {
    position: absolute; left: 0; right: 0; bottom: 0; height: 92px; z-index: 3;
    background: var(--accent); color: var(--cream); padding: 0 84px;
    display: flex; align-items: center; justify-content: space-between;
  }
  /* The website and the email sit in the bar on every slide but the last, so
     whichever slide someone stops on, they can see where to find me. */
  .bar > * { flex-shrink: 0; }
  /* The same capitals and spacing as the bar on the single graphics. */
  .bar { font-size: 20px; letter-spacing: 0.13em; text-transform: uppercase; justify-content: center; }
  .bar .links { display: flex; align-items: center; gap: 34px; }
  .link { display: flex; align-items: center; gap: 12px; white-space: nowrap; }
  .link svg { flex-shrink: 0; fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; }
  .bar .link svg { width: 23px; height: 23px; stroke-width: 1.5; }
  /* The slide count sits up by the label at the top, so the bar can be just the
     two links, centred, as it is on the single graphics. */
  .top { display: flex; justify-content: space-between; align-items: center; }
  .count, .swipe { display: flex; align-items: center; gap: 14px; font-size: 20px; font-weight: 600;
                   letter-spacing: 0.18em; text-transform: uppercase; color: var(--accent); white-space: nowrap; }
  .cover .swipe { margin-top: 26px; }
  .arrow { width: 38px; height: 23px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }

  /* Chrome drops the joined letters (fi, ff, fl) whenever letter-spacing isn't
     zero, and the headings below are all tightened a touch. In Playfair that
     leaves the ball on the f sitting on the dot of the i, so "find" reads as
     "fïnd". Asking for the ligatures by name puts them back. */
  h1, h2 { font-family: 'Playfair Display', Georgia, serif; font-weight: 600; text-wrap: balance;
           font-feature-settings: "liga" 1; }
  p { text-wrap: pretty; }

  /* --- Slide 1 --- */
  .frame { position: absolute; inset: 26px 26px 110px; border: 1px solid var(--rule); }
  .cover { text-align: center; }
  .cover .in {
    position: absolute; inset: 0 84px 92px; padding: 84px 0 70px;
    display: flex; flex-direction: column; align-items: center;
  }
  .wordmark { font-family: 'Playfair Display', Georgia, serif; font-weight: 600; font-size: 34px; color: var(--accent); }
  .eyebrow { margin-top: 10px; font-size: 18px; font-weight: 600; letter-spacing: 0.2em; text-transform: uppercase; color: var(--ink-faint); }
  .cover .main { margin: auto 0; display: flex; flex-direction: column; align-items: center; width: 100%; }
  .icon { width: 84px; height: 84px; color: var(--accent); fill: none; stroke: currentColor; stroke-width: 1.1; stroke-linecap: round; stroke-linejoin: round; }
  .cover h1 { margin-top: 44px; font-size: 104px; line-height: 1.1; letter-spacing: -0.015em; white-space: nowrap; }
  .short { width: 122px; height: 1px; background: var(--accent); opacity: 0.5; margin: 52px 0 46px; }
  .cover .sub { font-size: 34px; line-height: 1.5; color: var(--ink-soft); max-width: 800px; text-wrap: balance; }
  .logo { width: 210px; height: auto; aspect-ratio: 148 / 164; color: var(--accent); fill: none; stroke: currentColor; stroke-width: 3.2; stroke-linecap: round; stroke-linejoin: round; }

  /* --- The slides in the middle --- */
  .inner .in { position: absolute; inset: 0 84px 92px; padding: 84px 0 76px; display: flex; flex-direction: column; }
  .kicker { font-size: 20px; font-weight: 600; letter-spacing: 0.18em; text-transform: uppercase; color: var(--ink-faint); }
  .block { margin: auto 0; }
  .inner .mark { display: block; width: 66px; height: 66px; margin-bottom: 34px; color: var(--accent); fill: none;
                 stroke: currentColor; stroke-width: 1.15; stroke-linecap: round; stroke-linejoin: round; opacity: 0.9; }
  .inner h2 { font-size: 72px; line-height: 1.14; letter-spacing: -0.01em; }
  .inner .num { font-family: 'Playfair Display', Georgia, serif; font-weight: 500; font-size: 160px; line-height: 0.9; color: var(--accent); margin-bottom: 34px; font-feature-settings: "lnum" 1; }
  .inner p.say { font-size: 42px; line-height: 1.48; color: var(--ink-soft); margin-top: 38px; }
  .inner p.say + p.say { margin-top: 26px; }

  .panel { margin-top: 44px; background: var(--bg-alt); border: 1px solid var(--rule); border-radius: 3px; padding: 40px 44px; font-size: 38px; line-height: 1.52; }
  .panel.small { font-size: 35px; line-height: 1.48; }
  .panel p + p { margin-top: 22px; }
  .panel del { color: var(--ink-faint); text-decoration: line-through; text-decoration-color: var(--accent); text-decoration-thickness: 3px; }
  .panel ins { color: var(--accent); font-weight: 600; text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 6px; }
  .mark-n { display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px; border-radius: 50%; background: var(--accent); color: var(--cream); font-size: 20px; font-weight: 600; vertical-align: 7px; margin: 0 2px; line-height: 1; }
  .notes { margin-top: 34px; display: grid; gap: 22px; }
  .notes div { display: grid; grid-template-columns: 34px 1fr; gap: 20px; font-size: 34px; line-height: 1.42; color: var(--ink-soft); }
  .notes .mark-n { vertical-align: 0; margin-top: 5px; }
  .inner p.note { margin-top: 38px; font-size: 36px; line-height: 1.46; color: var(--ink-soft); }

  /* Before and after. The after is the one with the ink in it. */
  .pair { margin-top: 44px; display: grid; gap: 26px; }
  .side { border: 1px solid var(--rule); border-radius: 3px; padding: 32px 40px 36px; background: var(--bg-alt); }
  .side .tag { font-size: 26px; font-weight: 600; letter-spacing: 0.04em; color: var(--ink-faint); }
  .side p { margin-top: 12px; font-size: 38px; line-height: 1.46; color: var(--ink-soft); }
  .side.after { background: #fffaf2; border: 2px solid var(--accent); }
  .side.after .tag { color: var(--accent); }
  .side.after p { color: var(--ink); }

  .rows { margin-top: 42px; background: var(--bg-alt); border: 1px solid var(--rule); border-radius: 3px; padding: 6px 40px; }
  .rows .row { display: grid; gap: 32px; padding: 26px 0; border-top: 1px solid var(--rule); font-size: 35px; line-height: 1.36; align-items: baseline; }
  .rows .row:first-child { border-top: none; }
  .rows .row b { font-weight: 600; }
  .rows .row span { color: var(--ink-soft); }
  .rows .head { padding: 22px 0 16px; font-size: 26px; font-weight: 600; color: var(--ink-faint); }
  .rows .miss { color: var(--accent); font-weight: 600; }

  /* Post 1's price lists are set like the contents page of a book. */
  .contents { margin-top: 48px; display: grid; gap: 30px; background: var(--bg-alt); border: 1px solid var(--rule); border-radius: 3px; padding: 38px 40px; }
  .contents div { display: flex; align-items: baseline; font-size: 35px; line-height: 1.3; }
  .contents i { flex: 1; margin: 0 14px; border-bottom: 3px dotted #b9a88f; transform: translateY(-7px); }
  .contents b { font-weight: 600; color: var(--accent); white-space: nowrap; }

  .points { margin-top: 42px; list-style: none; background: var(--bg-alt); border: 1px solid var(--rule); border-radius: 3px; padding: 6px 40px; }
  .points li { display: flex; align-items: baseline; gap: 20px; padding: 26px 0; border-top: 1px solid var(--rule); font-size: 37px; line-height: 1.38; }
  .points li:first-child { border-top: none; }
  .points li::before { content: ""; flex: 0 0 auto; width: 30px; height: 2px; background: var(--accent); transform: translateY(-12px); }
  .points li small { display: block; margin-top: 6px; font-size: 31px; line-height: 1.42; color: var(--ink-soft); }
  .points.cut li .t > span { text-decoration: line-through; text-decoration-color: var(--accent); text-decoration-thickness: 3px; }

  /* --- The last slide --- */
  .end { background: var(--accent); color: var(--cream); text-align: center; }
  .end .in { position: absolute; inset: 0 96px; padding: 110px 0 96px; display: flex; flex-direction: column; align-items: center; }
  .end .logo { width: 128px; color: var(--cream); }
  .end .main { margin: auto 0; }
  .end h2 { font-size: 82px; line-height: 1.12; letter-spacing: -0.01em; }
  .end p { margin-top: 42px; font-size: 38px; line-height: 1.5; }
  .end .price { margin-top: 50px; padding-top: 44px; font-size: 34px; line-height: 1.5; font-weight: 600; border-top: 1px solid rgba(246, 236, 224, 0.35); }
  .end .mail { display: grid; justify-items: start; gap: 20px; font-size: 25px; letter-spacing: 0.13em; text-transform: uppercase; }
  .end .link { gap: 16px; }
  .end .link svg { width: 30px; height: 30px; stroke-width: 1.5; }
"""

# Shrinks a cover headline until its longest line fits, then reports, for every
# slide, how much room is left above and below the content and whether anything
# sticks out at the side.
PROBE = """<script>window.addEventListener('load', function () { document.fonts.ready.then(function () {
  document.querySelectorAll('.cover h1').forEach(function (h) {
    var s = parseFloat(getComputedStyle(h).fontSize);
    while (h.scrollWidth > 904 && s > 60) { s -= 1; h.style.fontSize = s + 'px'; }
  });
  var out = [].map.call(document.querySelectorAll('.slide'), function (el) {
    var r = el.getBoundingClientRect(), b = el.querySelector('.block, .main').getBoundingClientRect();
    var top = el.querySelector('.kicker, .eyebrow, .end .logo') || null;
    var t = top ? top.getBoundingClientRect().bottom : r.top;
    var foot = el.querySelector('.mail') ? el.querySelector('.mail').getBoundingClientRect().top : r.bottom - 92;
    var wide = 0;
    el.querySelectorAll('h1, h2, p, li, .panel, .side, .row, .contents div, .tag').forEach(function (x) {
      var q = x.getBoundingClientRect();
      if (q.right > r.right - 60 || q.left < r.left + 60 || x.scrollWidth > x.clientWidth + 2) { wide++; }
    });
    el.querySelectorAll('.bar').forEach(function (bar) {
      if (bar.scrollWidth > bar.clientWidth + 1) { wide++; }
    });
    el.querySelectorAll('.top').forEach(function (t) {
      var k = t.querySelector('.kicker').getBoundingClientRect(), c = t.querySelector('.count').getBoundingClientRect();
      if (k.right + 24 > c.left) { wide++; }
    });
    return [Math.round(b.top - t), Math.round(foot - b.bottom), wide];
  });
  document.title = JSON.stringify(out);
}); });</script>"""


def esc(s):
    return s.replace("\n", "<br>")


def middle(slide):
    """The content block for one inner slide."""
    kind, bits = slide["kind"], []
    if kind == "step":
        bits.append(f'<div class="num">{slide["num"]}</div>')
    bits.append(f'<h2>{esc(slide["head"])}</h2>')
    for p in slide.get("say", []):
        bits.append(f'<p class="say">{p}</p>')
    if "panel" in slide:
        size = " small" if slide.get("small") else ""
        bits.append(f'<div class="panel{size}">' + "".join(f"<p>{p}</p>" for p in slide["panel"]) + "</div>")
    if "comments" in slide:
        bits.append('<div class="notes">' + "".join(
            f'<div><span class="mark-n">{i}</span><span>{c}</span></div>'
            for i, c in enumerate(slide["comments"], 1)) + "</div>")
    if "pair" in slide:
        (at, a), (bt, b) = slide["pair"]
        bits.append(f'<div class="pair"><div class="side"><div class="tag">{at}</div><p>{a}</p></div>'
                    f'<div class="side after"><div class="tag">{bt}</div><p>{b}</p></div></div>')
    if "rows" in slide:
        cols = slide.get("cols", "1fr 1.35fr")
        head = slide.get("rowhead")
        bits.append(f'<div class="rows{" headed" if head else ""}">')
        if head:
            bits.append(f'<div class="row head" style="grid-template-columns:{cols}">' + "".join(f"<div>{c}</div>" for c in head) + "</div>")
        for row in slide["rows"]:
            cells = [f"<b>{row[0]}</b>"] + [f"<span>{c}</span>" for c in row[1:]]
            bits.append(f'<div class="row" style="grid-template-columns:{cols}">' + "".join(cells) + "</div>")
        bits.append("</div>")
    if "contents" in slide:
        bits.append('<div class="contents">' + "".join(
            f"<div><span>{a}</span><i></i><b>{b}</b></div>" for a, b in slide["contents"]) + "</div>")
    if "points" in slide:
        cut = " cut" if slide.get("cut") else ""
        items = []
        for p in slide["points"]:
            a, b = p if isinstance(p, tuple) else (p, "")
            items.append(f'<li><div class="t"><span>{a}</span>' + (f"<small>{b}</small>" if b else "") + "</div></li>")
        bits.append(f'<ul class="points{cut}">' + "".join(items) + "</ul>")
    if "note" in slide:
        bits.append(f'<p class="note">{slide["note"]}</p>')
    return "".join(bits)


def page(post, sprite):
    slides, total = post["slides"], len(post["slides"]) + 2
    vb, paths = sprite[post["icon"]]
    c = post["cover"]
    if post.get("brand"):
        main = (f'<svg class="logo" viewBox="0 0 148 164">{LOGO}</svg><h1>{esc(c["head"])}</h1>'
                f'<div class="short"></div><p class="sub">{c["sub"]}</p>')
        top = f'<div class="eyebrow">{post["group"]}</div>'
    else:
        main = (f'<svg class="icon" viewBox="{vb}">{paths}</svg><h1>{esc(c["head"])}</h1>'
                f'<div class="short"></div><p class="sub">{c["sub"]}</p>')
        top = f'<div class="wordmark">Write as Rain</div><div class="eyebrow">{post["group"]}</div>'
    def mark(icon):
        # A slide can name its own icon; post 1 does, one per part of the site.
        ivb, ipaths = sprite[icon]
        return f'<svg class="mark" viewBox="{ivb}" aria-hidden="true">{ipaths}</svg>'
    def link(icon, text):
        ivb, ipaths = sprite[icon]
        return f'<span class="link"><svg viewBox="{ivb}" aria-hidden="true">{ipaths}</svg>{text}</span>'
    links = link("wr-globe", "writeasrain.github.io") + link("wr-envelope", "writeasrainuk@gmail.com")
    out = [f'<section class="slide cover"><div class="frame"></div><div class="in">{top}<div class="main">{main}</div>'
           f'<div class="swipe">Swipe {ARROW}</div></div>'
           f'<div class="bar"><span class="links">{links}</span></div><div class="grain"></div></section>']
    for i, s in enumerate(slides, 2):
        out.append(f'<section class="slide inner"><div class="in"><div class="top"><div class="kicker">{s.get("kicker", post["kicker"])}</div>'
                   f'<div class="count">{i} of {total} {ARROW}</div></div>'
                   f'<div class="block">{mark(s.get("icon", post["icon"]))}{middle(s)}</div></div><div class="bar"><span class="links">{links}</span>'
                   f'</div><div class="grain"></div></section>')
    e = post["end"]
    price = f'<div class="price">{esc(e["price"])}</div>' if e.get("price") else ""
    out.append(f'<section class="slide end"><div class="in"><svg class="logo" viewBox="0 0 148 164">{LOGO}</svg>'
               f'<div class="main"><h2>{esc(e["head"])}</h2><p>{e["say"]}</p>{price}</div>'
               f'<div class="mail">{links}</div></div><div class="grain"></div></section>')
    return ("<!DOCTYPE html><html lang='en-GB'><head><meta charset='UTF-8'><title>x</title><style>"
            + social.font_css() + "</style><style>" + CSS + "</style></head><body>" + "".join(out) + PROBE + "</body></html>"), total


def check_copy(post):
    """House rules a script can catch. Whether it makes sense still needs a reader."""
    bad = []
    blob = json.dumps(post, ensure_ascii=False)
    for ch, name in (("—", "em dash"), ("–", "en dash"), ("‘", "curly quote"),
                     ("’", "curly quote"), ("“", "curly quote"), ("”", "curly quote")):
        if ch in blob:
            bad.append(name)
    return bad


def build(post, sprite, exe):
    name = f"{post['n']:02d}-{post['slug']}"
    problems = check_copy(post)
    html, total = page(post, sprite)
    with tempfile.TemporaryDirectory() as d:
        src, shot = pathlib.Path(d) / "c.html", pathlib.Path(d) / "c.png"
        src.write_text(html, encoding="utf-8")
        size = f"--window-size={W},{H * total}"
        base = [exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", size]
        dom = subprocess.run(base + ["--virtual-time-budget=5000", "--dump-dom", src.as_uri()],
                             capture_output=True, text=True, encoding="utf-8").stdout
        m = re.search(r"<title>(\[.*?\])</title>", dom)
        if not m:
            return name, total, ["no measurement came back"]
        for i, (top, bottom, wide) in enumerate(json.loads(m.group(1)), 1):
            if top < 30 or bottom < 30:
                problems.append(f"slide {i} is too full ({top}px above, {bottom}px below)")
            if wide:
                problems.append(f"slide {i} has something sticking out at the side")
        if problems:
            return name, total, problems
        subprocess.run(base + ["--virtual-time-budget=5000", f"--screenshot={shot}", src.as_uri()],
                       check=True, capture_output=True)
        strip = Image.open(shot).convert("RGB")
        if strip.size != (W, H * total):
            return name, total, [f"screenshot came out {strip.size}"]
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob(f"{name}-*.jpg"):
            old.unlink()
        for i in range(total):
            strip.crop((0, H * i, W, H * (i + 1))).save(
                folder / f"{name}-{i + 1}.jpg", quality=92, subsampling=0, optimize=True)
    return name, total, []


def main():
    wanted = {int(a) for a in sys.argv[1:]}
    sprite, exe, failed = social.icons(), social.chrome(), 0
    for post in copy.POSTS:
        if wanted and post["n"] not in wanted:
            continue
        name, total, problems = build(post, sprite, exe)
        print(f"  {'FIX ' if problems else 'ok  '} {name}: {total} slides")
        for p in problems:
            print("         " + p)
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
