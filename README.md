# SkySweep

A PyBullet search-and-rescue drone simulation with a PPO training setup, a multi-drone WebSocket server, browser views and an evaluation harness.

## What this is and its status

SkySweep contains a single-drone Gym environment (`SearchDroneEnv`) trained with PPO (Stable-Baselines3), a four-drone variant, a Three.js browser simulation talking to a Python WebSocket server, two React dashboards, and an env-configured alert email.

**No trained PPO policy beats a simple sweep.** Retraining with a corrected reward (v2) raised the share of victims found across the arena from 0.06 to 0.26, still well short of the scripted lawnmower's 0.50, and the policy still flies out of the arena. The people-detection backend cannot run from this repo because its model files are not included.

## Results

20 seeded worlds (seeds 0-19, same for every policy), 3000 steps each, mean fraction of victims found with a bootstrap 95% interval. Source: [`RL_TRAINING/EVALUATION.md`](RL_TRAINING/EVALUATION.md), raw per-episode data in `RL_TRAINING/results/*.json`.

| Policy | Victims near start (training distribution) | Victims across the whole 100 m arena |
|---|---|---|
| Stand still | 0.23 [0.17, 0.29] | 0.01 [0.00, 0.02] |
| Random actions | 0.56 [0.49, 0.64] | 0.05 [0.01, 0.09] |
| **Lawnmower sweep** (scripted) | **0.96 [0.94, 0.99]** | **0.50 [0.45, 0.55]** |
| PPO, 100k steps | 0.37 [0.31, 0.43] | 0.06 [0.02, 0.10] |
| PPO, 500k steps | 0.44 [0.37, 0.52] | 0.05 [0.02, 0.08] |
| PPO, final | 0.43 [0.35, 0.51] | 0.06 [0.03, 0.09] |
| PPO, v2 reward (2M steps) | 0.47 [0.39, 0.56] | 0.26 [0.20, 0.31] |

In every evaluated episode, every PPO policy, v2 included, ended outside the +/-50 m arena (`left_arena_rate` = 1.0). See `RL_TRAINING/EVALUATION.md`.

![Multi Drone Training](RL_TRAINING/assets/multi.png)

## Architecture

The diagram below is derived from the code as it is today.

```mermaid
flowchart LR
    subgraph rl["RL_TRAINING (PyBullet + Stable-Baselines3)"]
        env["SearchDroneEnv<br/>singleDrone_final.py"]
        ppo["PPO train()<br/>CustomFeatureExtractor"]
        ckpt[("drone_models/*.zip<br/>PPO checkpoints")]
        logs[("drone_logs/<br/>TensorBoard")]
        utils["rl_utils.load_policy"]
        evalpy["evaluate.py<br/>Stationary, Random,<br/>Lawnmower, Trained"]
        evalres[("results/eval.json")]
        multi["MultiDroneEnv + DroneSwarm<br/>fourDrones_final.py"]
        env --> ppo
        ppo --> ckpt
        ppo --> logs
        ckpt --> utils
        utils --> evalpy
        env --> evalpy
        evalpy --> evalres
    end
    subgraph sim["3D-Simulation"]
        client["Drone browser clients<br/>multi_drone_client.html + index.js<br/>(Three.js)"]
        server["multi_drone_server.py<br/>WebSocket hub, port 8765"]
        admin["admin_dashboard.html<br/>world map and discovery log"]
        mailer["human_detection_email.py<br/>HumanDetectionEmailer"]
        backend["backend.py<br/>standalone WS demo, localhost 8765<br/>YOLO and audio on test_data"]
        client -->|"register, pos"| server
        server -->|"init, positions, humans_detected"| client
        server -->|"world state"| admin
        server -->|"on human in FOV"| mailer
    end
    smtp["SMTP server"]
    env_vars[".env: DRONE_EMAIL_*"]
    react1["Drone-Recognition-Dashboard<br/>React + Vite"]
    react2["RL_Training_FrontendReport<br/>React training dashboard"]
    mailer --> smtp
    multi --> smtp
    env_vars -.-> mailer
    env_vars -.-> multi
```

- **PyBullet env / PPO / checkpoints:** `RL_TRAINING/singleDrone_final.py` (`SearchDroneEnv`, `train()`), `RL_TRAINING/drone_models/`, `RL_TRAINING/drone_logs/`.
- **Evaluation and baselines:** `RL_TRAINING/evaluate.py`, `RL_TRAINING/rl_utils.py`, `RL_TRAINING/results/eval.json`.
- **Four-drone variant and mission email monitor:** `RL_TRAINING/fourDrones_final.py`.
- **Multi-drone WebSocket server (port 8765), browser clients, admin view:** `3D-Simulation/multi_drone_server.py`, `multi_drone_client.html`, `index.js`, `admin_dashboard.html`.
- **Alert email (credentials from environment variables, see `.env.example`):** `3D-Simulation/human_detection_email.py`.
- **React dashboards:** `Drone-Recognition-Dashboard/src/App.jsx` and `RL_Training_FrontendReport/src/dash.js`. Neither opens a WebSocket or fetches from the server in the current code, so they are not connected to the simulation or the RL training run. `RL_Training_FrontendReport` generates its training data in the browser.
- **Two WebSocket servers, same port:** `3D-Simulation/backend.py` (standalone demo) and `3D-Simulation/multi_drone_server.py` both use port 8765. Do not run both at once.

## Quick start

The RL part is tested with Python 3.12 (see `RL_TRAINING/requirements.txt`).

```bash
cd RL_TRAINING
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m pytest tests -q        # 12 tests
python evaluate.py               # victims near the start (training distribution)
python evaluate.py --victim-scale 1.0 --out results/eval_full_arena.json   # victims over the whole arena
```

`evaluate.py` also accepts `--episodes` (default 20), `--steps` (default 3000) and `--checkpoints`. Training: `python singleDrone_final.py` runs `train()`. `fourDrones_final.py` and `singleDroneWithFOV.py` are also in `RL_TRAINING/`; `fourDrones_final.py` parses but has not been run.

Multi-drone server (separate environment):

```bash
cd 3D-Simulation
pip install -r requirements_multi_drone.txt
python multi_drone_server.py     # WebSocket on port 8765; open multi_drone_client.html / admin_dashboard.html in a browser
```

Dashboards: `cd Drone-Recognition-Dashboard && npm install && npm run dev` (Vite); `cd RL_Training_FrontendReport && npm install && npm start`.

## Configuration

Alert email is configured through environment variables, from the process environment or a gitignored `.env` at the project root. Copy `.env.example` and fill in your own account; never commit real values.

- `DRONE_EMAIL_SENDER`, `DRONE_EMAIL_PASSWORD`, `DRONE_EMAIL_RECIPIENT`
- `DRONE_SMTP_SERVER`, `DRONE_SMTP_PORT` (optional)

With none set, alerts are printed and nothing is sent. The browser client `3D-Simulation/index.js` reads the recipient from `window.ALERT_EMAIL_TO` and skips the email if it is not set.

## Repository layout

| Path | Contents |
|---|---|
| `RL_TRAINING/` | PyBullet env, PPO training, evaluation (`evaluate.py`), checkpoints, results, `tests/`, `EVALUATION.md` |
| `3D-Simulation/` | Three.js browser simulation, WebSocket servers, alert email module, `backend.py` detection demo |
| `Drone-Recognition-Dashboard/` | React + Vite dashboard (standalone) |
| `RL_Training_FrontendReport/` | React training-metrics dashboard (standalone, browser-generated data) |
| `DeepLearning_Inferencing/` | Jupyter notebooks for the detection models |
| `.env.example` | Template for the email variables |

## Known limitations

- No PPO policy beats the scripted sweep. The original one is worse than random in its training setup; v2 is better across the full arena but not near the start.
- Every PPO policy leaves the +/-50 m arena in 100% of episodes. v2 penalises this in training, which was not enough.
- The original reward is misaligned: it adds `0.1 x (cells visited so far)` every step. `reward_mode="v2"` fixes that and is used by `train_v2.py`.
- Training victims are placed within about 10 m of the start (`victim_scale=0.2`), so the training-distribution numbers are optimistic. A 3000-step budget is too short for a full-arena sweep, so 0.50 is a lower bound.
- The detection test is distance only; `fov_angle` is set but not used.
- `3D-Simulation/backend.py` needs `image.pt`, `thermal.pt` and `screaming_detector_gpu.pth`, which are not in the repo, so detection cannot run.
- Email alerts were never sent to a real mailbox.
- Earlier versions of this code contained a hard-coded mail app password. It was removed here and read from environment variables instead; treat the old one as compromised and revoke it.
- The dashboards are not connected to the server or to training.
- On Windows consoles using cp1252, alert emojis raise `UnicodeEncodeError`; set `PYTHONIOENCODING=utf-8`.
