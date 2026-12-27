---
name: cli-invoice
description: 'Generates PDF invoices with the maaslalani/invoice CLI, storing the command as the source. Use when the user wants to create or regenerate an invoice.'
---

**The command IS the source.** Store each invoice's command in your notes (one fenced block per invoice); regenerate on demand. Never persist PDFs. Needs the `invoice` CLI (`brew install invoice`).

```bash
invoice generate --from "Name" --to "Client" \
  --id "2026-001" --date "Mar 31, 2026" --due "Apr 14, 2026" \
  --item "Work" --quantity 40 --rate 75 [--tax 0.05] \
  [--note "E-transfer to addr@example.com"] [--output a.pdf]
```

Repeat `--item`/`--quantity`/`--rate` once per line item. `--import file.json` takes parallel arrays (`items`/`quantities`/`rates`), not objects.

**Pin `--id`, `--date`, `--due`.** They default to today's date, so an unpinned command regenerates a different invoice. **Always pass `--from`/`--to`**: the defaults are placeholder company names. The CLI reads no environment variables.

**Fractional quantity:** add up all units billed at one rate, bill the whole units at that rate, then add the rest as its own line with quantity 1. 5.95 h at $30:

```bash
--item "Work (5h)" --quantity 5 --rate 30 \
--item "Work - remaining 0.95h" --quantity 1 --rate 28.50   # 0.95 × 30; total $178.50
```

**Don't:** floats in `--quantity` (the tool fails with `strconv.Atoi`), or a scaled quantity such as `595 × 0.30`, which hides the agreed rate; commas in `--item` (each part becomes its own line); percentages for tax/discount (use decimals, `0.05`); separate payment sections (embed in `--note`, since per-client payment details differ).
