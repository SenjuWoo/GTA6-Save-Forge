# Changelog

## 0.1.2

- `SHA256SUMS.txt` now uses LF line endings, so `sha256sum -c` works unmodified on Linux and macOS (0.1.1 shipped CRLF sums from the Windows build).

## 0.1.1

- Proper release assets: portable Windows ZIP (unzip, double-click `START-HERE.bat`), Python wheel and sdist. The 0.1.0 release shipped with no assets attached.
- README now points at the release ZIP instead of GitHub's source ZIP.

## 0.1.0

- First release.
- Curated Lucia preset (ten in-game-tested looks) as the default.
- One-command Xbox cloud install through Save Garage: wardrobe order, Save Garage's checks, pre-send backup, automatic redo when the cloud changes mid-run, wait for the game to be quit.
- Restore, capture, share codes and a Save Garage outfit file, and writing a preset into a decrypted save file (PS5 and other local saves).
- Describe-to-outfit (`make`): plain words or garment ids become an outfit with resolved states, base layer by default (in place of the default underwear unless underwear is asked for), avoid-list, known game drops never auto-picked, helmet/ponytail pairing.
- 3D previews (`preview`, `make`): Save Garage's own viewer rendered headless on the GPU in Edge or Chrome, front and back, one contact sheet, piece names under each outfit.
- Menu (`START-HERE.bat`), `doctor`, `guide`, `plan`, JSON output and stable exit codes for agents, agent skill.
- Known game behaviour as data: pieces the game strips from saved outfits, viewer artifacts, Lucia's wardrobe order.
