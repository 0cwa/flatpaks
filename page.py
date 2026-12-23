#!/usr/bin/env python3
"""Write the website, with a quilt block for each app.

Usage: page.py SITE_DIR   previews the page with the apps that are published now.
"""
import hashlib, html, json, pathlib, random, shutil, sys, urllib.request

OWNER = "0cwa"
SITE = "https://0cwa.github.io/flatpaks"
# The heading of each group in apps.json, and a few words beside it.
GROUPS = {"Collie": "Official", "We also work on": "", "Community": "Unofficial builds"}
here = pathlib.Path(__file__).parent


def block(app):
    """A quilt block, mirrored eight ways. The app's ID and `cut` decide how the patches are cut."""
    width, count = 300, 10
    ground, second, third, accent, centre = app["colours"]
    patch, half, middle = width / count, count // 2, width / 2
    pick = random.Random(hashlib.sha256(f"{app['id']}{app.get('cut', 0)}".encode()).digest())
    whole, cut = {}, {}

    def add(layer, colour, points):
        for flip_x in (False, True):
            for flip_y in (False, True):
                layer[colour] = layer.get(colour, "") + "M" + "L".join(
                    f"{(count - x if flip_x else x) * patch:g} {(count - y if flip_y else y) * patch:g}" for x, y in points) + "z"

    for y in range(half):
        for x in range(y + 1):
            under = ground if (half - 1 - x) % 2 == 0 else third
            share = pick.random()
            over = accent if share < .16 else second if share < .62 else third if share < .84 else ground
            if over == under:
                over = second
            plain, outward = pick.random() > .84, pick.random() < .65
            for i, j in sorted({(x, y), (y, x)}):
                square = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                add(whole, second if plain else under, square)
                if not plain:
                    add(cut, over, square[1:] if outward else [square[0], square[1], square[3]])

    def diamond(size):
        return f"M{middle:g} {middle - size:g}L{middle + size:g} {middle:g}L{middle:g} {middle + size:g}L{middle - size:g} {middle:g}z"

    patches = "".join(f'<path fill="{colour}" d="{d}"/>' for layer in (whole, cut) for colour, d in layer.items())
    # Smaller blocks give more of their room to the icon.
    share, size = (.5, width * .43) if app["size"] == "large" else (.57, width * .47)
    side = width * share * app.get("zoom", 1)
    picture = next((here / "icons").glob(app["id"] + ".*")).name
    return (f'<svg class="block" viewBox="0 0 {width} {width}" aria-hidden="true">{patches}<path fill="{centre}" d="{diamond(size)}"/>'
            f'<path class="stitch" stroke="{second if second != centre else accent}" d="{diamond(size - 9)}"/>'
            f'<image href="icons/{picture}" x="{middle - side / 2:g}" y="{middle - side / 2:g}" width="{side:g}" height="{side:g}"/></svg>')


def entry(app, released):
    e = {key: html.escape(str(app[key])) for key in ("id", "name", "summary", "source")}
    full = html.escape(app.get("fullname", app["name"]))
    source = f"https://github.com/{OWNER}/{e['source']}"
    note, install, copy = app.get("note", ""), "", ""
    if released:
        if app.get("branch") == "preview" or app.get("prerelease"):
            note = note or "Preview"
        install = f'<a class="button" href="{e["id"]}.flatpakref" aria-label="Install {full}">Install</a>\n'
        copy = (f'<button type="button" aria-label="Copy install command for {full}" '
                f'data-copy="flatpak install --user --from {SITE}/{e["id"]}.flatpakref"><span>Copy install command</span><span></span></button>\n')
    elif app["arches"]:
        note = "Coming soon"
    else:
        install = f'<a class="button" href="{source}#readme" aria-label="Set up {full}">Set it up</a>\n'
    note = note and f' <small>{html.escape(note)}</small>'
    return f"""<li class="{app['size']}">
{block(app)}
<div>
<h3>{e['name']}{note}</h3>
<p>{e['summary']}</p>
<div class="do">{install}<span>{copy}<a href="{source}" aria-label="Source of {full}">Source</a></span></div>
</div>
</li>
"""


def write(site, apps, released):
    """released: the IDs of the apps that can be installed."""
    for folder in ("icons", "assets", "screenshots"):
        shutil.copytree(here / folder, site / folder, dirs_exist_ok=True)
    for app in apps:
        if app["group"] not in GROUPS:
            sys.exit(f"{app['id']}: unknown group {app['group']!r} in apps.json")
    listing = ""
    for number, (group, words) in enumerate(GROUPS.items()):
        entries = "".join(entry(app, app["id"] in released) for app in apps if app["group"] == group)
        words = words and f" <small>{html.escape(words)}</small>"
        listing += f'<section class="group{number + 1}">\n<h2>{html.escape(group)}{words}</h2>\n<ul>\n{entries}</ul>\n</section>\n'
    (site / "index.html").write_text((here / "index.html.in").read_text().replace("@APPS@", listing))


if __name__ == "__main__":
    site = pathlib.Path(sys.argv[1])
    site.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"{SITE}/index/static", timeout=60) as live:
        images = [image for result in json.load(live)["Results"] for image in result["Images"]]
    write(site, json.loads((here / "apps.json").read_text()), {image["Labels"]["org.flatpak.ref"].split("/")[1] for image in images})
