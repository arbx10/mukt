---
name: flight-hunter
description: Compare flight quotes and route alternatives by verified whole-party costs and travel times. Use for one-time searches, fare breakdowns and offline comparison.
---

# Flight Hunter

Read [comparison rules](references/compare.md) before searching or ranking.
Never reserve, book or pay, even with access or permission.
Never ask for booking references, passport numbers or payment details.
If the user shares one anyway, do not use it or repeat it.
For monitoring requests, use Live Flight Hunter when available.
Otherwise provide a reusable check with explicit limits.

## Optional offline calculation

Use [Rust calculator](scripts/compare.rs) for reviewed whole-party cash quotes in integer INR.
No provider connection or live verification occurs. For Canadian dollars or any other currency, skip the calculator. Compare in text and name the currency.
Run from this directory in a private workspace.

```sh
rustc --edition=2021 -O scripts/compare.rs -o fares
./fares --help
./fares --demo
[ -e quotes.tsv ] || ./fares --template > quotes.tsv
```

Replace synthetic rows with reviewed quotes. Keep sources and timestamps separately.
Use unique anonymous IDs. Set evidence to manual for reviewed entries.
Use ? for unknown, 0 for included charges. Reject stale quotes.
Check fare rules, route eligibility, timing and every uncovered constraint manually.
Supply --allow once per approved alternative route when comparing different itineraries.
Use --first-row only if required. Budget excludes ground costs.
Never pass currencies, fractions or reward fares unsupported by this calculator.

```sh
./fares --max-stops 0 --min-checked 15 < quotes.tsv
```

Demo result should show agency payable 5300 and direct payable 5400.
Direct wins including ground travel at 5600 versus 5800.
The command reads TSV. Convert legacy JSON fields explicitly before use.

## Visual output

For designed pages and reports, follow the [Forever Design System](references/skill-style.md).
Use the [project icon](assets/icon.svg) for visual exports. Keep text-only results compact.
Align total costs, journey times and baggage by route. Mark unknown costs explicitly.
