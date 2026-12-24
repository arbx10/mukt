# NODO for chat

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

Open index.html offline. Select fictional card fields and review the vCard before downloading.
Name stays included. Corrected phone requires selection. Old number stays excluded.
No network, address book, private workspace or account required.

## Rebuild offline

Run from this app’s folder with Bash, GNU coreutils, awk, sed and cmp.
Keep source files in UTF-8 with LF line endings.
Replace `/*FOREVER*/` with all of `forever.css`, including its final newline.
The stylesheet embeds Ubuntu. Keep `UBUNTU-LICENCE.txt` with redistributed copies.
Replace `__SCRIPT_SHA256__` last, with the Base64 SHA-256 of the finished script.
The page policy then runs that script and no other.

```sh
set -eu
tmp="$(mktemp -d)"
LC_ALL=C awk -v marker='/*FOREVER*/' '
  NR == FNR { css = css $0 ORS; next }
  {
    p = index($0, marker)
    if (p) $0 = substr($0, 1, p - 1) css substr($0, p + length(marker))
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

## Optional local chat integration

Use Erlang/OTP 27 or later with its built-in JSON module.
From this directory run the self-test, then start the local stdio adapter.

```sh
escript nodo.escript --test
escript nodo.escript
```

Use a local MCP client supporting stdio. Pass the absolute script path to escript.
Send one JSON-RPC message per line. Use only trusted local input.
The review_sample tool accepts an optional preset of work or minimal.
Clients without widget support receive a text summary. The standalone page remains available.
There is no hosted endpoint, authorization service or marketplace registration.
This sample is independent of any provider endorsement.
