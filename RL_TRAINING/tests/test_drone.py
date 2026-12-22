import importlib.util
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import singleDrone_final as m  # noqa: E402
from evaluate import Lawnmower, Stationary, run_episode  # noqa: E402


@pytest.fixture()  # one env per test: close() disconnects the global PyBullet client
def env():
    e = m.SearchDroneEnv(render=False)
    yield e
    e.close()


def test_assets_resolve_from_any_directory(env, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    obs = env.reset()
    assert set(obs) == {"position", "imu", "coverage_map"}
    assert obs["coverage_map"].shape == (20, 20)


def test_same_seed_same_world(env):
    def victims(seed):
        np.random.seed(seed)
        env.reset()
        return [tuple(np.round(v["pos"], 6)) for v in env.victims]

    assert victims(3) == victims(3)
    assert victims(3) != victims(4)


def test_default_victims_are_clustered_near_start(env):
    """Documents the original behaviour: victims land within ~10 m although the arena is 100 m wide."""
    worst = 0.0
    for seed in range(20):
        np.random.seed(seed)
        env.reset()
        worst = max(worst, max(max(abs(v["pos"][0]), abs(v["pos"][1])) for v in env.victims))
    assert worst <= 10.0


def test_victim_scale_one_spreads_over_arena():
    e = m.SearchDroneEnv(render=False, victim_scale=1.0)
    try:
        far = 0
        for seed in range(20):
            np.random.seed(seed)
            e.reset()
            far += sum(max(abs(v["pos"][0]), abs(v["pos"][1])) > 20 for v in e.victims)
        assert far > 20
    finally:
        e.close()


def test_scripted_sweep_beats_standing_still(env):
    still = [run_episode(env, Stationary(), s, 800)["found_frac"] for s in range(4)]
    sweep = [run_episode(env, Lawnmower(), s, 800)["found_frac"] for s in range(4)]
    assert np.mean(sweep) > np.mean(still)


def test_lawnmower_waypoints_cover_arena():
    xs = [w[0] for w in Lawnmower().wps]
    ys = [w[1] for w in Lawnmower().wps]
    assert min(xs) == -45 and max(xs) == 45 and min(ys) == -45 and max(ys) == 45


def test_saved_checkpoint_loads_and_acts_in_bounds(env):
    from rl_utils import load_policy

    model = load_policy("final_model")
    obs = env.reset()
    action, _ = model.predict(obs, deterministic=True)
    assert action.shape == (3,) and np.all(np.abs(action) <= 1.0)


def test_email_is_disabled_without_credentials(monkeypatch):
    for k in ("DRONE_EMAIL_SENDER", "DRONE_EMAIL_PASSWORD", "DRONE_EMAIL_RECIPIENT"):
        monkeypatch.delenv(k, raising=False)
    path = os.path.join(HERE, "..", "3D-Simulation", "human_detection_email.py")
    spec = importlib.util.spec_from_file_location("hde", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.HumanDetectionEmailer().email_enabled is False


def test_no_credentials_in_source():
    """No hard-coded mail credentials (the original code had a Gmail app password and two personal addresses)."""
    import re

    banned = [
        re.compile(r"(password|passwd|pwd)\w*\s*[=:]\s*['\"][a-z]{4}( ?[a-z]{4}){3}['\"]", re.I),  # Gmail app-password shape
        re.compile(r"(?<![\w.+-])(?!your)[\w.+-]+@(gmail|yahoo|outlook|hotmail)\.com", re.I),  # personal mailbox literals
    ]
    root = os.path.dirname(HERE)
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".venv-run", "__pycache__", ".idea", "dist", "tests")]
        for f in files:
            if f.endswith((".py", ".js", ".jsx", ".json", ".md", ".html", ".txt")) and f != ".env.example":
                text = open(os.path.join(base, f), encoding="utf-8", errors="ignore").read()
                assert not any(b.search(text) for b in banned), f


def test_reward_mode_is_validated():
    with pytest.raises(ValueError):
        m.SearchDroneEnv(render=False, reward_mode="v3")


def test_v2_pays_for_a_visited_cell_only_once():
    e = m.SearchDroneEnv(render=False, reward_mode="v2")
    try:
        np.random.seed(0)
        e.reset()
        e.victims = []
        _, first, _, _ = e.step(np.zeros(3))
        _, second, _, _ = e.step(np.zeros(3))
        assert first > 0.2  # the starting cell is new
        assert second < 0.1  # hovering in the same cell earns nothing more
    finally:
        e.close()


def test_v2_ends_the_episode_far_outside_the_arena():
    e = m.SearchDroneEnv(render=False, reward_mode="v2", terminate_out_of_arena=True)
    try:
        e.reset()
        m.p.resetBasePositionAndOrientation(e.drone, [70, 0, 2], [0, 0, 0, 1])
        _, reward, done, _ = e.step(np.zeros(3))
        assert done and reward < -5
    finally:
        e.close()
