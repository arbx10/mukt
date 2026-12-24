# Album Shelf

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

Open `index.html` locally in a browser with WebAssembly and Web Audio enabled.
Press **Play** to start. Eight original instrumental sketches run entirely offline.
All artists are fictional. City labels set the scene.

## Listening

- Search by track, artist, city or genre. Select an artist to filter.
- Save a track or follow its artist. Reloading clears both lists.
- Playback advances through visible tracks and stops after the last one.
- Previous and next wrap around. Use the slider to seek.
- Use device volume on small screens.

## Source

`core.rs` contains catalogue filters, queue navigation and a 24 kHz mono synthesizer.
It uses bounded integer sample buffers, chord progressions, percussion and delay.
No downloaded recordings, external crates or audio plugins are required.
`index.template.html` supplies track labels, geometric covers and browser controls.
The browser copies each synthesized track into a Web Audio buffer.
The player keeps only the most recently rendered track.

This edition has no account, streaming integrations, submissions or editorial server.

## Rebuild offline

Run from this app’s folder with Bash, GNU coreutils, awk, sed and cmp.
Keep source files in UTF-8 with LF line endings.
Replace `/*FOREVER*/` with all of `forever.css`, including its final newline.
The stylesheet embeds Ubuntu. Keep `UBUNTU-LICENCE.txt` with redistributed copies.

Use Rust 1.100.1 with `wasm32-unknown-unknown` already installed for the reference build.
Other compiler versions may produce different bytes.
Replace `__WASM_BASE64__` with the compiled module’s unwrapped Base64.
Replace `__SCRIPT_SHA256__` last, with the Base64 SHA-256 of the finished script.
The page policy then runs that script and no other.

```sh
set -eu
tmp="$(mktemp -d)"
rustc --edition=2021 --test -O core.rs -o "$tmp/test"
"$tmp/test"
rustc --edition=2021 --target wasm32-unknown-unknown --crate-type=cdylib \
  -C opt-level=z -C panic=abort -C strip=symbols core.rs -o "$tmp/core.wasm"
encoded="$(base64 -w0 "$tmp/core.wasm")"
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
