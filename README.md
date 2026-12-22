# 0cwa's Flatpaks

Packaging apps as flatpaks which weren't before.

## Install

Add the repository once:

```sh
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak remote-add --user --if-not-exists 0cwa https://0cwa.github.io/flatpaks/0cwa.flatpakrepo
```

Then install any of these with `flatpak install --user 0cwa <app ID>`, or from [the website](https://0cwa.github.io/flatpaks/). `flatpak update` updates them along with everything else.

| App | App ID | Processors | Packaging |
|---|---|---|---|
| Bramble | `io.github._0cwa.Bramble` | x86_64, aarch64 | [bramble-flatpak](https://github.com/0cwa/bramble-flatpak) |
| Collie Desktop (preview) | `io.github._0cwa.CollieDesktop` | x86_64 | [Collie-Desktop](https://github.com/0cwa/Collie-Desktop) |
| Filen | `io.filen.Filen` | x86_64, aarch64 | [filen-flatpak](https://github.com/0cwa/filen-flatpak) |
| Footy | `computer.footy.app` | x86_64 | [footy](https://github.com/0cwa/footy) |
| LearnHarness | `io.github._0cwa.LearnHarness` | x86_64 | [learnharness-flatpak](https://github.com/0cwa/learnharness-flatpak) |
| T3 Code | `com.t3tools.t3code` | x86_64 | [t3-flatpak](https://github.com/0cwa/t3-flatpak) |

Report a problem in the app's packaging repository.

### Switch from an app's own repository

An installed app keeps updating from where it came from. To move one here, reinstall it; your data stays:

```sh
flatpak install --user --reinstall 0cwa io.github._0cwa.Bramble
```

## How it works

Each app is built and released in its own repository. Every hour, `publish.py` looks for new versions, copies them to GitHub's container registry, and writes the list Flatpak reads to GitHub Pages. The registry holds the apps because together they exceed the 1 GB limit of a Pages site. A new list goes live only after every app in it has been installed from it.

Apps are checked against their own repository's signing key, in `keys/`, when they are copied. Flatpak then downloads them over HTTPS and checks them against the checksums in the list; the list itself is not signed.

## Add an app

Add it to `apps.json`, naming the repository that builds it as `source`. That repository can offer the app in either of two ways:

- **A `.flatpak` file in its GitHub releases.** Set `bundle` to the file name, such as `"example-{arch}.flatpak"`. The newest release is used, pre-releases included.
- **A signed Flatpak remote on its GitHub Pages.** Save the public signing key as `keys/<source>.gpg`.

The repository must be public. Add a row to the table above, and open a pull request to have it tested.
