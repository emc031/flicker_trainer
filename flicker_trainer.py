#!/usr/bin/env python3
"""
flicker_trainer.py

A tiny local web app that trains temporal resolution in visual perception.

A sequence of single-digit numbers flashes on screen. Some of them are red.
After the sequence, you type in the red digits in the order they appeared.
Get it right -> the flashes speed up. Miss enough times in a row -> it
slows back down. Rate, episode length, red-digit count, and allowed misses
are all adjustable from the settings panel.

Run locally:
    python3 flicker_trainer.py

Then open the printed URL (it should also open automatically).
No third-party dependencies -- just the Python standard library.

Deployment (e.g. Railway): the server binds to 0.0.0.0 and reads the
port from the $PORT environment variable if it's set, falling back to
8765 for local runs.
"""

import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BIND_HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 8765))
IS_LOCAL_RUN = "PORT" not in os.environ

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>flicker_trainer</title>
<style>
  :root { color-scheme: dark; }
  *, *::before, *::after { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; min-height: 100%;
    background: #0b0b0d; color: #e8e8ea;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    overflow-x: hidden;
  }
  #app {
    min-height: 100vh; display: flex; flex-direction: row; flex-wrap: wrap;
    align-items: center; justify-content: center; gap: 3rem;
    padding: 2rem 1rem; user-select: none;
  }
  .main {
    display: flex; flex-direction: column;
    align-items: center; justify-content: center; text-align: center;
    width: 100%; max-width: 420px;
  }
  #settings-panel {
    display: flex; flex-direction: column; gap: 1rem;
    width: 220px; padding: 1.5rem; text-align: left;
    background: #141417; border: 1px solid #232327; border-radius: 16px;
  }
  @media (max-width: 700px) {
    #app { flex-direction: column; gap: 2rem; padding: 1.5rem 1rem 3rem; }
    #settings-panel { width: 100%; max-width: 420px; }
    footer { position: static; margin-top: 0.5rem; }
  }
  #settings-panel h2 {
    margin: 0 0 0.25rem 0; font-size: 0.95rem; color: #e8e8ea;
    text-transform: uppercase; letter-spacing: 0.06em;
  }
  #settings-panel label {
    display: flex; flex-direction: column; gap: 0.35rem;
    font-size: 0.8rem; color: #8a8a92;
  }
  #settings-panel input {
    background: #0b0b0d; border: 1px solid #333; color: #e8e8ea;
    border-radius: 6px; padding: 0.45rem 0.5rem; font-size: 1rem;
  }
  #settings-panel input:focus { outline: 2px solid #2563eb; }
  #settings-panel button { margin-top: 0.25rem; }
  #settings-panel .checkbox-row {
    flex-direction: row; align-items: center; gap: 0.5rem;
    font-size: 0.85rem; color: #c9c9ce;
  }
  #settings-panel input[type="checkbox"] {
    width: 1rem; height: 1rem; padding: 0; background: none;
    border: none; accent-color: #2563eb;
  }
  h1 { font-size: 1.1rem; letter-spacing: 0.08em; text-transform: uppercase;
       color: #8a8a92; font-weight: 600; margin: 0 0 0.25rem 0; }
  #stats { color: #8a8a92; font-size: 0.9rem; margin-bottom: 2rem; }
  #stats b { color: #e8e8ea; }
  #stage {
    width: min(320px, 80vw); height: min(320px, 80vw); display: flex;
    align-items: center; justify-content: center; border-radius: 16px;
    background: #141417; border: 1px solid #232327;
    font-size: clamp(4rem, 22vw, 9rem); font-weight: 700;
    font-variant-numeric: tabular-nums;
  }
  .digit-red { color: #ff3b3b; }
  .digit-white { color: #e8e8ea; }
  .fixation { color: #45454d; font-size: 3rem; }
  .countdown-ring {
    width: min(200px, 50vw); height: min(200px, 50vw); border-radius: 50%;
    border: 4px dashed #f5a623; display: flex;
    align-items: center; justify-content: center;
  }
  .countdown-num {
    color: #f5a623; font-size: clamp(3rem, 14vw, 5.5rem); font-weight: 800;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  }
  #status { margin-top: 1.5rem; min-height: 1.4rem; font-size: 1rem; }
  .ok { color: #3ddc84; }
  .bad { color: #ff5c5c; }
  #controls { margin-top: 1.5rem; }
  button {
    background: #2563eb; color: white; border: none; border-radius: 8px;
    padding: 0.7rem 1.6rem; font-size: 1rem; cursor: pointer;
  }
  button:hover { background: #1d4ed8; }
  button:disabled { background: #333; cursor: default; }
  #answer-form { display: none; margin-top: 1.5rem; flex-direction: column; align-items: center; gap: 0.8rem; }
  #answer-form.visible { display: flex; }
  #inputs { display: flex; flex-wrap: wrap; justify-content: center; gap: 0.6rem; }
  #inputs input {
    width: 3rem; height: 3.4rem; font-size: 1.8rem; text-align: center;
    border-radius: 8px; border: 1px solid #333; background: #141417; color: #e8e8ea;
  }
  #inputs input:focus { outline: 2px solid #2563eb; }
  footer { position: fixed; bottom: 1rem; color: #55555c; font-size: 0.75rem; }
</style>
</head>
<body>
<div id="app">
  <div class="main">
    <h1>flicker_trainer</h1>
    <div id="stats">
      <b id="hz-val">3.0</b> Hz &nbsp;·&nbsp;
      Episode <b id="episode-val">10</b>s &nbsp;·&nbsp;
      Red <b id="red-val">3</b> &nbsp;·&nbsp;
      Miss streak <b id="fail-val">0</b>/<b id="miss-max-val">5</b> &nbsp;·&nbsp;
      Best <b id="best-val">3.0</b> Hz
    </div>
    <div id="stage"><span class="fixation">+</span></div>
    <div id="status">&nbsp;</div>

    <div id="controls">
      <button id="start-btn">Start</button>
    </div>

    <form id="answer-form">
      <div>Which <span id="answer-count">3</span> digits were red, in order?</div>
      <div id="inputs"></div>
      <button type="submit">Submit</button>
    </form>
  </div>

  <aside id="settings-panel">
    <h2>Settings</h2>
    <label>Rate (Hz)
      <input type="number" id="set-hz" min="0.2" max="30" step="0.1" value="3">
    </label>
    <label>Episode length (s)
      <input type="number" id="set-episode" min="1" max="60" step="0.5" value="10">
    </label>
    <label>Red numbers
      <input type="number" id="set-red" min="1" max="10" step="1" value="3">
    </label>
    <label>Allowed misses
      <input type="number" id="set-misses" min="1" max="10" step="1" value="5">
    </label>
    <label class="checkbox-row">
      <input type="checkbox" id="set-auto-progress" checked>
      Automatic progression
    </label>
    <label class="checkbox-row">
      <input type="checkbox" id="set-fallback" checked>
      Fallback on failure
    </label>
    <button id="panel-start-btn" type="button">Apply &amp; start</button>
  </aside>

  <footer>flicker_trainer</footer>
</div>

<script>
(function () {
  const stage = document.getElementById('stage');
  const startBtn = document.getElementById('start-btn');
  const answerForm = document.getElementById('answer-form');
  const statusEl = document.getElementById('status');
  const hzVal = document.getElementById('hz-val');
  const episodeVal = document.getElementById('episode-val');
  const redVal = document.getElementById('red-val');
  const failVal = document.getElementById('fail-val');
  const missMaxVal = document.getElementById('miss-max-val');
  const bestVal = document.getElementById('best-val');
  const inputsContainer = document.getElementById('inputs');
  const answerCountEl = document.getElementById('answer-count');

  const setHz = document.getElementById('set-hz');
  const setEpisode = document.getElementById('set-episode');
  const setRed = document.getElementById('set-red');
  const setMisses = document.getElementById('set-misses');
  const setAutoProgress = document.getElementById('set-auto-progress');
  const setFallback = document.getElementById('set-fallback');
  const panelStartBtn = document.getElementById('panel-start-btn');

  const MIN_HZ = 0.2;
  const MAX_HZ = 30;
  const RATE_STEP_K = 3; // step size = K / rate, so both directions shrink as rate grows

  function rateStep(rate) {
    return RATE_STEP_K / Math.max(rate, 1);
  }

  let rateHz = 3;
  let episodeSec = 10;
  let redCount = 3;
  let allowedMisses = 5;
  let fails = 0;
  let best = rateHz;
  let currentAnswer = [];
  let inputs = [];

  // Given a target rate, split each digit's period into an on-time and a
  // gap that's always 20% of the on-time.
  function timingForHz(hz) {
    const period = 1000 / hz;
    const onMs = Math.max(10, Math.round(period / 1.2));
    const gapMs = Math.max(2, Math.round(period - onMs));
    return { onMs, gapMs };
  }

  // Pick a sequence length so the trial lasts ~episodeSec regardless of rate.
  function lengthForTrial(hz, seconds, red) {
    const period = 1000 / hz;
    const n = Math.round((seconds * 1000) / period);
    return Math.max(red + 2, n);
  }

  function rebuildAnswerInputs() {
    inputsContainer.innerHTML = '';
    inputs = [];
    for (let i = 0; i < redCount; i++) {
      const inp = document.createElement('input');
      inp.type = 'text';
      inp.inputMode = 'numeric';
      inp.pattern = '[0-9]';
      inp.maxLength = 1;
      inp.autocomplete = 'off';
      inp.id = 'in' + i;
      inputsContainer.appendChild(inp);
      inputs.push(inp);
    }
    answerCountEl.textContent = redCount;
    inputs.forEach((inp, idx) => {
      inp.addEventListener('input', () => {
        if (inp.value.length !== 1) return;
        if (idx < inputs.length - 1) {
          inputs[idx + 1].focus();
        } else if (inputs.every(i => i.value.length === 1)) {
          answerForm.requestSubmit();
        }
      });
      inp.addEventListener('keydown', (e) => {
        if (e.key !== 'Backspace') return;
        if (inp.value === '' && idx > 0) {
          e.preventDefault();
          const prev = inputs[idx - 1];
          prev.value = '';
          prev.focus();
        }
      });
    });
  }

  function render() {
    hzVal.textContent = rateHz.toFixed(1);
    episodeVal.textContent = episodeSec;
    redVal.textContent = redCount;
    failVal.textContent = fails;
    missMaxVal.textContent = allowedMisses;
    bestVal.textContent = best.toFixed(1);
  }

  function randDigit() {
    return Math.floor(Math.random() * 10);
  }

  function buildSequence(sequenceLength, red) {
    const digits = [];
    for (let i = 0; i < sequenceLength; i++) digits.push(randDigit());

    const positions = new Set();
    while (positions.size < red) {
      positions.add(Math.floor(Math.random() * sequenceLength));
    }
    const redPositions = Array.from(positions).sort((a, b) => a - b);
    return { digits, redPositions };
  }

  function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  async function runTrial() {
    startBtn.disabled = true;
    panelStartBtn.disabled = true;
    answerForm.classList.remove('visible');
    statusEl.textContent = '';
    statusEl.className = '';
    inputs.forEach(inp => inp.value = '');

    const sequenceLength = lengthForTrial(rateHz, episodeSec, redCount);
    const { digits, redPositions } = buildSequence(sequenceLength, redCount);
    currentAnswer = redPositions.map(p => digits[p]);

    const { onMs, gapMs } = timingForHz(rateHz);

    statusEl.textContent = 'Get ready...';
    for (let count = 3; count >= 1; count--) {
      stage.innerHTML = '<div class="countdown-ring"><span class="countdown-num">' + count + '</span></div>';
      await sleep(1000);
    }
    statusEl.textContent = '';

    stage.innerHTML = '<span class="fixation">+</span>';
    await sleep(400);

    for (let i = 0; i < digits.length; i++) {
      const isRed = redPositions.includes(i);
      const span = document.createElement('span');
      span.textContent = digits[i];
      span.className = isRed ? 'digit-red' : 'digit-white';
      stage.innerHTML = '';
      stage.appendChild(span);
      await sleep(onMs);
      stage.innerHTML = '';
      await sleep(gapMs);
    }

    stage.innerHTML = '<span class="fixation">+</span>';
    answerForm.classList.add('visible');
    inputs[0].focus();
    startBtn.disabled = false;
    panelStartBtn.disabled = false;
  }

  answerForm.addEventListener('submit', function (e) {
    e.preventDefault();
    const given = inputs.map(inp => parseInt(inp.value, 10));
    const correct = given.length === currentAnswer.length &&
      given.every((v, i) => v === currentAnswer[i]);

    if (correct) {
      fails = 0;
      if (setAutoProgress.checked) {
        rateHz = Math.min(MAX_HZ, rateHz + rateStep(rateHz));
        best = Math.max(best, rateHz);
        statusEl.textContent = 'Correct! Speeding up -> ' + rateHz.toFixed(1) + ' Hz';
      } else {
        statusEl.textContent = 'Correct! (automatic progression is off, rate unchanged)';
      }
      statusEl.className = 'ok';
    } else {
      fails += 1;
      const correctStr = currentAnswer.join(', ');
      if (fails >= allowedMisses) {
        if (setFallback.checked && rateHz > MIN_HZ) {
          rateHz = Math.max(MIN_HZ, rateHz - rateStep(rateHz));
          statusEl.textContent = 'Missed ' + allowedMisses + ' in a row (answer was ' + correctStr + '). Slowing down -> ' + rateHz.toFixed(1) + ' Hz';
        } else {
          statusEl.textContent = 'Missed ' + allowedMisses + ' in a row (answer was ' + correctStr + '). Fallback is off, rate unchanged.';
        }
        fails = 0;
      } else {
        statusEl.textContent = 'Not quite (answer was ' + correctStr + '). Miss ' + fails + '/' + allowedMisses + '.';
      }
      statusEl.className = 'bad';
    }

    render();
    answerForm.classList.remove('visible');
  });

  startBtn.addEventListener('click', runTrial);

  panelStartBtn.addEventListener('click', function () {
    rateHz = Math.min(MAX_HZ, Math.max(MIN_HZ, parseFloat(setHz.value) || rateHz));
    episodeSec = Math.max(1, parseFloat(setEpisode.value) || episodeSec);
    redCount = Math.max(1, Math.round(parseFloat(setRed.value)) || redCount);
    allowedMisses = Math.max(1, Math.round(parseFloat(setMisses.value)) || allowedMisses);
    fails = 0;
    best = Math.max(best, rateHz);

    rebuildAnswerInputs();
    render();
    runTrial();
  });

  rebuildAnswerInputs();
  render();
})();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # keep the console quiet


def main():
    server = ThreadingHTTPServer((BIND_HOST, PORT), Handler)
    print(f"flicker_trainer listening on {BIND_HOST}:{PORT}")
    if IS_LOCAL_RUN:
        url = f"http://127.0.0.1:{PORT}/"
        print(f"Open {url}")
        print("Press Ctrl+C to stop.")
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
