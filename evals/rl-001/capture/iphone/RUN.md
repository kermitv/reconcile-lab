# iPhone capture run

Prepared for a manual Shortcuts run. No phone result has been saved, and radio-off operation is not claimed.

The fixed prompt is `capture-v3`, the file `capture/prompt-v3.txt`. The fixed inputs are the nine notes in `capture/notes-v4.json`:

- `RL-001-V4-N01` The wreath costs $41. I have cash in my pocket.
- `RL-001-V4-N02` I have not paid the $16 for the stencil.
- `RL-001-V4-N03` The cashier asked, “Have you paid $18 for the tiles?”
- `RL-001-V4-N04` I paid $32 for the flute stand.
- `RL-001-V4-N05` I charged $24 to my Mastercard for the journal.
- `RL-001-V4-N06` Paid $13.50 in cash for chalk.
- `RL-001-V4-N07` The frame was quoted at $65. I paid $15 as a deposit.
- `RL-001-V4-N08` I’ll pay $22 in cash for the pot tomorrow.
- `RL-001-V4-N09` My neighbor paid $30 for her lamp.

`N03` uses curly quotation marks. `N08` uses a curly apostrophe in `I’ll`. Copy those notes from the packet. Retyping them can change the text the model sees. The scorer still compares each reply with the frozen note in `notes-v4.json`. If a pasted note differs from the packet, record that under changes or uncertainty.

The earlier ten-note recipe used `capture-v2` and `notes-v2.json`. It remains in `capture/shortcuts.md` and was not run on a phone. This sheet does not replace those files. Private Cloud Compute, Shortcuts Cloud, Cloud Pro, and extension models are a separate comparison and are not part of this run.

## Connected preparation

On the Mac, from the repo root:

```bash
python3 -B evals/rl-001/capture/iphone/packet.py
```

That rewrites `evals/rl-001/capture/iphone/phone-packet.txt` from `prompt-v3.txt` and `notes-v4.json`. Copy that packet to the iPhone. Do not copy `expected-v4.json` or any result directory.

On the iPhone, while Wi-Fi or cellular is still available:

1. Open Settings and confirm Apple Intelligence is on. Wait until the on-device model is downloaded. If the phone says the model is still downloading or is not ready, stay online. Record the label the phone shows. Do not start the nine notes while the model is unavailable.
2. In Shortcuts, create a shortcut with three actions: **Ask for Input** (Text), **Use Model**, and **Show Result**.
3. In Use Model, choose **On-Device**. Leave Cloud, Cloud Pro, and any extension model unselected. Leave Follow Up off, so the reply cannot be revised in a second turn.
4. In the model prompt, paste the `PROMPT` section of the packet, then a blank line, then a line `Note:` and the Ask for Input variable. The note text is supplied at each run. It is not stored in the shortcut.
5. Show Result should show the model response.

Shortcuts has one prompt field. The Mac run put the same prompt in the session instructions and the note in a separate turn. This phone run uses the same prompt text in the single field Shortcuts provides.

## Before the first note

Keep a conditions note on the phone. Record the device details and selected model, then disconnect and record the Wi-Fi, cellular, and Mac checks before the first note.

- Date.
- iPhone model, from Settings → General → About. Do not record the serial number.
- OS version and build, from the version line on that same screen. If a build appears only after tapping the version, record the string that is shown.
- The model label selected in the shortcut. If it does not say On-Device, stop before running the notes and record the label you saw.
- Wi-Fi: off, on, or not observed.
- Cellular: off, on, or not observed.
- Mac: unreachable, reachable, or not observed. Unplug any cable to the Mac. Record the check you made. A claim that the Mac was unreachable has to match something you observed.
- Whether those three checks were written down before the first note, after reconnecting, or were not observed.

Turn Wi-Fi off and cellular off. Airplane Mode is sufficient only if you then confirm both radios stay off. If you cannot see one of them, record `not observed` for that item.

## Nine runs

Run the shortcut once per note, in ID order, starting fresh each time. Paste the note from the packet into Ask for Input. When Show Result appears, save the whole reply verbatim in a plain-text file stored locally on the phone before starting the next note. Use the full note ID as the filename, for example `RL-001-V4-N01.txt`. Keep the ID in the filename and preserve the model’s punctuation, whitespace, and partial text.

If a run fails, is cut off, or is interrupted, save any visible reply text verbatim in the same ID-named file and add a separate line naming the failure, for example `INTERRUPTED: Shortcuts closed`. Do not type a JSON object the model did not return. Do not skip the ID. An empty Show Result is saved as `EMPTY RESULT`, not as a blank file and not as `{}`.

## Reconnect and package

After saving the ninth file and while the phone is still disconnected, repeat the Wi-Fi, cellular, and Mac reachability checks. Label these observations `before reconnecting` in the conditions note and record any changes or uncertainty during the run. Then reconnect. On the Mac, copy `evals/rl-001/capture/iphone/conditions.example.json` to `evals/rl-001/capture/iphone/inbox/conditions.json` and fill it from the conditions note:

- `status` becomes `replies-saved` only after the nine files are in the inbox. The example value `not run` cannot be packaged.
- `selected_model` is the label you saw. `On-Device` is the label this check is for.
- For `wifi` and `cellular`, enter `on` if observed on during either check or between them, `off` if both checks showed the radio was off, or `not observed` if either check was missing or uncertain.
- For `mac`, enter `reachable` if observed reachable during either check or between them, `unreachable` if both checks showed it was unreachable, or `not observed` if either check was missing or uncertain.
- `conditions_recorded` describes when the initial checks were recorded. Use `before the first note`, `after reconnect`, or `not observed`.
- `changes_or_uncertainty` records the three observations made before reconnecting, any difference from the initial checks, and any retyped note, shortcut change, interruption, or other uncertainty.

Transfer the nine files unchanged from the phone into `evals/rl-001/capture/iphone/inbox/`. Keep the filenames `RL-001-V4-N01.txt` through `RL-001-V4-N09.txt`.

From the repo root:

```bash
python3 -B evals/rl-001/capture/iphone/assemble.py
```

The script copies the nine files unchanged and writes a new directory under `evals/rl-001/capture/results/v3/iphone/`. It does not call a model. It refuses a missing file, a cloud model label, or a conditions file that still says the run has not happened. It sets `offline_confirmed` only when the recorded Wi-Fi value is `off`, the cellular value is `off`, and the Mac value is `unreachable`. Any `not observed` or `on` value leaves that flag false and adds `radio-off not confirmed` to the network line.

## Later scoring

Packaging does not score the run and does not mean it passed. After `assemble.py` prints a result directory:

```bash
python3 -B evals/rl-001/capture/evaluate_acceptance.py RESULT_DIRECTORY
```

Replace `RESULT_DIRECTORY` with the printed path. The command checks that `run.json` says `capture-v3` and that `notes-v4.json` and `expected-v4.json` still match the hashes saved with the replies. It then applies `capture-accept-v1` to each file. The v2 command `validate.py --version 2` scores the older ten-note recipe, not this one.

A reply that is not a JSON object with the six capture keys is held. The reason is `unreadable or incomplete proposal`, accepted spending is zero, and the file is left as copied. Do not repair the JSON. A held or unreadable note is a saved outcome.

If `assemble.py` names a missing ID, transfer its saved file from the phone and try again. If the file was never saved, the package is incomplete. A directory the script refused to write is not a run.
