#!/usr/bin/env python3
"""Copy each app in apps.json to the container registry and write the Flatpak remote that lists them.

Usage: publish.py SITE_DIR   (needs ostree, flatpak, skopeo and gh; skopeo logged in to ghcr.io)

An app comes from its own repository's signed Flatpak remote on GitHub Pages, checked against
keys/<source>.gpg, or from the .flatpak file named by "bundle" in that repository's newest release that has it.
"""
import concurrent.futures, html, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET

OWNER = "0cwa"
REGISTRY = "ghcr.io"
SITE = "https://0cwa.github.io/flatpaks"
FLATHUB = "https://flathub.org/repo/flathub.flatpakrepo"
OCI_ARCH = {"x86_64": "amd64", "aarch64": "arm64"}
here = pathlib.Path(__file__).parent


def run(*cmd):
    done = subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, text=True)
    if done.returncode:
        raise SystemExit(f"failed: {' '.join(map(str, cmd))}")
    return done.stdout.strip()


class Unreachable(Exception):
    pass


class Unreleased(Exception):
    pass


def pull(*args):
    for wait in (0, 15, 45):
        time.sleep(wait)
        if subprocess.run(["ostree", "pull", *args]).returncode == 0:
            return
    raise Unreachable


def inspect(image, *options):
    """The image's metadata, or None if the registry says it has no such image."""
    done = subprocess.run(["skopeo", "inspect", *options, f"docker://{image}"], capture_output=True, text=True)
    if done.returncode == 0:
        return json.loads(done.stdout)
    # A name that was never pushed is reported as denied to some logins and as unknown to others.
    if re.search(r"manifest unknown|name unknown|denied|not found", done.stderr):
        return None
    raise SystemExit(done.stderr)


def image_name(app):
    # Image names are lowercase and allow only one separator in a row, so io.github._0cwa needs changing.
    return f"{OWNER}/flatpaks/{app['id'].lower().replace('._', '.')}"


def publish(app, arch):
    source, branch = app["source"], app.get("branch", "master")
    ref = f"app/{app['id']}/{arch}/{branch}"
    name = image_name(app)
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as work:
        repo = f"--repo={work}/repo"
        # Unlike an archive repository, this mode downloads prebuilt deltas. Fetching every file on its own
        # makes GitHub Pages refuse further requests.
        run("ostree", "init", repo, "--mode=bare-user-only")
        if "bundle" in app:
            releases = json.loads(run("gh", "api", f"repos/{OWNER}/{source}/releases?per_page=50"))
            release, asset = next(((r, a) for r in releases if app.get("prerelease") or not r["prerelease"]
                                   for a in r["assets"] if a["name"] == app["bundle"].format(arch=arch)), (None, None))
            if not release:
                raise Unreleased(f"{source} has no release with {app['bundle'].format(arch=arch)}")
            version = asset["digest"].removeprefix("sha256:")
        else:
            run("ostree", "remote", "add", repo, f"--gpg-import={here}/keys/{source}.gpg",
                "source", f"https://{OWNER}.github.io/{source}/repo/")
            pull(repo, "--commit-metadata-only", "source", ref)
            version = run("ostree", "rev-parse", repo, f"source:{ref}")
        image = f"{REGISTRY}/{name}:{arch}-{version[:20]}"
        found = inspect(image)
        if not found:
            print(f"{ref}: copying {version[:12]}", flush=True)
            if "bundle" in app:
                run("gh", "release", "download", release["tag_name"], "-R", f"{OWNER}/{source}", "-p", asset["name"], "-D", work)
                if run("sha256sum", f"{work}/{asset['name']}").split()[0] != version:
                    raise SystemExit(f"{asset['name']} does not match its checksum")
                run("flatpak", "build-import-bundle", "--no-update-summary", f"{work}/repo", f"{work}/{asset['name']}")
            else:
                # ostree skips the delta when it already has the ref, which the metadata pull above created.
                run("ostree", "refs", repo, "--delete", f"source:{ref}")
                pull(repo, "source", ref)
                run("ostree", "refs", repo, f"--create={ref}", f"source:{ref}")
            run("flatpak", "build-bundle", "--oci", f"--arch={arch}", f"{work}/repo", f"{work}/image", app["id"], branch)
            run("skopeo", "copy", "--quiet", "--preserve-digests", f"oci:{work}/image", f"docker://{image}")
            found = inspect(image)
    labels = (inspect(image, "--config")["config"].get("Labels")) or {}
    if labels.get("org.flatpak.ref") != ref or "bundle" not in app and labels.get("org.flatpak.commit") != version:
        raise SystemExit(f"{image} is not {ref} at {version}")
    print(f"{ref}: {found['Digest']}", flush=True)
    return {"Name": name, "Images": [{
        "Tags": ["latest"], "Digest": found["Digest"], "MediaType": "application/vnd.oci.image.manifest.v1+json",
        "OS": "linux", "Architecture": OCI_ARCH[arch], "Labels": labels}]}


def live_results():
    """What the published index lists now; nothing before the first deployment."""
    try:
        with urllib.request.urlopen(f"{SITE}/index/static", timeout=60) as live:
            return json.load(live)["Results"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return []
        raise


def publish_or_keep(app, arch, live):
    """An app that cannot be pulled from its repository stays at the version users already have."""
    try:
        return publish(app, arch)
    except Unreleased:
        if not app.get("soon") or any(result["Name"] == image_name(app) for result in live):
            raise SystemExit(f"{app['id']} {arch}: no release has its file")
        print(f"{app['id']} is not released yet; the page shows it as coming soon")
        return None
    except Unreachable:
        name = image_name(app)
        for result in live:
            for image in result["Images"]:
                if result["Name"] == name and image["Architecture"] == OCI_ARCH[arch]:
                    print(f"::warning::{app['id']} {arch} could not be pulled (see the error above); keeping the current version")
                    return {"Name": name, "Images": [image]}
        raise SystemExit(f"{app['id']} {arch} could not be pulled (see the error above) and is not published yet")


def describe(app, labels):
    text = labels.get("org.freedesktop.appstream.appdata", "<component/>")
    component = ET.fromstring(text)
    component = component if component.tag == "component" else component.find("component")
    plain = lambda tag: next((e.text for e in component.findall(tag) if len(e.attrib) == 0), "") or ""
    # apps.json names an app whose package has no store description.
    return {"id": app["id"], "source": app["source"], "name": plain("name") or app.get("name", app["id"]),
            "summary": plain("summary") or app.get("summary", ""), "arches": app["arches"]}


ARROWS = '<svg viewBox="0 0 24 28" aria-hidden="true"><path d="M7 21V4M2 9l5-5 5 5M17 21V4M12 9l5-5 5 5M2 26h20"/></svg>'


def card(app, info, released):
    e = {key: html.escape(str(value)) for key, value in info.items()}
    source = f"https://github.com/{OWNER}/{e['source']}"
    tag, actions = "", ""
    if released:
        tag = "Preview" if app.get("branch") == "preview" or app.get("prerelease") else ""
        actions = (f'<a class="install" href="{e["id"]}.flatpakref" aria-label="Install {e["name"]}">Install</a>\n'
                   f'<button type="button" aria-describedby="{e["id"]}" data-copy="flatpak install --user --from {SITE}/{e["id"]}.flatpakref">Copy command</button>\n')
    elif app["arches"]:
        tag = "Coming soon"
    else:
        tag = "Not a Flatpak"
        actions = f'<a class="install" href="{source}#readme" aria-label="Set up {e["name"]}">Set it up</a>\n'
    tag = tag and f' <span class="tag">{tag}</span>'
    return f"""<li>
<div class="scene" style="--hue: {app['hue']}; --c: .15; --zoom: {app.get('zoom', 1)}"><div class="box"><div class="shadow"></div><div class="side">{ARROWS}</div><div class="top"></div><div class="front"><img src="icons/{next((here / "icons").glob(app["id"] + ".*")).name}" alt=""></div></div></div>
<div class="about">
<h3 id="{e['id']}">{e['name']}{tag}</h3>
<p>{e['summary']}</p>
<div class="do">{actions}<a href="{source}" aria-label="Source of {e['name']}">Source</a></div>
</div>
</li>
"""


def main():
    site = pathlib.Path(sys.argv[1])
    apps = json.loads((here / "apps.json").read_text())
    jobs = [(app, arch) for app in apps for arch in app["arches"]]
    live = live_results()  # Before the pulls, after which GitHub Pages may refuse requests.
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        images = list(pool.map(lambda job: publish_or_keep(*job, live), jobs))
    results = {}
    for image in filter(None, images):
        results.setdefault(image["Name"], {"Name": image["Name"], "Images": []})["Images"] += image["Images"]
    (site / "index").mkdir(parents=True, exist_ok=True)
    index = {"Registry": f"https://{REGISTRY}/", "Results": list(results.values())}
    (site / "index/static").write_text(json.dumps(index, indent=1, sort_keys=True))

    (site / "0cwa.flatpakrepo").write_text(
        f"[Flatpak Repo]\nTitle=0cwa's Flatpaks\nUrl=oci+{SITE}\nHomepage=https://github.com/{OWNER}/flatpaks\n"
        "Comment=Packaging apps as flatpaks which weren't before.\n")
    shutil.copytree(here / "icons", site / "icons", dirs_exist_ok=True)
    shutil.copytree(here / "assets", site / "assets", dirs_exist_ok=True)
    shelves = {}
    for app in apps:
        image = next((i for (a, _), i in zip(jobs, images) if a is app), None)
        info = describe(app, image["Images"][0]["Labels"] if image else {})
        if image:
            (site / f"{app['id']}.flatpakref").write_text(
                f"[Flatpak Ref]\nTitle={info['name']}\nName={app['id']}\nBranch={app.get('branch', 'master')}\n"
                f"Url=oci+{SITE}\nSuggestRemoteName=0cwa\nHomepage=https://github.com/{OWNER}/{app['source']}\n"
                f"RuntimeRepo={FLATHUB}\nIsRuntime=false\n")
        shelves.setdefault(app["shelf"], []).append(card(app, info, released=bool(image)))
    page = ""
    for number, (title, cards) in enumerate(shelves.items()):
        size = "first" if number == 0 else "short" if len(cards) == 1 else ""
        page += f'<section class="shelf {size}">\n<h2>{html.escape(title)}</h2>\n<ul>\n{"".join(cards)}</ul>\n</section>\n'
    (site / "index.html").write_text((here / "index.html.in").read_text().replace("@APPS@", page))


main()
