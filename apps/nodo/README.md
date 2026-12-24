# NODO

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

Open `index.html` in a modern browser. No server or sign-in required.
JavaScript and WebAssembly must be enabled.

1. Search six fictional contacts by name, studio, role, phone or email.
2. Choose **Scan sample** to review another fictional card.
3. Confirm the correction or omit the phone. Save for this session.
4. Choose export fields. **Download VCF** includes the name and selected details.
5. Review saved cards, remove them, or reload to reset.

Only built-in examples are available. Scans and handwriting are simulated.
No file import, camera, address book, network requests or persistent app storage.
Search stays in memory. Downloads remain on your device after reload.
Sample notes and crossed-out numbers never enter the exported vCard.

## Source

Rust owns fixtures, session transitions and vCard 3.0 field selection.
The browser renders text, filters the list and saves selected bytes.
Each sample uses short fixed fields. Keep exported values single-line and escape-free.
Use a real vCard encoder before adapting this example for other inputs.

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
