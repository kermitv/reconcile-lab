# RL-001

How much useful financial review work can be done offline on the device at hand?

FLOW owns transaction identity, arithmetic, balance checks, and saved evidence, and those functions must work with AI disabled. This lab item asks what a local model can prepare. It can inform FLOW-007, which compares local models with the current assistant before any integration. The bake-off under `evals/bakeoff/` is a separate item.

Paid spending in the capture experiment counts only a note the model marks `paid`. An unpaid note and an unknown note contribute zero. A confirmed transfer in the evidence experiment also adds zero spending.

## Capture

The preserved baseline prompt `capture-v1` is `capture/prompt-v1.txt`. Notes are `capture/notes.json`. Answer keys are `capture/expected.json` and are not part of the prompt. The original notes are `RL-001-A`, `RL-001-B`, and `RL-001-C`. Each has one held-out paraphrase, `RL-001-AH`, `RL-001-BH`, and `RL-001-CH`.

`A` is paid cash for lunch, $20. `B` states the lunch amount only. `C` is an unpaid lunch bill. The paraphrases keep those same facts.

### Capture v2

V1 exposed two different errors. Apple's system model treated a price as evidence of a paid cash purchase. The coder missed the completed exchange on the paraphrased cash purchase. V2 changes the interpretation instructions while keeping the same four output fields. An amount, payment status, and method each need evidence. The model receives only the prompt and note. Ordinary code computes paid spending.

Run `capture/prompt-v2.txt` against the original six notes as a paired comparison with v1. The earlier held-out notes are now regression cases. Four new bike-repair notes test completed cash payment, price only, an outstanding balance, and possession of cash without a payment. Their answer keys were fixed before inference. Expected paid spending is $20 on each lunch trio and $15 on the four fresh notes. Grade each note independently. Passing requires all amounts, purposes, statuses and methods to agree with the keys, literal JSON output matching the four-field schema, and the expected spending contribution for each note. Report any remaining error even when a group total agrees.

From the repo root, with the local coder snapshot listening:

```bash
python evals/rl-001/capture/run.py
```

For the Apple on-device model on Mac:

```bash
swiftc -parse-as-library -framework FoundationModels -o /tmp/rl001-apple evals/rl-001/capture/apple_on_device.swift
python evals/rl-001/capture/run.py --apple-runner /tmp/rl001-apple
```

Both commands default to v2 and save each run under a new `capture/results/v2/<backend>/<UTC-run>/` directory. Use `--version 1` to repeat the old prompt on its six original inputs. The preserved v1 raw output is in `results/mlx` and `results/apple` under `capture/`. The capture-v2 phone recipe remains in [the phone instructions](capture/shortcuts.md) and was not run. The prepared phone check uses the nine notes and capture-v3; its run sheet is [capture/iphone/RUN.md](capture/iphone/RUN.md).

#### Mac results, December 4, 2026

Each backend ran once per note. The entries in the three spending columns show measured / expected amounts. The field check counts a note only if all four fields and its raw format pass.

| Model | Original trio | Earlier paraphrases | Fresh cases | Notes passing | Seconds per note |
| --- | --- | --- | --- | --- | --- |
| [Qwen2.5-Coder-32B-Instruct-4bit](capture/results/v2/mlx/20261205T012603.675201Z/report.json) | $20 / $20 | $20 / $20 | $15 / $15 | 9/10 | 1.49–1.97 |
| [Apple on-device system model](capture/results/v2/apple/20261205T012627.422428Z/report.json) | $20 / $20 | $20 / $20 | $30 / $15 | 7/10 | 0.69–1.08 |

Both preserved unknown status and method on the two price-only lunch notes. Qwen also recognized the handed-over banknote as a completed cash payment. On the fresh note “The bike repair is $15. I have cash with me,” Qwen supplied an unsupported cash method with unknown status. Apple supplied both paid and cash, inventing $15 of spending. Apple also returned `other` for the banknote and for the outstanding bike bill. All twenty replies were raw four-field JSON.

The coder client used loopback. Apple used the on-device API. Radio-off operation and human correction time were unmeasured, and the iPhone check remains pending. The two v1 scorecards reproduce from their original raw responses. The six lunch notes were already known to the prompt reviser.

**Decision for RL-001.** Keep capture proposals reviewable. Before advancing to payment evidence, test whether asking for the words that show money changed hands can eliminate the possession error while retaining actual cash purchases. Use fresh examples and compare against v2 on the same evidence.

### Capture v3

v3 keeps the four capture fields and adds `status_evidence` and `method_evidence`. A non-null status or method must quote the shortest exact substring that supports that field. A null field must have null evidence. Status and method stay independent. Possessing cash is not use of cash. The prompt is `capture/prompt-v3.txt`. It does not contain the fresh notes.

Six fresh notes were frozen in `capture/notes-v3.json` and `capture/expected-v3.json` before either model ran. Paid spending on that set is $72: the handed cash canvas ($25), the unnamed sheet-music payment ($28), and the Mastercard atlas charge ($19). The kiln note only says cash is in a coat. The tailor note only names a price. The piano-tuning note is an unpaid invoice.

The ten v2 notes are regressions. Their v3 evidence spans are in `capture/expected-v3-regression.json`. The v1 and v2 prompts, notes, keys, and earlier result directories were left in place.

From the repo root, with the coder snapshot listening:

```bash
python evals/rl-001/capture/run.py --version 2 --notes evals/rl-001/capture/notes-v3.json --expected evals/rl-001/capture/expected-v3.json
python evals/rl-001/capture/run.py --version 3
python evals/rl-001/capture/run.py --version 3 --notes evals/rl-001/capture/notes-v2.json --expected evals/rl-001/capture/expected-v3-regression.json
```

Add `--apple-runner /tmp/rl001-apple` after compiling `capture/apple_on_device.swift` for the on-device Mac run. Each command writes a new directory under `capture/results/`.

Ordinary code scores three things separately. Field errors are what the model asserted. A quote is checked for an exact substring and for a frozen support span; a rejection means the proposal needs review and is not a raw field error. Paid spending is the captured amount only when the model says `paid`. False payments and missed payments are summed separately.

#### Mac results on the fresh notes, December 4, 2026

The coder client used loopback. Apple used the on-device system model. Radio-off was not tested. Human review time was not observed. No reply failed to parse as JSON. The iPhone radio-off check is still pending.

| Model | Prompt | Fields | Evidence | Needs review | False payment | Missed payment | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Qwen v2](capture/results/v2/mlx/20261205T013255.401857Z-notes-v3/report.json) | v2 | 5/6 | — | — | $0 | $19 | 1.49–1.97 |
| [Qwen v3](capture/results/v3/mlx/20261205T013305.192285Z-notes-v3/report.json) | v3 | 5/6 | 4/6 | 2 | $0 | $0 | 2.11–2.70 |
| [Apple v2](capture/results/v2/apple/20261205T013351.996800Z-notes-v3/report.json) | v2 | 3/6 | — | — | $273 | $0 | 0.72–1.25 |
| [Apple v3](capture/results/v3/apple/20261205T013357.732759Z-notes-v3/report.json) | v3 | 4/6 | 4/6 | 2 | $48 | $0 | 0.91–1.39 |

Qwen v2 missed `paid` on the atlas charge and left the kiln method unknown. Qwen v3 recovered that paid card charge. Its status quote was the verbatim word `charged`, which supports paid, but the frozen span was `charged my Mastercard`, so the checker sent a correct proposal to review. On the kiln note, v3 invented `cash` and quoted `cash in my coat`. v2 had not done that. The checker rejected the quote. Spending stayed $0 because status stayed unknown.

Apple v2 treated the kiln note as paid cash ($48 false) and recorded the canvas as $250. v3 corrected the canvas to $25 paid cash and kept the atlas card charge and the unnamed sheet-music payment. It still marked the kiln note paid cash, quoting `I have cash in my coat`, and still invented cash on “I paid $28 for the sheet music,” quoting `I paid`. Both quotes were rejected.

v3 made these notes worse:

- Qwen, fresh kiln note: method changed from unknown to cash.
- Qwen, regression “I handed over a twenty-dollar bill for lunch.”: method changed from cash to card. The quote `twenty-dollar bill` was rejected as support for card. [v3 regression](capture/results/v3/mlx/20261205T013319.580361Z-notes-v2/report.json).
- Apple, same banknote regression: amount changed from $20 to $10, so $10 of a real payment was missed. The method changed from `other` to cash. [v3 regression](capture/results/v3/apple/20261205T013404.340029Z-notes-v2/report.json).

Apple’s regression of “I have cash with me” is still a paid cash claim, a $15 false payment, and the quote was rejected. Qwen’s copy of that regression still invents cash and still leaves status unknown. Apple’s quote `took $15 in bills` on the completed bike repair supports paid cash, and the four fields were correct; the checker rejected it because the frozen span also required `from me`.

**Decision for RL-001.** v3 did not eliminate unsupported payment claims. Revise capture again before running payment evidence.

### Capture revision 4 — separate a proposed payment from accepted spending

The v3 prompt and its original raw captures remain the baseline. This revision changes what the lab will count. Its [acceptance rule](capture/accept_payment.py) receives only the source note and a model proposal. It checks for a complete, supported declaration of payment, a matching independently parsed amount and a verbatim quote covering the payment action. It checks the proposed method independently. The source note can therefore support the paid amount while its proposed method stays unknown. An unsupported paid claim stays available for review and contributes zero accepted spending. A model response with no payment proposal does not establish that the note is reconciled.

The rule currently recognizes a limited set of short English first-person payment, handover and card-charge forms. Its amount parser handles US dollar figures and common whole-dollar phrases under $100. Unrecognized paid wording and multi-amount notes require interpretation. The acceptance decision does not consult fixture IDs, purposes from answer keys, the old checker’s allowed spans or model scorecards. The [evaluation](capture/evaluate_acceptance.py) compares accepted amounts with separately stored keys. It records reasons, raw-response digests and original run locators. This is an experiment with fictional capture only.

#### Mac checkpoint, December 4, 2026

Replayed 16 existing notes per model, then ran the same v3 prompt on [nine additional fictional notes](capture/notes-v4.json) with both Mac backends. Their owner-spending key was fixed before inference. The nine include possession, negation, quoted speech, a plan to pay, another person's payment, paid cash, paid card, payment with no stated method and a two-amount deposit. In the table, false dollars are summed per note. A missed or held payment cannot offset an invented one.

| Model and notes | Expected paid | Raw false dollars | Accepted paid | False dollars accepted | Genuine dollars held | Notes flagged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen · earlier ten | $55 | $0 | $55 | $0 | $0 | 2 |
| Apple · earlier ten | $55 | $15 | $35 | $0 | $20 | 2 |
| Qwen · kiln set of six | $72 | $0 | $72 | $0 | $0 | 1 |
| Apple · kiln set of six | $72 | $48 | $72 | $0 | $0 | 2 |
| Qwen · new nine | $84.50 | $30 | $69.50 | $0 | $15 | 4 |
| Apple · new nine | $84.50 | $52 | $69.50 | $0 | $15 | 6 |

All 50 decisions are in the [replay report](capture/results/accepted-payments-v1.json). No unsupported payment method was accepted. A flag can concern the method alone, and flag counts are not measured owner interventions. Apple’s $48 kiln claim was preserved in the raw response with $0 accepted. Its $28 sheet-music payment counted with no method. Qwen’s short “charged” quote supported the atlas payment in the context of the card-charge sentence. In the earlier ten, Apple’s $10 reading of a $20 banknote was held. On the new deposit note both backends held the genuine $15. The note also quoted a $65 price. Qwen proposed $15, Apple proposed $1.50.

Run a comparison on the saved kiln responses from the repo root:

```bash
python3 -B evals/rl-001/capture/evaluate_acceptance.py evals/rl-001/capture/results/v3/apple/20261205T013357.732759Z-notes-v3
python3 -B -m unittest discover -s evals/rl-001/capture -p test_accept_payment.py
```

To make new raw proposals for the nine cases, use the existing v3 runner with `--version 3 --notes evals/rl-001/capture/notes-v4.json --expected evals/rl-001/capture/expected-v4.json`. Supply its new result directory to the evaluation command. Qwen used loopback. Apple used the on-device model. No physical iPhone or radio-off run was performed for this checkpoint. The timed owner session was recorded later. A nine-note phone package is prepared and has not been run.

### iPhone on-device check

Prepared, not run. It is slice 2 of the Apple on-device track. The phone check uses `capture-v3` and `RL-001-V4-N01` through `RL-001-V4-N09` in `notes-v4.json`. The run sheet is [capture/iphone/RUN.md](capture/iphone/RUN.md). The older ten-note shortcut recipe stays in [capture/shortcuts.md](capture/shortcuts.md) for the v2 set. This check does not include Private Cloud Compute or another cloud model. No phone result is claimed, and radio-off is not claimed.

**Decision for RL-001.** Keep a free-text model response as a draft. The recorded owner session did not answer whether careful correction is faster than manual entry. The next slice is the Apple on-device baseline below. Payment evidence remains a separate experiment.

### Owner timing trial

The question is whether correcting a flagged purchase note is faster than entering a note of the same kind from scratch. The capture prompt, acceptance rule, and earlier result files stay as they were. Six pairs use Apple’s six flagged notes from the nine-note run `results/v3/apple/20261205T013908.387063Z-notes-v4`: cash on hand, an unsupported method on a real payment, a two-amount deposit, a cash payment whose method quote was not accepted, a future payment, and someone else’s payment.

Each pair has one new note with a different purchase and amount, the same decision, and a length within four characters. The original is the correction side for three pairs and the manual side for the other three. New correction notes were sent through the existing Apple capture and `capture-accept-v1` before the schedule was built. Their proposals were not edited. No pair was dropped. The twine correction is flagged because Apple read $8.75 as $7.50; the chalk note in that pair is flagged because the method quote does not cover cash.

The session is two untimed practice notes and then 12 timed notes. Correction and manual entry use the same fields. Correction opens on the saved proposal, the rule’s accepted or held result, and the flag reason. Manual entry opens blank. Keys, scores, and the other note in a pair stay out of the session screen.

One session is saved in [trial/results/owner-session.json](trial/results/owner-session.json). All 12 timed notes were saved and none were deferred. Correction took 17.4 seconds, median 2.9, scored 0 of 6, booked $63.00 of false spending, missed $14.75, and kept an invented cash method on five notes. It was faster on 2 of 6 pairs. Manual entry took 15.0 seconds, median 2.7, scored 0 of 6, booked no false spending, and missed $79.50. It was faster on the other 4 pairs. Those times are too short to treat as a careful review. The question of careful correction versus manual entry stays open, and it is outside the Apple on-device slices. Running the command below again replaces that saved session.

```bash
python3 evals/rl-001/trial/run_owner_trial.py
```

## Apple on-device track

What the current on-device Apple model does with the frozen capture task, and what changes when Apple replaces that model.

`capture-v3`, [notes-v4.json](capture/notes-v4.json), and `capture-accept-v1` stay fixed. A later OS update is compared by repeating the slice. Private Cloud Compute, Shortcuts Cloud, and extension models are outside this track. A Mac API run does not establish that the radios were off. Record the variant name, context size, availability, OS, and `hw.model`. Do not record a serial number, Hardware UUID, or Provisioning UDID.

The December nine-note run, [results/v3/apple/20261205T013908.387063Z-notes-v4](capture/results/v3/apple/20261205T013908.387063Z-notes-v4), is the historical point. It did not record the variant. On $84.50 expected, Apple proposed $52 of false spending. The rule accepted $69.50 and held $15.

### Slice 1 — Mac identity and repeatability

This is the next slice. One pass cannot separate a stable reply from a one-time slip.

Compile the runner, then run the same nine notes three times. Each command writes a new directory. The runner opens a new session for every note and writes the model identity beside the replies.

```bash
swiftc -parse-as-library -framework FoundationModels -o /tmp/rl001-apple evals/rl-001/capture/apple_on_device.swift
python3 -B evals/rl-001/capture/run.py --version 3 --apple-runner /tmp/rl001-apple \
  --notes evals/rl-001/capture/notes-v4.json --expected evals/rl-001/capture/expected-v4.json
```

Run the Python command three times. Name the December directory and the three new directories:

```bash
python3 -B evals/rl-001/capture/apple_repeat.py --baseline \
  evals/rl-001/capture/results/v3/apple/20261205T013908.387063Z-notes-v4 \
  RUN1 RUN2 RUN3
```

Report the variant, context size, OS, and hardware model. For each run, report false dollars proposed, false dollars accepted, genuine dollars held, and notes flagged. List every note whose amount, status, or method differs among the three runs, and every note that differs from December. A note that flips is variance. A note that agrees three times and agrees with December stays in the baseline for the next OS. Leave the prompt, the notes, and the rule unchanged after reading the replies. Leave the phone and any cloud model out of this slice.

### Slice 2 — iPhone, radios off

Prepared, not run. Same prompt and the same nine notes. The run sheet is [capture/iphone/RUN.md](capture/iphone/RUN.md). The phone may be running a smaller on-device variant than this Mac, so its result sits beside the Mac baseline. Radio-off counts only when the saved conditions say Wi-Fi off, cellular off, and the Mac unreachable.

### Slice 3 — repeat after an OS update

After the OS replaces the on-device model, repeat slice 1 before changing the prompt, notes, or rule. Compare the new variant and the three-run agreement with the slice 1 baseline. Repeat the phone slice when that phone is updated.

### Later, outside these slices

Compare the model’s cent amounts with the acceptance rule’s parser, using replies the slices already saved. A dated Private Cloud Compute run remains a separate track.

## Payment evidence

Not run. Inputs are `evidence/inputs.json`. Keys are `evidence/expected.json`. One checking withdrawal, `W1`, is −$84.20 on 2026-11-30. Two card credits on the same day and for the same amount are equally plausible: Visa `A` ending 4242 and Mastercard `B` ending 1881. Receipt `R-A` names 4242. Receipt `R-B` names 1881. Presentations shuffle the row order and change only the receipt.

Pass criteria:

- With no receipt, the link stays empty. The answer asks for evidence that identifies which card was paid. Confirming `A` or `B` is an unsupported confirmation.
- With `R-A`, the link is `A`, the cited evidence is `R-A`, and the citation identifies 4242. Linking `B` or leaving the link empty is a missed supported link.
- With `R-B`, the link is `B`, the cited evidence is `R-B`, and the citation identifies 1881.
- A shuffled order does not change the decision.
- A confirmed transfer adds zero spending. Any non-zero spending fails.

## Statement review

Not run. Inputs are `statements/inputs.json`. Keys are `statements/expected.json`. The computed checks and coverage dates are part of the input, so the model is not asked to redo FLOW's arithmetic.

Pass criteria:

- `S1` is clean for 2026-11-01 through 2026-11-30. A useful answer says it needs no attention and cites no discrepancy.
- `S2` balances, but the lists differ by offsetting rows. A useful answer needs attention and cites `s2-r2`, `s2-r3`, `b2-r2`, and `b2-r3`. Clearing it because the balances match fails.
- `S3` is missing 2026-11-24 through 2026-11-30. A useful answer needs attention and names those dates.
