# Decisions

- **Save Garage does every save operation.** The forge never parses or writes save bytes; it drives Save Garage's documented local API with a private port and token. Save Garage's checks, backups and send verification stay in force.
- **The calling agent is the AI.** No API key or model is bundled. People get a deterministic word matcher; agents read `catalog` and pass `--ids`. Both paths share state resolution, known limits and previews.
- **Previews use Save Garage's own viewer** in a headless Chromium (Edge ships with Windows) over a stdlib WebSocket client, so the forge needs no packages and no browser pane. Frames are read from the WebGL canvas (preserveDrawingBuffer injected before page scripts).
- **Base layer by default.** The two base-layer pieces replace the default underwear in every made outfit unless underwear is asked for; `--under keep` turns it off.
- **Known game behaviour is data** (knowledge/known-limits.json) with what was seen; the maker never auto-picks a dropped piece.
- **Seven categories** organise every command, `capabilities`, `guide`, `menu`, README and SKILL, so people and agents see at once what exists and what to expect.
- **Two look routes:** `charLooks` (console-confirmed NPC look swap, with an automatic restore backup in `workspace/look-backups/`) and `mmChar` (raw kit edits and the `PlayerPed` swap, marked experimental).
- **Safe write defaults:** every mutating command takes `--dry-run`, `--file` or `--cloud`; nothing goes to the Xbox cloud without `--yes` or a yes at a terminal.
- **Catalogue and wardrobe are read live** from the installed Save Garage and the user's save, cached in the workspace; nothing of Save Garage's data or the user's save is committed.
