# Forever Design System (FDS) for the web

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

[Download the offline catalogue](https://github.com/arbx10/mukt/raw/refs/heads/main/design/catalogue.html).
Open it locally. Each entry links to its source and ZIP on GitHub.

## Use the foundation

Add [forever.css](forever.css) and [ubuntu.css](ubuntu.css) before the component styles.
The first file defines colours, typography, spacing and corners.
The second embeds the Ubuntu regular and bold TTF files, unmodified.
The same files sit here as Ubuntu-R.ttf and Ubuntu-B.ttf, byte for byte from Canonical.
Keep the [Ubuntu Font Licence](UBUNTU-LICENCE.txt) with the fonts.

Use one 640px reading column with at least 16px side margins.
Set controls in the system typeface, body in Ubuntu and posts in Lato.
Lato needs a separate local font. These apps contain no social posts.
Use white surfaces, 6px corners and fine borders on the grey background.
Give buttons 4px corners. Test focus and text at narrow widths.
Use navy for callouts, gold for saved states or first place.
Set small links in the darker rule blue on white.
Reserve bright hero blue for large lettering. Use Oxford blue for Freedom Grants.

## Maintain the downloads

Each app carries a local copy of the combined foundation.
After edits, run this from the repository root.

```sh
for d in apps/*/; do
  test -f "${d}index.template.html" || continue
  cat design/forever.css design/ubuntu.css > "${d}forever.css"
  cp design/UBUNTU-LICENCE.txt "$d"
done
```

Rebuild using the [app instructions](../apps/README.md). Review each app before packaging.
Keep the catalogue self-contained. Update its embedded CSS, icons and links together.
Check names and hashes before distributing a new archive.
Use the [skill style guide](../skills/maintain-open-core/references/skill-style.md) for visual exports.
Use only authorised product marks. This package includes no master brand logo.
