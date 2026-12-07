# iPhone shortcuts

The current check is the nine-note `capture-v3` run. Its run sheet is [iphone/RUN.md](iphone/RUN.md). That run has not been performed. Nothing in this file is an observed offline result. Cloud and extension models stay out of it.

Prompt version `capture-v3` (`prompt-v3.txt`). Input set `notes-v4.json`. The IDs are `RL-001-V4-N01`, `RL-001-V4-N02`, `RL-001-V4-N03`, `RL-001-V4-N04`, `RL-001-V4-N05`, `RL-001-V4-N06`, `RL-001-V4-N07`, `RL-001-V4-N08`, and `RL-001-V4-N09`.

## Earlier recipe: ten notes, capture-v2

Preserved below. This recipe was not run on a phone, and it is not the current check. Its prompt is `prompt-v2.txt`. Its notes are `notes-v2.json`: `RL-001-A`, `RL-001-B`, `RL-001-C`, `RL-001-AH`, `RL-001-BH`, `RL-001-CH`, `RL-001-V2-F1`, `RL-001-V2-F2`, `RL-001-V2-F3`, and `RL-001-V2-F4`.

1. On a compatible iPhone, set up the on-device model, the text of `prompt-v2.txt`, and the ten notes in `notes-v2.json` locally while connected. Keep the answer keys out of the shortcut.
2. Add **Ask for Input** (text), **Use Model** with **On-Device** selected, and **Show Result**. In the model action, supply the v2 prompt, a blank line, then `Note:` and the input variable. Start fresh for each note.
3. Turn off both Wi-Fi and cellular and keep the Mac unreachable. Run all ten notes. Save the exact raw response and fixture ID locally after each run. Record the physical device, OS, conditions, and any manual corrections or measured elapsed time.
4. When reconnected, copy the responses to a new directory under `evals/rl-001/capture/results/v2/iphone/`, with one `<fixture-id>.txt` per note. Score from the lab root:

```bash
python evals/rl-001/capture/validate.py --version 2 PATH_TO_PHONE_RUN
```

For historical v1 results, use `prompt-v1.txt`, the six notes in `notes.json`, and `--version 1`. Report phone availability, timing and offline operation only for an observed run.
