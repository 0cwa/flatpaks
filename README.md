# Kaia's Flatpaks

Packaging apps as flatpaks which weren't before.

## Apps

### Collie

Our own apps.

<table>
<tr>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/Collie-Desktop"><img src="icons/io.github._0cwa.CollieDesktop.png" width="80" height="80" alt=""><br><b>Collie Desktop</b></a><br>
Private messaging and calls. Preview release.<br>
<sub><code>io.github._0cwa.CollieDesktop</code></sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/collie-pack"><img src="icons/im.collie.Pack.png" width="80" height="80" alt=""><br><b>Collie Pack</b></a><br>
Self-hosted push notifications and relay for Collie<br>
<sub><code>im.collie.Pack</code></sub>
</td>
</tr>
</table>

### We also work on

<table>
<tr>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/footy"><img src="icons/computer.footy.app.png" width="80" height="80" alt=""><br><b>Footy</b></a><br>
Dictation with local speech-to-text<br>
<sub><code>computer.footy.app</code></sub>
</td>
</tr>
</table>

[**LocalAI for secureblue**](https://github.com/0cwa/LocalAI-SBlue) runs AI models on your own computer, in a locked-down container on [secureblue](https://secureblue.dev). It is not a Flatpak: a script in its repository installs it.

### Community

Unofficial builds of other people's apps.

<table>
<tr>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/bramble-flatpak"><img src="icons/io.github._0cwa.Bramble.png" width="80" height="80" alt=""><br><b>Bramble</b></a><br>
Offline-first password manager<br>
<sub><code>io.github._0cwa.Bramble</code></sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/t3-flatpak"><img src="icons/com.t3tools.t3code.png" width="80" height="80" alt=""><br><b>T3 Code</b></a><br>
Desktop app for coding agents<br>
<sub><code>com.t3tools.t3code</code></sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/learnharness-flatpak"><img src="icons/io.github._0cwa.LearnHarness.png" width="80" height="80" alt=""><br><b>LearnHarness</b></a><br>
Adaptive lessons and a personal knowledge graph<br>
<sub><code>io.github._0cwa.LearnHarness</code></sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/magda-flatpak"><img src="icons/io.github._0cwa.MAGDA.png" width="80" height="80" alt=""><br><b>MAGDA</b></a><br>
Digital audio workstation. Unofficial build, preview release.<br>
<sub><code>io.github._0cwa.MAGDA</code></sub>
</td>
</tr>
<tr>
<td align="center" valign="top" width="25%">
<a href="https://github.com/0cwa/filen-flatpak"><img src="icons/io.filen.Filen.png" width="80" height="80" alt=""><br><b>Filen</b></a><br>
End-to-end encrypted cloud storage. In maintenance mode.<br>
<sub><code>io.filen.Filen</code></sub>
</td>
</tr>
</table>

## Install

Add the repository once:

```sh
flatpak remote-add --user --if-not-exists 0cwa https://0cwa.github.io/flatpaks/0cwa.flatpakrepo
```

Then install any app by its ID, such as `flatpak install --user 0cwa io.filen.Filen`, or from [the website](https://0cwa.github.io/flatpaks/). `flatpak update` updates them along with everything else.

All apps run on x86_64. Bramble and Filen also run on aarch64. Report a problem in the app's own repository, linked above.

### Switch from an app's own repository

An installed app keeps updating from where it came from. To move one here, reinstall it; your data stays:

```sh
flatpak install --user --reinstall 0cwa io.github._0cwa.Bramble
```

## How it works

Each app is built and released in its own repository. Every hour, `publish.py` looks for new versions, copies them to GitHub's container registry, and writes the list Flatpak reads to GitHub Pages. The registry holds the apps because together they exceed the 1 GB limit of a Pages site. A new list goes live only after CI has installed each x86_64 app from it.

When an app is copied, it is checked against its own repository's signing key in `keys/`, or against the checksum GitHub gives for its release file. Flatpak then downloads them over HTTPS and checks them against the checksums in the list; the list itself is not signed.

## Add an app

Add it to `apps.json`, naming the repository that builds it as `source`. That repository can offer the app in either of two ways:

- **A `.flatpak` file in its GitHub releases.** Set `bundle` to the file name, such as `"example-{arch}.flatpak"`. The newest release that has the file is used. Pre-releases count only with `"prerelease": true`.
- **A signed Flatpak remote on its GitHub Pages.** Save the public signing key as `keys/<source>.gpg`.

With `"soon": true`, an app that has no release yet is shown as coming soon, and becomes installable once it is released.

The rest describes the app on the website:

- `name` and `summary`: keep the summary to a few words. `fullname` is for an app whose `name` only makes sense under its heading. `note` is a remark beside the name.
- `group`: the heading it stands under, one of those in `page.py`. `size`: `large`, `medium` or `small`.
- `colours`: the five colours of its quilt block, taken from its icon: three main ones, an accent that is used sparingly, and the cloth behind the icon.
- `cut`: any number. Each gives a different block; try a few and keep the best.
- `zoom`: enlarges an icon that has a wide margin.

App stores show what the package says about itself, with two additions:

- `screenshots`: the PNG files in `screenshots/<app ID>/`, each with a caption. They replace any the package names. Use made-up data in them.
- `appstream/`: a description and icons for an app whose package has none.

`python3 page.py DIRECTORY` writes the page to a directory so you can look at it.

`assets/banner.png` is the picture shown when someone shares the website. `python3 banner.py FILE.html` writes the page to take it from, as a 1200x630 screenshot.

The repository must be public. Save an icon as `icons/<app ID>.png` or `.svg`, add the app to the list above, and open a pull request to have it tested.
