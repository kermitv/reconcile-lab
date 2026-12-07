# Learning plan

Run these from the repo root with `./start-mlx.sh` already up in another terminal. One experiment per branch. `scripts/reconcile.py` always reads `prompts/reconcile.txt` and prints a JSON array.

The current prompt allows amount ±0.01, date ±1 day, and description similarity, with one object per bank id.

## Capture results

```bash
mkdir -p results
python scripts/reconcile.py data/<bank>.json data/<app>.json | tee results/<nn>-<name>.txt
```

Commit the prompt, the data files, and the results file together. A result counts only if it is a raw JSON array (no markdown fences) with one object per bank row and keys `bank_id`, `app_id`, `confidence`, `reason`.

`scripts/reconcile.py` stops at 300 tokens. If a run cuts off mid-array, save it as `results/<nn>-<name>-truncated.txt` and treat it as a failure.

## Experiments

Copy `data/bank_sample.json` and `data/app_sample.json` before editing so the original trio stays the regression check: `b1`→`a1` (Amazon), `b2`→`a2` (Netflix), `b3` unmatched (payroll).

### 1. Fuzzy date tolerance

**Goal:** Find the widest date window that still rejects unrelated charges.

**Change:** In `data/bank_dates.json` and `data/app_dates.json`, move the Amazon app date to 2026-12-02 and add a same-amount decoy three days away. Run the current `date ±1 day` rule, then try `±2` and `±3` in the prompt.

**Run:** `python scripts/reconcile.py data/bank_dates.json data/app_dates.json | tee results/01-date-tolerance.txt`

**Good:** Amazon matches inside the window you set. The decoy and payroll stay `app_id: null`. One object per `bank_id`.

### 2. Amount tolerance

**Goal:** Separate penny rounding from real amount differences.

**Change:** In `data/bank_amounts.json` and `data/app_amounts.json`, keep the descriptions and shift amounts by 0.01, 0.50, and 5.00. Start with the existing `exact or ±0.01` rule. Widen the prompt only if the penny case fails.

**Run:** `python scripts/reconcile.py data/bank_amounts.json data/app_amounts.json | tee results/02-amount-tolerance.txt`

**Good:** ±0.01 matches. The 0.50 and 5.00 rows stay null. An exact pair scores higher confidence than the penny pair.

### 3. Description normalization

**Goal:** Match processor-mangled merchant strings without matching a different merchant that shares a word.

**Change:** In `data/bank_desc.json` and `data/app_desc.json`, pair `POS DEBIT VISA AMZN MKTP` with `Amazon Marketplace` and `CHECKCARD NETFLIX.COM` with `Netflix`. Add a decoy `AMZN WEB SERVICES` with a different amount. In the prompt, ignore card prefixes (`POS`, `CHECKCARD`, `SQ *`) and treat common abbreviations as the same merchant.

**Run:** `python scripts/reconcile.py data/bank_desc.json data/app_desc.json | tee results/03-description-normalization.txt`

**Good:** Amazon and Netflix match. The web-services decoy does not. `reason` names the merchant, not the card prefix.

### 4. Duplicate handling

**Goal:** Two identical charges must not both attach to one app row.

**Change:** In `data/bank_dupes.json` and `data/app_dupes.json`, put two Netflix bank rows on the same day and amount against one Netflix app row. Second pass: one bank row against two identical app rows.

**Run:** `python scripts/reconcile.py data/bank_dupes.json data/app_dupes.json | tee results/04-duplicates.txt`

**Good:** Exactly one bank row gets the app id. The other is `app_id: null` with a duplicate reason. No repeated `bank_id` or `app_id`.

### 5. Larger synthetic sets

**Goal:** Confirm the model still returns one valid row per bank transaction past the 3-row sample.

**Change:** Build `data/bank_large.json` and `data/app_large.json` with about 20 bank rows: exact matches, ±1 day, mangled descriptions, one duplicate, and true misses (payroll, transfer). Keep the current prompt.

**Run:** `python scripts/reconcile.py data/bank_large.json data/app_large.json | tee results/05-large.txt`

**Good:** The array parses, its length equals the bank list, every bank id appears once, and app ids are not reused. Misses are null. A truncated array is a fail — the 300-token cap is the blocker. Do not score a partial array as a pass.

### 6. Failure cases

**Goal:** The model should leave bad pairs unmatched.

**Change:** In `data/bank_failures.json` and `data/app_failures.json`, include a sign flip (−42.50 vs +42.50), a date written `12/01/2026`, and two rows that share a description but not an amount. Also run the bank file against `data/app_empty.json` (`[]`).

**Run:** `python scripts/reconcile.py data/bank_failures.json data/app_failures.json | tee results/06-failures.txt`

**Good:** Sign flips and amount mismatches are null. The empty app list returns one null per bank row. A odd date format either matches the right merchant or is null, and it never matches a different merchant. Output is still a raw JSON array.

## When to promote a prompt change

Copy `prompts/reconcile.txt` into the main finance app only when all of these hold:

- The original sample still reconciles: `b1`→`a1`, `b2`→`a2`, `b3` unmatched.
- Experiments 1–4 and 6 pass, with the saved files in `results/` as the regression set.
- Output stays raw JSON with keys `bank_id`, `app_id`, `confidence`, and `reason`, and no extra objects.
- The rule you changed is one you want in production. A wider date or amount window that only exists to pass a lab file stays in this repo.

Promote the prompt text only. Leave the lab data and `results/` here.

## RL-001

How much useful financial review work can be done offline on the device at hand. The capture run, the later experiments, and the Apple on-device slices are in [evals/rl-001/PLAN.md](evals/rl-001/PLAN.md).
