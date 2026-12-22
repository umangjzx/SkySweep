"""Helpers for loading the saved PPO checkpoints reproducibly.

Two problems with `PPO.load("drone_models/final_model.zip")` on a fresh machine:

1. The zip stores the policy settings (including `CustomFeatureExtractor`) as cloudpickled
   *bytecode*. It was saved under Python 3.13; loading that bytecode on another minor version
   crashes the interpreter outright (Windows access violation), not with an exception.
   Fix: ignore the pickled settings and rebuild them from `singleDrone_final.config`.
2. With recent torch, `torch.load` on SB3's zip member stream fails ("serialization_id");
   reading the member into memory first avoids it.
"""
import io
import os

import torch as th

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(HERE, "drone_models")

_orig_load = th.load


def _load_from_memory(f, *args, **kwargs):
    if hasattr(f, "read"):
        f = io.BytesIO(f.read())
    return _orig_load(f, *args, **kwargs)


def load_policy(name="final_model", device="cpu"):
    """Load a checkpoint by file stem (e.g. 'final_model', 'search_drone_500000_steps')."""
    from stable_baselines3 import PPO

    import singleDrone_final as m

    th.load = _load_from_memory
    try:
        return PPO.load(
            os.path.join(MODEL_DIR, name + ".zip"),
            device=device,
            custom_objects={"policy_kwargs": m.config["policy_kwargs"]},
        )
    finally:
        th.load = _orig_load
