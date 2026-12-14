# KnotMemo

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

Run native tests with `rustc --edition=2021 --test core.rs -o tests && ./tests`.
Build with an installed Rust WebAssembly target.

```sh
rustc --edition=2021 --target wasm32-unknown-unknown --crate-type=cdylib \
  -C opt-level=z -C panic=abort -C strip=symbols core.rs -o core.wasm
```

Replace the WebAssembly placeholder in `index.template.html` with unwrapped base64 from `core.wasm`.
Save the resulting file as `index.html`.
