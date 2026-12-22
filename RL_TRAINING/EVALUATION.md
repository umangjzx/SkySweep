# Search-drone evaluation

Measured, reproducible numbers for the single-drone PPO policy in `singleDrone_final.py`.

```powershell
uv venv --python 3.12 .venv-run
uv pip install --python .venv-run\Scripts\python.exe -r requirements.txt
.venv-run\Scripts\python.exe -m pytest tests -q            # 9 tests
.venv-run\Scripts\python.exe evaluate.py                    # victims near the start (training distribution)
.venv-run\Scripts\python.exe evaluate.py --victim-scale 1.0 --out results/eval_full_arena.json   # victims over the whole arena
```

Setup: 20 random worlds (seeds 0-19, identical for every policy), 3,000 simulation steps each,
7-9 victims per world, detection radius 5 m. Mean fraction of victims found, with a bootstrap 95% interval.

## Results

| Policy | Victims near start (training setup) | Victims across the 100 m arena |
|---|---|---|
| Stand still | 0.23 [0.17, 0.29] | 0.01 [0.00, 0.02] |
| Random actions | 0.56 [0.49, 0.64] | 0.05 [0.01, 0.09] |
| **Lawnmower sweep** (scripted, knows only the arena size) | **0.96 [0.94, 0.99]**, all found in 70% of worlds | **0.50 [0.45, 0.55]** |
| PPO, 100k steps | 0.37 [0.31, 0.43] | 0.06 [0.02, 0.10] |
| PPO, 500k steps | 0.44 [0.37, 0.52] | 0.05 [0.02, 0.08] |
| PPO, final (900k steps) | 0.43 [0.35, 0.51] | 0.06 [0.03, 0.09] |

(`results/eval.json`, `results/eval_full_arena.json` hold every episode.)

## What this says

- **The trained policy does not beat random actions, and a 30-line scripted sweep beats it by a wide margin.**
  PPO finds fewer victims than random in the setup it was trained on (0.43 vs 0.56) and is no better
  across the full arena (0.06 vs 0.05).
- In all 20 worlds, for every checkpoint, the PPO drone ends outside the +/-50 m search area.
  It was not rewarded for staying inside it.
- The training reward is the wrong yardstick. Over a 400-step probe, mean episode reward rose from about
  -161 (100k steps) to -37 (final) against -169 for random, yet victims found did not improve. The reward
  adds `0.1 x (cells visited so far)` on every step, plus a constant altitude penalty measured against 10 m
  while the drone holds 2 m, and has no boundary term, so it can rise without the drone searching better.
  This is the likely cause, not something I tested by retraining.
- **Victims are never far from the start.** The code places each victim at `(x/5, y/5)` of the 100 m area, so
  all of them sit within 10 m of the start. That is why standing still finds 23% of them and a sweep finds 96%
  with only 28% of the cells covered. `SearchDroneEnv(victim_scale=1.0)` spreads them over the whole arena;
  the default `0.2` keeps the original behaviour the checkpoints were trained on.
- The 3,000-step budget (about 625 m of flight) is too short for a sweep of 100 m x 100 m at 10 m row spacing,
  so the full-arena sweep number is a lower bound.
- The detection test is distance only. `fov_angle` is set but never used.

## Fixes made along the way

- Checkpoints saved under Python 3.13 crash the interpreter when loaded on other versions; `rl_utils.load_policy`
  rebuilds the policy settings from source and loads weights through memory.
- Asset paths resolved against the current directory, so scripts only ran from `RL_TRAINING/`. Now relative to the file.
- `fourDrones_final.py` had a syntax error (`from email.mime` split across two lines) and could not be imported.
  It parses now; it has not been run.
- Hardcoded Gmail address, app password and recipient removed from `fourDrones_final.py` and
  `3D-Simulation/human_detection_email.py`. They now come from `DRONE_EMAIL_SENDER`, `DRONE_EMAIL_PASSWORD`,
  `DRONE_EMAIL_RECIPIENT` (a gitignored `.env` at the project root works; see `.env.example`). With none set,
  alerts are printed and nothing is sent.
  **The old app password is still in the original `35-MAHAKUMBH-main.zip` and in the team's public history; revoke it.**
- On Windows consoles that default to cp1252, the alert emojis raise `UnicodeEncodeError`; set `PYTHONIOENCODING=utf-8`.

## Not done

- The policy was not retrained. A fair next step is a reward that pays for *newly* visited cells and found
  victims, penalises leaving the arena, and is checked against the lawnmower baseline above.
- The detection backend (`3D-Simulation/backend.py`) needs `models/image.pt`, `thermal.pt` and
  `screaming_detector_gpu.pth`, which are not in the folder. Email alerts were never sent to a real mailbox.
