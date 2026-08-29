# CLAUDE.md

Guidance for Claude Code instances working in this repo.

## What this is

`flicker_trainer` — a single-file web game that trains temporal resolution
in visual perception. Digits flash on screen, some red; the player types
back the red ones in order. Correct answers speed up the flash rate,
missed streaks slow it back down. See README.md for user-facing details
and the settings panel's meaning.

## Architecture

Everything lives in `flicker_trainer.py`: a Python stdlib `http.server`
that serves one HTML page (`PAGE` string constant) containing all CSS and
JS inline. There is no build step, no template engine, no client/server
API — the server just returns the same static page on every `GET /`, and
all game logic (timing, scoring, the settings panel) runs client-side in
the embedded `<script>`. No third-party dependencies, by design; keep it
that way unless there's a real need.

Because it's one big string in a `.py` file, editing the HTML/CSS/JS means
editing a Python triple-quoted string — normal Edit-tool string matching
works fine, just be aware `%` characters aren't used for interpolation
(there's no `.format()`/f-string on `PAGE`) so `%` is safe to use literally
in CSS/JS if needed.

## Key implementation details

- **Rate is continuous**, not discrete levels. `rateHz` is a float; there's
  no "level number" concept anymore (an earlier version had one, was
  replaced when the settings panel was added).
- **Step size is diminishing and symmetric**: both the success speed-up and
  the failure slow-down move the rate by `rateStep(rate) = RATE_STEP_K /
  max(rate, 1)` (K=3). This means the absolute step shrinks as rate grows
  (+1 Hz at 3 Hz, +0.5 Hz at 6 Hz, ...), and the denominator is floored at
  1 to stop the step exploding at very low rates. If asked to retune the
  progression curve, this is the function to change.
- **On/gap timing**: the gap between digits is always 20% of the on-time
  (`gapMs = onMs * 0.2`), derived from the target Hz, not a separate
  setting.
- **Episode length is time-based, not count-based**: `lengthForTrial()`
  computes how many digits fit in `episodeSec` at the current rate, so
  trials take roughly constant wall-clock time regardless of speed.
- **Automatic progression / fallback on failure** checkboxes are read live
  (`setAutoProgress.checked` / `setFallback.checked`) at answer-submit
  time — they are not part of the "Apply & start" panel state bundle, so
  toggling them takes effect immediately without needing to restart a
  trial.
- **Answer inputs are dynamic**: the number of answer boxes is rebuilt
  (`rebuildAnswerInputs()`) whenever red-count changes via the settings
  panel, not fixed at 3.
- Answer auto-submits (`requestSubmit()`) when the last box is filled;
  backspace on an empty box hops back and clears the previous box.

## Deployment

Binds to `0.0.0.0` and reads `$PORT` (falling back to 8765 locally) —
see the `IS_LOCAL_RUN` / `BIND_HOST` logic near the top of the file. This
is deployed on Railway from this GitHub repo (`emc031/flicker_trainer`),
auto-detected as a Python app via the empty `requirements.txt`, with
`Procfile` giving the start command. If Railway ever reports "GitHub repo
not found," it's almost always the GitHub App's repo-access list at
github.com/settings/installations, not a code problem.

## Workflow notes

- No test suite. Sanity-check changes with `python3 -m py_compile
  flicker_trainer.py`, and if you spin up a background server to smoke-test
  with curl, make sure to kill it afterwards (it won't exit on its own —
  `serve_forever()` blocks) and remove the `__pycache__/` it creates.
- This project has no automated tests or CI; changes are verified by eye
  in-browser and by the user directly. Don't add a test framework,
  linter config, or build tooling unless asked.
- Commits and pushes have been happening per explicit user request each
  time ("commit this", "push it") rather than proactively — keep doing
  that rather than pushing unprompted.
