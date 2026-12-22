"""Measure the search drone against simple baselines on the metrics that matter for search & rescue.

The training reward is a poor yardstick (it grows with the number of visited cells every step and
carries a constant altitude penalty), so this reports what a mission cares about:
victims found, area covered, and how fast. Every policy sees the *same* 20 random worlds.

    python evaluate.py                       # full run, writes results/eval.json
    python evaluate.py --episodes 3 --steps 500   # quick smoke run
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import singleDrone_final as m  # noqa: E402
from rl_utils import load_policy  # noqa: E402



# ------------------------------------------------------------------ baselines
class Stationary:
    name = "stationary"

    def reset(self):
        pass

    def act(self, obs):
        return np.zeros(3, dtype=np.float32)


class RandomPolicy:
    name = "random"

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)

    def reset(self):
        pass

    def act(self, obs):
        return self.rng.uniform(-1, 1, 3).astype(np.float32)


class Lawnmower:
    """Boustrophedon sweep of the whole +/-50 m arena with rows 10 m apart (= 2 x FOV radius).

    It knows only the arena size, not where victims are.
    """

    name = "lawnmower"

    def __init__(self, lo=-45.0, hi=45.0, row=10.0):
        ys = np.arange(lo, hi + 1e-6, row)
        self.wps = []
        for i, y in enumerate(ys):
            xs = (lo, hi) if i % 2 == 0 else (hi, lo)
            self.wps += [(xs[0], y), (xs[1], y)]

    def reset(self):
        self.i = 0

    def act(self, obs):
        x, y = obs["position"][0], obs["position"][1]
        while self.i < len(self.wps) - 1:
            tx, ty = self.wps[self.i]
            if np.hypot(tx - x, ty - y) < 1.0:
                self.i += 1
            else:
                break
        tx, ty = self.wps[self.i]
        d = np.array([tx - x, ty - y])
        n = np.linalg.norm(d)
        d = d / n if n > 1e-6 else d
        # velocity = [pitch*50, roll*50]: pitch drives x, roll drives y
        return np.array([d[1], d[0], 0.0], dtype=np.float32)


class Trained:
    def __init__(self, name):
        self.name = f"ppo:{name}"
        self.model = load_policy(name)

    def reset(self):
        pass

    def act(self, obs):
        a, _ = self.model.predict(obs, deterministic=True)
        return a


# ------------------------------------------------------------------ evaluation
def run_episode(env, policy, seed, steps):
    np.random.seed(seed)
    obs = env.reset()
    policy.reset()
    n = len(env.victims)
    first_find = {}
    for t in range(steps):
        obs, _, done, _ = env.step(policy.act(obs))
        for i, v in enumerate(env.victims):
            if v["found"] and i not in first_find:
                first_find[i] = t + 1
        if done:
            break
    cells = {(x, y) for (x, y) in env.visited_cells if 0 <= x < 20 and 0 <= y < 20}
    pos = np.array(obs["position"])
    return {
        "victims": n,
        "found": len(first_find),
        "found_frac": len(first_find) / n,
        "all_found_step": max(first_find.values()) if len(first_find) == n else None,
        "coverage": len(cells) / 400.0,
        "final_xy": [float(pos[0]), float(pos[1])],
        "left_arena": bool(abs(pos[0]) > 50 or abs(pos[1]) > 50),
    }


def summarise(rows):
    f = np.array([r["found_frac"] for r in rows])
    c = np.array([r["coverage"] for r in rows])
    done = [r["all_found_step"] for r in rows if r["all_found_step"] is not None]
    boot = np.random.default_rng(0)
    ci = np.percentile([boot.choice(f, len(f)).mean() for _ in range(2000)], [2.5, 97.5])
    return {
        "episodes": len(rows),
        "found_frac_mean": float(f.mean()),
        "found_frac_ci95": [float(ci[0]), float(ci[1])],
        "all_found_rate": float(len(done) / len(rows)),
        "median_steps_to_all": float(np.median(done)) if done else None,
        "coverage_mean": float(c.mean()),
        "left_arena_rate": float(np.mean([r["left_arena"] for r in rows])),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=20)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--victim-scale", type=float, default=0.2, help="0.2 = training distribution (victims within ~10 m of start); 1.0 = whole arena")
    ap.add_argument("--out", default=os.path.join(HERE, "results", "eval.json"))
    ap.add_argument("--checkpoints", nargs="*", default=["search_drone_100000_steps", "search_drone_500000_steps", "final_model"])
    a = ap.parse_args()

    policies = [Stationary(), RandomPolicy(0), Lawnmower()] + [Trained(c) for c in a.checkpoints]
    env = m.SearchDroneEnv(render=False, victim_scale=a.victim_scale)
    results = {"config": {"victim_scale": a.victim_scale, "episodes": a.episodes, "steps": a.steps, "seeds": list(range(a.episodes))}, "policies": {}}
    for pol in policies:
        rows = [run_episode(env, pol, seed, a.steps) for seed in range(a.episodes)]
        results["policies"][pol.name] = {"summary": summarise(rows), "episodes": rows}
        s = results["policies"][pol.name]["summary"]
        print(f"{pol.name:34s} found {s['found_frac_mean']:.2f} {s['found_frac_ci95']}  "
              f"all-found {s['all_found_rate']:.2f}  coverage {s['coverage_mean']:.2f}  left-arena {s['left_arena_rate']:.2f}", flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", newline="\n") as fh:
        json.dump(results, fh, indent=1)
    env.close()


if __name__ == "__main__":
    main()
