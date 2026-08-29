# flicker_trainer

A tiny single-file web game for training temporal resolution in visual
perception. Single-digit numbers flash on screen in sequence, some of them
red; you type back the red digits in the order they appeared. Get it right
and the flash rate speeds up; miss too many in a row and it backs off.

No dependencies — the whole app (server + HTML/CSS/JS) lives in one
Python standard-library script.

## Run locally

```
./run.sh
```

or directly:

```
python3 flicker_trainer.py
```

This starts a local server (default `http://127.0.0.1:8765/`) and tries to
open it in your browser automatically.

## How to play

1. Click **Start**. After a 3-2-1 countdown, a sequence of digits flashes
   on screen, some of them red.
2. Type the red digits back, in the order they appeared, into the answer
   boxes (auto-submits once the last box is filled).
3. Correct answers speed up the flash rate; missing enough times in a row
   (configurable) slows it back down. Both adjustments shrink the faster
   you go, so progress gets harder to come by at higher speeds.

## Settings panel

- **Rate (Hz)** — how many digits flash per second.
- **Episode length (s)** — target duration of a trial; the number of
  digits shown scales automatically to fill it at the current rate.
- **Red numbers** — how many digits in the sequence are red (and must be
  recalled).
- **Allowed misses** — how many wrong answers in a row before the rate
  falls back.
- **Automatic progression** — when off, correct answers no longer speed
  up the rate.
- **Fallback on failure** — when off, hitting the miss threshold no
  longer slows the rate down.

Click **Apply & start** to jump straight into a new trial with the panel's
values.

## Deployment

The server binds to `0.0.0.0` and reads its port from the `$PORT`
environment variable (falling back to `8765` for local runs), so it's
ready to deploy as-is on a platform like [Railway](https://railway.app):

1. Push this repo to GitHub.
2. In Railway: **New Project → Deploy from GitHub repo**, select this
   repo.
3. Railway's Nixpacks builder detects it as a Python app via
   `requirements.txt` (empty — no dependencies) and uses the `Procfile`'s
   `web: python3 flicker_trainer.py` as the start command. No environment
   variables need to be set.
4. Under the service's **Settings → Networking**, click **Generate
   Domain** to get a public URL.

Note: this uses Python's built-in `http.server`, which is fine for
personal use but isn't built for heavy concurrent traffic.
