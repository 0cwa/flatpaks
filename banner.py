#!/usr/bin/env python3
"""Write the banner that is shown when someone shares the website.

Usage: banner.py FILE.html   then save a 1200x630 screenshot of it as assets/banner.png.
"""
import base64, json, pathlib, re, sys
import page

APPS = ("Desktop", "Pack", "Bramble", "T3 Code")


def data(path, kind):
    return f"data:{kind};base64," + base64.b64encode((page.here / path).read_bytes()).decode()


apps = {app["name"]: app for app in json.loads((page.here / "apps.json").read_text())}
blocks = "".join(page.block({**apps[name], "size": "large"}) for name in APPS)
blocks = re.sub(r'href="(icons/[^"]+\.png)"', lambda match: f'href="{data(match[1], "image/png")}"', blocks)
template = (page.here / "index.html.in").read_text()
title, tagline = (re.search(f"<{tag}>(.*?)</{tag}>", template)[1] for tag in ("h1", "p"))
pathlib.Path(sys.argv[1]).write_text(f"""<!doctype html>
<meta charset="utf-8">
<style>
@font-face {{ font-family: Kumar; src: url({data("assets/kumar-one.woff2", "font/woff2")}); }}
@font-face {{ font-family: Mukta; src: url({data("assets/mukta.woff2", "font/woff2")}); font-weight: 500; }}
html, body {{ margin: 0 !important; padding: 0 !important; }}
main {{ width: 1200px; height: 630px; box-sizing: border-box; padding: 0 48px 0 180px; display: flex; flex-direction: column; justify-content: center;
  color: #2a0716; background: #fff3e6 url({data("assets/band-side.svg", "image/svg+xml")}) 0 0 / 132px auto repeat-y; }}
h1 {{ font: 400 106px/1.15 Kumar; margin: 0; white-space: nowrap; letter-spacing: -.01em; }}
p {{ font: 500 34px/1.3 Mukta; margin: 6px 0 40px; }}
div {{ display: flex; gap: 24px; }}
.block {{ width: 225px; height: 225px; }}
.stitch {{ fill: none; stroke-width: 2; stroke-dasharray: 7 5; }}
</style>
<main><h1>{title}</h1><p>{tagline}</p><div>{blocks}</div></main>
""")
