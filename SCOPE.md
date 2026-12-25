# MUKT: scope

Read from the code on 25 Dec 2026. Update this file when the code changes.

## What it does and who uses it

- Six portable skills and five small offline apps, free to download.
- Skills: Flight Hunter, Live Flight Hunter, NODO, Founder Research, Startup Naming Hunter, Maintain Open Core.
- Apps: Founder Atlas, Freedom Grants, NODO, NODO for chat, Album Shelf.
- Users: people with an AI agent that reads skills, and anyone with a browser.

## Stack and hosting

- Skills are Markdown, with three Rust command-line tools.
- Apps are single HTML files. Three embed Rust, compiled to WebAssembly.
- NODO for chat adds an optional Erlang adapter that runs on your own computer.
- Build and test tools use Python and shell.
- GitHub hosts the source and the ZIPs. No server runs from this repo.
- Live app pages are copies, served by GitHub Pages from `arbx10/favstar-christmas`.

## Data it stores

- The repo holds fictional sample data only.
- The apps keep changes in memory. A reload clears them.
- Founder Atlas exports its notebook as unencrypted JSON, saved on your device.
- NODO saves a contact file only when you download one.

## Logins, payments and outside APIs

- Logins: none.
- Payments: none.
- Outside APIs: none in the code. The app pages block network requests.
- Live Flight Hunter, Founder Research and Startup Naming Hunter guide live research.
- That research runs through your own agent, under each site's terms.

## What worries us most

- Founder Atlas can hold notes on real people, and its export is unencrypted.
- Fares, names and research can be wrong or stale. Check them before you act.
- Skipped rebuild tests mean nobody has matched the WebAssembly to its source.
- The live app copies can fall behind this repo.

## What users should not touch

- `index.html` in any app folder. Edit `index.template.html`, then rebuild.
- `SHA256SUMS`, `apps/SHA256SUMS` and every ZIP. The build tool writes them.
- The credits block in the README. `tools/credits.py` writes it from `credits.json`.
- The old KnotMemo files. They keep earlier links working.
- Real contacts in NODO. Use invented ones only.
