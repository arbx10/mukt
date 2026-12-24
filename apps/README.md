# Offline apps

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

[Try all five apps online](https://arbx10.github.io/favstar-christmas/apps/). Or download any archive and extract it. Open index.html in a modern browser.
On an iPhone or iPad, use the online links. The Files preview does not run the pages.
Each archive includes the working page, editable source, instructions and licences.
No hosted account or API key required. Use fictional examples only.

| Source | Features | Preview | Download |
| --- | --- | --- | --- |
| [Founder Atlas](founder-atlas/) | Track evidence, revise claims and export JSON | [Try](https://arbx10.github.io/favstar-christmas/apps/founder-atlas.html) | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/apps/downloads/founder-atlas.zip) |
| [Freedom Grants](freedom-grants/) | Explore a fictional scholarship proposal and whitepaper | [Try](https://arbx10.github.io/favstar-christmas/apps/freedom-grants.html) | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/apps/downloads/freedom-grants.zip) |
| [NODO](nodo/) | Review sample cards and export selected fields as vCards | [Try](https://arbx10.github.io/favstar-christmas/apps/nodo.html) | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/apps/downloads/nodo.zip) |
| [NODO for chat](nodo-chat/) | Try the review widget and local Erlang MCP adapter | [Try](https://arbx10.github.io/favstar-christmas/apps/nodo-chat.html) | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/apps/downloads/nodo-chat.zip) |
| [Album Shelf](album-shelf/) | Discover and play eight original synthesized tracks | [Try](https://arbx10.github.io/favstar-christmas/apps/album-shelf.html) | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/apps/downloads/album-shelf.zip) |

KnotMemo is now NODO. Old KnotMemo ZIP links still work and give the NODO ZIPs.

## Scope

These standalone editions use fictional content and no live backends.
Changes live in memory. Keep any local exports separate from distributed files.
Founder Atlas exports unencrypted JSON. NODO simulates card scans.
Freedom Grants accepts no applications. Album Shelf synthesizes audio locally.
The chat widget runs standalone or through a local Erlang/OTP 27+ adapter.
It does not include a hosted ChatGPT integration.

## Build everything

From a clone, run this at the repository root:

```sh
sh tools/build-apps.sh
```

It needs Python 3 and Rust 1.100.1 with `wasm32-unknown-unknown`.
It runs the core tests, then packs the skills and builds the pages, ZIPs and checksum files.
Add `--check` to compare the tree without writing. Any drift gives exit code 1.
Compressed bytes can differ between Python builds.
So the tool keeps any ZIP that already holds the right files.

## Rebuild offline

Run from each extracted app folder with Bash, GNU coreutils, awk, sed and cmp.
Keep source files in UTF-8 with LF line endings.
Replace `/*FOREVER*/` with all of `forever.css`, including its final newline.
The stylesheet embeds Ubuntu. Keep `UBUNTU-LICENCE.txt` with redistributed copies.

Founder Atlas, NODO and Album Shelf also embed WebAssembly.
Use Rust 1.100.1 with `wasm32-unknown-unknown` already installed for the reference build.
Other compiler versions may produce different bytes.
Replace `__WASM_BASE64__` with the compiled module’s unwrapped Base64.
Replace `__SCRIPT_SHA256__` last, with the Base64 SHA-256 of the finished script.
The page policy then runs that script and no other.
Freedom Grants only needs the stylesheet step. NODO for chat also needs the script hash.
The optional chat adapter targets Erlang/OTP 27 or later.

```sh
set -eu
tmp="$(mktemp -d)"
encoded=""
if [ -f core.rs ]; then
  rustc --edition=2021 --test -O core.rs -o "$tmp/test"
  "$tmp/test"
  rustc --edition=2021 --target wasm32-unknown-unknown --crate-type=cdylib \
    -C opt-level=z -C panic=abort -C strip=symbols core.rs -o "$tmp/core.wasm"
  encoded="$(base64 -w0 "$tmp/core.wasm")"
fi
LC_ALL=C awk -v wasm="$encoded" -v marker='/*FOREVER*/' '
  NR == FNR { css = css $0 ORS; next }
  {
    p = index($0, marker)
    if (p) $0 = substr($0, 1, p - 1) css substr($0, p + length(marker))
    sub(/__WASM_BASE64__/, wasm)
    print
  }
' forever.css index.template.html > "$tmp/page.html"
awk '/^<\/script>$/ { on = 0 } on { print } /^<script>$/ { on = 1; print "" }' \
  "$tmp/page.html" > "$tmp/script.js"
hash="$(sha256sum "$tmp/script.js" | cut -c 1-64 | tr a-f A-F | basenc --base16 -d | base64)"
sed "s|__SCRIPT_SHA256__|$hash|" "$tmp/page.html" > "$tmp/index.html"
cmp index.html "$tmp/index.html"
```

A silent `cmp` confirms an exact match. The original page stays untouched.
After editing sources, review `$tmp/index.html` before replacing the distributed page.

## Verify downloads

To verify archives, run `sha256sum -c SHA256SUMS` from the apps folder.
Each archive includes only its named folder. No remote service configuration is required.
Use the individual README files for limitations, controls and testing steps.
