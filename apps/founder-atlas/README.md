# Founder Atlas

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
Exports contain unencrypted notes, citations, claim revisions, and review history.
Keep exports separate from distributed files. Avoid sensitive personal information.
Editing a profile replaces its details in place.
Review dates use whole UTC days. Review requests require manual action.
No automated research, identity verification, cloud sync, or collaboration.
The browser displays references as text and never opens them automatically.

Notebook version 1 uses UTF-8 JSON with four ordered lists.
Preserve list order because references use one-based positions.
Zero means no linked record or an outstanding review request.
Each list supports 2,000 records. File limit is 3,000,000 bytes.
This edition imports its own notebook format. Keep originals before migrations.

## Development

`core.rs` implements citation requirements, revision checks, deadlines, and queue priority.
`index.template.html` supplies interface, serialization, and browser events.
The distributed HTML embeds compiled Rust directly as WebAssembly.
No third-party runtime packages required.

Run native tests with a Rust compiler.

```sh
rustc --edition=2021 --test core.rs -o atlas-tests
./atlas-tests
```

Build the browser module with the Rust WebAssembly target installed.

```sh
rustc --edition=2021 --target wasm32-unknown-unknown --crate-type=cdylib \
  -C opt-level=z -C panic=abort -C strip=symbols core.rs -o core.wasm
```

Replace the template's WebAssembly placeholder with single-line Base64 of `core.wasm`.
Save the result as `index.html`. Keep the template unchanged.
