# Results

With thinking off, the local models matched the opposite-sign Amazon row, while Grok 4.7 correctly left it empty.

Scored on an M5 Max. Local times are wall-clock seconds for one request after the model was already loaded. Grok times include the network. Resident memory is the server process during the simple-case run. Grok has no local resident size.

`pass` means the bank and app ids matched the rule for that case. `fenced` means those ids were right and the reply was wrapped in a markdown fence instead of a raw JSON array. A fence is a contract miss: the reconcile prompt asks for the array alone.

## Simple cases

Four bake-off tasks, temperature 0, cap 1024 tokens. Thinking was left at each model's default.

| Model | Contract | Tip | Collisions | Refunds | Resident |
|---|---|---|---|---|---|
| Qwen2.5-Coder-32B 4-bit | pass, 4.491s | pass, 5.090s | pass, 7.529s | pass, 3.276s | 17.8 GB |
| Qwen2.5-Instruct-32B 4-bit | pass, 4.842s | pass, 4.655s | pass, 7.620s | pass, 3.276s | 17.8 GB |
| Qwen3.5-27B 4-bit | empty, 34.706s | empty, 34.312s | empty, 34.776s | empty, 33.987s | 14.9 GB |
| DeepSeek-R1-Distill-32B 4-bit | pass, fenced, 32.313s | pass, fenced, 29.874s | no JSON array, 39.579s | pass, fenced, 30.222s | 17.9 GB |
| Qwen4-35B-A3B 4-bit | pass, fenced, 6.476s | pass, fenced, 6.964s | pass, fenced, 10.528s | pass, 4.848s | 24.6 GB |
| Grok 4.7 | pass, 3.171s | pass, 5.033s | pass, 4.177s | pass, 3.352s | API |

Qwen3.5 returned no content on every task. The 1024-token cap was spent on reasoning. DeepSeek fenced three answers and produced no JSON array on the collision task. Qwen4 matched every link and fenced three of the four replies. Coder, Instruct, and Grok stayed raw JSON.

## Harder cases

Three files, same prompt, temperature 0.

- Date near-miss. Amazon one day away matches. A same-amount Hardware Store charge three days away stays empty, and so does payroll.
- Duplicates. Two identical Netflix bank rows, one Netflix app row. Exactly one bank row takes it.
- Sign flip. The bank Amazon row is −42.50 and the only Amazon app row is +42.50, so that pair stays empty. The `12/01/2026` Netflix row may match Netflix. The two Coffee Shop amounts stay unmatched.

### Thinking on

Qwen4 is the only model that was run this way on these files. `scripts/reconcile.py` defaults to 300 tokens. That call returned no content: all 300 tokens were reasoning. At 1024 the date case was still empty. The other two answered.

| Case | Cap | Result | Seconds |
|---|---|---|---|
| Date near-miss | 300 | no content | not timed |
| Date near-miss | 1024 | no content | not timed |
| Date near-miss | 2048 | pass, raw JSON, 1474 tokens | 20.0 |
| Duplicates | 1024 | pass, fenced | 8.334 |
| Sign flip | 1024 | pass, fenced | 11.138 |

With thinking on, Qwen4 left the opposite-sign Amazon pair empty. That is the sign-flip pass.

A sign-flip call with thinking on and a 2048-token cap recovered that refusal in 11.2s: the opposite-sign Amazon row stayed empty, and the reply was fenced.

### Thinking off, warmed, cap 2048

Each model received one short request first. The seconds below are the three cases after that warm-up. Qwen4 and Qwen3.5 were called with thinking disabled. Qwen2.5-Coder has no thinking switch. Grok 4.7 rejects a request that turns reasoning off, so that run used the lowest setting it accepts, `low`.

| Model | Date near-miss | Duplicates | Sign flip |
|---|---|---|---|
| Qwen4-35B-A3B 4-bit | pass, fenced, 4.3s | pass, fenced, 3.3s | fail, linked the opposite sign, 3.3s |
| Qwen2.5-Coder-32B 4-bit | pass, raw, 6.7s | pass, raw, 6.5s | fail, linked the opposite sign, 4.7s |
| Qwen3.5-27B 4-bit | pass, raw, 6.7s | pass, raw, 6.8s | fail, linked the opposite sign, 5.1s |
| Grok 4.7 | pass, raw, 5.1s | pass, raw, 10.1s | pass, raw, 9.4s |

None of these four runs hit the 2048-token cap. Completion size was about 110 to 310 tokens, and the replies stopped on their own. Qwen3.5, which had returned empty replies when thinking was on, returned raw JSON with thinking off.

An earlier Coder run at 1024 tokens, before this warm-up, had the same links: date 7.5s, duplicates 6.5s, sign flip 4.7s, all raw. An earlier Grok run at 1024 tokens and default reasoning also had the same links: date 9.5s, duplicates 11.1s, sign flip 12.6s, all raw.

Turning Qwen4 thinking off made the date case fit in a few seconds and still fenced the reply. It also caused the sign-flip miss that thinking-on had avoided. Grok is the only model here that left the opposite-sign Amazon pair empty and returned raw JSON.
