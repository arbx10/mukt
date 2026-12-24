# Founder Atlas

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

Offline notebook for tracing startup claims, founders, and investment relationships.

## Start

Open `index.html` in a modern browser supporting WebAssembly and JavaScript.
No installation, sign-in, server, or network connection required.
Explore fictional profiles or select **New notebook** for an empty collection.

1. Add profiles for founders, companies, investment firms, or funds.
2. Add source titles, publishers, dates, and precise references.
3. Open a profile. Add statements, open questions, or directed relationships.
4. Cite evidence. Disputed entries require two distinct sources. Verify independence manually.
5. Revise from the originating profile. Earlier claims remain available.
6. Watch profiles or queue manual checks. Record findings after reviewing evidence.
7. Choose **Export JSON** and verify the download before closing.
8. Select **Open JSON** to resume from a saved file.

## Data and limits

Records stay in memory until exported. Reloading discards session changes.
After any edit a reminder stays in view, even once exported. The page cannot tell whether a file was saved.
iPhone and iPad browsers give no other warning on closing.
Exports contain unencrypted notes, citations, claim revisions, and review history.
Keep exports separate from distributed files. Avoid sensitive personal information.
If you record real people, you are responsible for those notes.
Editing a profile replaces its details in place.
Review dates use whole UTC days. Review requests require manual action.
No automated research, identity verification, cloud sync, or collaboration.
The browser displays references as text and never opens them automatically.

Notebook version 1 uses UTF-8 JSON with four ordered lists.
A file that is not valid UTF-8 is refused, so no letter is swapped.
Preserve list order because references use one-based positions.
Zero means no linked record or an outstanding review request.
Each list supports 2,000 records. File limit is 3,000,000 bytes.
This edition imports its own notebook format. Keep originals before migrations.

## Development

`core.rs` implements citation requirements, revision checks, deadlines, and queue priority.
`index.template.html` supplies interface, serialization, and browser events.
The distributed HTML embeds compiled Rust directly as WebAssembly.
No third-party runtime packages required.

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
