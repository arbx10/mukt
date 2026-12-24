# Screening checklist

## Set scope once per run

Freeze dated lists before checking names. Record retrieval dates and source links.
Reuse observations across equivalent spellings while preserving each distinct registration target.
Start with highest-risk checks. Log skipped checks after a decisive failure.
If full coverage was requested, finish remaining checks or disclose exact gaps.
Follow service limits. Never submit confidential projects to unapproved third parties.

## Language

List target languages, scripts and dialects. Include common code-switching and slang.
Check transliterations, soundalikes, plural forms, initials, word boundaries and typical misspellings.
Check offensive, discriminatory, sensitive and misleading interpretations.
Treat an offensive or discriminatory reading about a group of people as sensitive.
Drop any name with a sensitive reading, suspected ones too.
Give only the name and the word "sensitive". Count it as failed.
Never write what the sensitive reading is, in any note, table or report.
For other risks, record language, form, risk, evidence quality and unresolved native review.
Keep documented speaker judgments distinct from dictionary checks or automated inference.
Never guarantee universal safety.

## Brands and marks

Review companies, products, app stores, directories, and official registries in target markets.
Use national sources and relevant international databases such as WIPO.
Check exact, phonetic, translated, spaced and visually similar names.
Inspect relevant goods, services, adjacent classes, mark status and territory.
Record match, jurisdiction, class, conflict reason and source. Report screening limits.
Check company and business name registers too. A name free on one register clears nothing on another.
Never promise registrability or legal clearance.

## Domains

For exhaustive checks, use the current [IANA root zone](https://www.iana.org/domains/root/db).
Preserve delegated, restricted and internationalized entries. Check registry-specific rules.
Keep human and ASCII forms together. Flag confusable Unicode characters.
Use registry or registrar evidence of actual purchase eligibility.
A missing registration record or DNS response cannot prove availability.
Record premium pricing, renewal terms, applicant restrictions, and exceptions.
Classify eligible, taken, blocked, premium pending approval, restricted, or unverified.

## Social handles

Build dated platform list from credible monthly active user disclosures.
Record period, geography and precise metric. Identify estimates and missing disclosures.
Separate downloads, registered accounts and daily users from monthly active users.
Use authorized platform checks for exact claimability. A missing profile proves nothing.
Keep reserved, taken, restricted, unavailable for checking, and verified claimable statuses distinct.
Handle variants require separate approval and never satisfy exact-match requirements.

## Evidence record

Use one row per candidate and target. Preserve these fields in UTF-8.

```text
candidate | form | check | target | scope_date | checked_at | status | source | restriction | next_step
```

Include timezone. Count passed, failed, unresolved and skipped separately.
Reconcile sums against frozen coverage lists. Do not invent unknown denominators.
