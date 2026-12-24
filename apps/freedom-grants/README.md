# Freedom Grants

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

Open `index.html` directly in any modern browser. All sections work offline.

This fictional scholarship demo includes an overview, sample proposal and short whitepaper.
Applications and contributions are closed. No data submission, scripts or remote assets.

## Adapt the template

- Edit sections in `index.template.html`. Keep section IDs aligned with navigation links.
- Adjust shared colours in `forever.css` and overrides inside the template. The default primary colour is Oxford blue.
- Edit the original campus illustration within the inline SVG.
- Print the page or save as PDF using browser print controls.

## Rebuild offline

Run from this app’s folder with Bash, GNU coreutils, awk and cmp.
Keep source files in UTF-8 with LF line endings.
Replace `/*FOREVER*/` with all of `forever.css`, including its final newline.
The stylesheet embeds Ubuntu. Keep `UBUNTU-LICENCE.txt` with redistributed copies.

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
' forever.css index.template.html > "$tmp/index.html"
cmp index.html "$tmp/index.html"
```

A silent `cmp` confirms an exact match. The original page stays untouched.
After editing sources, review `$tmp/index.html` before replacing the distributed page.

## Check the result

Disconnect from the network and reopen the page. Follow every navigation link.
Use Tab and Enter to open both disclosure panels. Check narrow screens with enlarged text.
Preview the printed document for readable headings and page breaks.
