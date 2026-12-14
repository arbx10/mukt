# Offline apps

Download any archive and extract it. Open index.html in a modern browser.
Each archive includes the working page, its source, instructions and MIT license.
No hosted account or API key required. Use fictional examples only.

| App | Try it | Download |
| --- | --- | --- |
| [Founder Atlas](founder-atlas/) | Track evidence, revise claims and export JSON | [ZIP](https://github.com/arbx10/openai/raw/refs/heads/main/apps/downloads/founder-atlas.zip) |
| [Freedom Grants](freedom-grants/) | Explore a fictional scholarship proposal and whitepaper | [ZIP](https://github.com/arbx10/openai/raw/refs/heads/main/apps/downloads/freedom-grants.zip) |
| [KnotMemo](knotmemo/) | Review sample cards and export selected fields as vCards | [ZIP](https://github.com/arbx10/openai/raw/refs/heads/main/apps/downloads/knotmemo.zip) |
| [KnotMemo for chat](knotmemo-chat/) | Try the review widget and local Erlang MCP adapter | [ZIP](https://github.com/arbx10/openai/raw/refs/heads/main/apps/downloads/knotmemo-chat.zip) |
| [Planet M](planet-m/) | Discover and play eight original synthesized tracks | [ZIP](https://github.com/arbx10/openai/raw/refs/heads/main/apps/downloads/planet-m.zip) |

## Scope

These standalone editions use fictional content and no live backends.
Changes live in memory. Keep any local exports separate from distributed files.
Founder Atlas exports unencrypted JSON. KnotMemo simulates card scans.
Freedom Grants accepts no applications. Planet M synthesizes audio locally.
The chat widget runs standalone or through a local Erlang/OTP 27+ adapter.
It does not include a hosted ChatGPT integration.

## Rebuild

The three Rust apps embed their WebAssembly modules directly in HTML.
Use a Rust toolchain with wasm32-unknown-unknown installed.
Reference build used Rust 1.100.1 and Erlang/OTP 27.
In each Rust app folder, run these commands with GNU coreutils.

```sh
set -eu
tmp="$(mktemp -d)"
rustc --edition=2021 --test core.rs -o "$tmp/test"
"$tmp/test"
rustc --edition=2021 --target wasm32-unknown-unknown --crate-type=cdylib \
  -C opt-level=z -C panic=abort -C strip=symbols core.rs -o "$tmp/core.wasm"
encoded="$(base64 -w0 "$tmp/core.wasm")"
sed "s|__WASM_BASE64__|$encoded|" index.template.html > "$tmp/index.html"
cmp index.html "$tmp/index.html"
```

To verify archives, run `sha256sum -c SHA256SUMS` from the apps folder.
Each archive includes only its named folder. No remote service configuration is required.
Use the individual README files for limitations, controls and testing steps.
