# Planet M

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

Run native tests with Rust. Build the module with the WebAssembly target installed.

```sh
rustc --edition=2021 --test -O core.rs -o planet-tests
./planet-tests
rustc --edition=2021 --target wasm32-unknown-unknown --crate-type=cdylib -C opt-level=z -C panic=abort -C strip=symbols core.rs -o planet.wasm
```

Replace `__WASM_BASE64__` in the template with single-line base64 of `planet.wasm`.
Write that result to `index.html`. Keep the template intact.

This edition has no account, streaming integrations, submissions or editorial server.
