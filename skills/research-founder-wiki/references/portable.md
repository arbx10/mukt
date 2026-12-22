# Portable evidence exchange

Use this optional format for requested, private, machine-readable research exports.
Keep records separate from software, public examples, logs, and release archives.
Use UTF-8 JSON, stable string identifiers, and explicit schema versions.
Keep a readable Markdown brief alongside the data when useful.

## Version 1

Start from this empty structure. Never fabricate entries to fill arrays.

```json
{
  "schemaVersion": 1,
  "entities": [],
  "sources": [],
  "claims": [],
  "relationships": [],
  "reviews": []
}
```

Use an immutable, globally unique `id` string for each record.
Assign export-local identifiers, preserving them across authorized updates.
Keep any mapping to internal identifiers privately outside exports.
Use null for unavailable scalar values. Keep partial dates as supplied.
Use ISO timestamps with explicit timezone offsets for actual checks.
For monetary claims add decimal string `amount`, `currency`, and `unit`.
Include only public, durable source links. Remove credentials and tracking tokens.

| Array | Additional fields |
|---|---|
| entities | kind, name, aliases, jurisdiction, verifiedIdentifiers |
| sources | title, url, publisher, origin, published, accessed, limitations |
| claims | entityId, category, text, classification, confidence, eventDate, checked, evidence, supersedes, reason |
| relationships | fromId, toId, role, start, end, claimIds |
| reviews | entityIds, mode, scope, attempted, completed, outcome, checkedClaimIds, gaps, changes |

Use arrays for aliases, verifiedIdentifiers, evidence, plural ID fields, gaps, and changes.
Use evidence entries with `sourceId`, `location`, and `stance`.
Use supporting, opposing, or contextual as stance. Include both sides of disputes.
Use lowercase labels from the evidence standard. Record confidence as high, medium, low, or null.
Use completed, partial, or blocked as review outcome.
Store `attempted` and `completed` as timestamps. Use null for unfinished work.
Record replacements through `supersedes` and a reason. Keep earlier claims intact.

## Check before delivery

1. Parse serialized JSON and check expected version and array types.
2. Reject duplicate identifiers, unresolved references, and self-linked relationships.
3. Require evidence for every claim except open questions classified as unknown.
4. Require supporting claims for every relationship. Check chronological order where comparable.
5. Keep supersession chains acyclic and within one subject.
6. Compare counts, references, amounts, and reviewed findings against selected records.
7. Inspect exports for private links, secrets, and unrelated personal data.

On import, validate before merging. Preserve originals and reject unsupported versions.
Map imported identities explicitly. Never overwrite records automatically on matching names or IDs.
When migrating, retain original version and verify the transformed copy independently.
