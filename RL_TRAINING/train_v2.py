"""Train a PPO search policy with the v2 reward (see EVALUATION.md, "Reward v2").

    python train_v2.py --steps 1500000 --envs 8 --name v2_final_model

Differences from singleDrone_final.train(): headless (no GUI), 3000-step episodes like the evaluation,
victims spread over the whole arena (victim_scale=1.0), v2 reward, episode ends when the drone is >10 m outside
the arena, several environments in parallel. The saved checkpoint is evaluated with `python evaluate.py --checkpoints v2_final_model`.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import singleDrone_final as m  # noqa: E402


def make_env(seed):
    def _init():
        import numpy as np

        np.random.seed(seed)
        return m.SearchDroneEnv(render=False, victim_scale=1.0, reward_mode="v2", max_steps=3000, terminate_out_of_arena=True)

    return _init


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=1_500_000)
    ap.add_argument("--envs", type=int, default=8)
    ap.add_argument("--name", default="v2_final_model")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import CheckpointCallback
    from stable_baselines3.common.vec_env import SubprocVecEnv

    env = SubprocVecEnv([make_env(a.seed * 1000 + i) for i in range(a.envs)])
    model = PPO(
        "MultiInputPolicy", env, learning_rate=3e-4, gamma=0.99, batch_size=256, n_steps=512,
        policy_kwargs=m.config["policy_kwargs"], verbose=1, seed=a.seed,
    )
    ckpt = CheckpointCallback(save_freq=max(250_000 // a.envs, 1), save_path=os.path.join(HERE, "drone_models"), name_prefix=a.name + "_ckpt")
    t0 = time.time()
    model.learn(total_timesteps=a.steps, callback=ckpt)
    model.save(os.path.join(HERE, "drone_models", a.name))
    print(f"done in {(time.time() - t0) / 60:.1f} min -> drone_models/{a.name}.zip", flush=True)
    env.close()


if __name__ == "__main__":
    main()
