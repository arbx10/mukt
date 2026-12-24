# MUKT

Open skills and offline apps.

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

[Try all five apps](https://arbx10.github.io/favstar-christmas/apps/) · [Download the catalogue](https://github.com/arbx10/mukt/raw/refs/heads/main/design/catalogue.html) · [Offline apps](apps/) · [Forever Design System files](design/)

Six portable skills and five offline apps. Start with any ZIP below.

| Skill | Main use | Download |
| --- | --- | --- |
| <img src="skills/flight-hunter/assets/icon.svg" width="24" height="24" alt=""> [Flight Hunter](skills/flight-hunter/SKILL.md) | Compare fares and journey costs | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/downloads/flight-hunter.zip) |
| <img src="skills/live-flight-hunter/assets/icon.svg" width="24" height="24" alt=""> [Live Flight Hunter](skills/live-flight-hunter/SKILL.md) | Recheck live fares and define expiring alerts | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/downloads/live-flight-hunter.zip) |
| <img src="skills/nodo/assets/icon.svg" width="24" height="24" alt=""> [NODO](skills/nodo/SKILL.md) | Convert fictional contacts between vCard, JSON and CSV | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/downloads/nodo.zip) |
| <img src="skills/research-founder-wiki/assets/icon.svg" width="24" height="24" alt=""> [Founder Research](skills/research-founder-wiki/SKILL.md) | Verify founder, investor and startup evidence | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/downloads/research-founder-wiki.zip) |
| <img src="skills/startup-naming-hunter/assets/icon.svg" width="24" height="24" alt=""> [Startup Naming Hunter](skills/startup-naming-hunter/SKILL.md) | Screen brand, language, domain and handle risks | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/downloads/startup-naming-hunter.zip) |
| <img src="skills/maintain-open-core/assets/icon.svg" width="24" height="24" alt=""> [Maintain Open Core](skills/maintain-open-core/SKILL.md) | Build public software with private settings | [ZIP](https://github.com/arbx10/mukt/raw/refs/heads/main/downloads/maintain-open-core.zip) |

KnotMemo is now NODO. Old KnotMemo ZIP links still work and give the NODO ZIPs.

## Offline apps

[Download five standalone apps with source](apps/README.md). Extract any ZIP and open index.html.

## Start

1. Download one ZIP. Verify its digest against [SHA256SUMS](SHA256SUMS).
2. Extract the named folder. Preserve its subdirectories.
3. Open SKILL.md or place the folder in your compatible agent's skills directory.
4. Inspect scripts before running them. Try the synthetic examples first.

The Markdown workflows need no installation. Each ZIP includes its own MIT licence.
Live research requires authorized sources. Monitoring requires a separate scheduler.
No booking, workspace credentials, contact sync or hosted service comes bundled.
NODO supports fictional contacts only. Flight calculations accept whole-party INR cash in TSV.
Legacy JSON fare files need explicit field conversion.

A skill is a set of written instructions. An assistant can still get things wrong. Check its work before you rely on it. These skills and apps are not legal, tax or financial advice.

## Rebuild and check

Use a recent stable Rust compiler. Reference build used Rust 1.100.1.
Run these commands from the repository root with a POSIX shell and GNU coreutils.
The three utilities use only the standard library. No registry downloads are needed.

```sh
set -eu
tmp="$(mktemp -d)"
for f in skills/flight-hunter/scripts/compare.rs skills/nodo/scripts/contacts.rs skills/maintain-open-core/scripts/package.rs
do
  rustc --edition=2021 -Dwarnings --test "$f" -o "$tmp/test"
  "$tmp/test"
done
rustc --edition=2021 -O skills/maintain-open-core/scripts/package.rs -o "$tmp/pack"
for manifest in manifests/*.txt
do
  name="$(basename "$manifest" .txt)"
  "$tmp/pack" "skills/$name" "$manifest" "$tmp/$name.zip"
  cmp "$tmp/$name.zip" "downloads/$name.zip"
done
sha256sum -c SHA256SUMS
```

After editing a skill, copy its new ZIP over the one in `downloads`. For NODO, copy it to `knotmemo.zip` too.
Then run `sh tools/build-apps.sh`. It refuses any skill ZIP that differs from its folder.
Run the Python tests last:

```sh
python3 -m unittest discover -s tests
```

A skipped rebuild test means that Rust 1.100.1 is missing. Then nothing has tied `core.rs` to its WebAssembly.
Do not release on a skip. The chat adapter tests need Erlang/OTP 27 or later.

## Contribute

Use synthetic fixtures and small focused changes. Update tests and manifests together.
Check every changed file, including examples and archive metadata, before publishing.
Keep deployment settings and personal data outside this repository.
Read [release and recovery](skills/maintain-open-core/references/release.md) for maintenance guidance.

<!-- credits:start (made by tools/credits.py from credits.json, do not edit) -->
## Credits

Made by Raj Basu (Aparajit Basu).

Raj is a pretty weird and goofy guy. Raj keeps trying different things: daydreaming, design, business and building silly little things. Raj keeps having good luck.

- Contact: DM Raj on LinkedIn: <https://www.linkedin.com/in/rajbasu>

Free and open source, under the MIT licence. See [CREDITS.md](CREDITS.md).

Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.
<!-- credits:end -->

## Notice

MUKT is an independent project.
It is not affiliated with, endorsed by or sponsored by OpenAI or Anthropic.
ChatGPT and OpenAI are trade marks of OpenAI.
Claude is a trade mark of Anthropic.

## Licence

[MIT licence](LICENSE). Free and open source.
