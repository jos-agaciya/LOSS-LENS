"""gridsim: grid physics + synthetic distribution-feeder simulator."""
import numpy as np

from . import gen_a, gen_b
from .common import build_draft, load_config, apply_topology_events, apply_meter_faults, finalize
from .physics import (DTR, UnmeteredLoad, Range, technical_loss, technical_loss_table,
                      expected_unmetered_energy)

__all__ = ["generate", "technical_loss", "technical_loss_table", "expected_unmetered_energy",
           "DTR", "UnmeteredLoad", "Range", "load_config"]


def generate(config, out_root="out"):
    """Generate one scenario (dict or YAML path). Same seed -> identical files."""
    cfg = load_config(config)
    rng = np.random.default_rng(cfg["seed"])
    d = build_draft(cfg, rng)
    {"A": gen_a, "B": gen_b}[str(cfg["generator"]).upper()].populate(d, rng)
    apply_topology_events(d, rng)
    apply_meter_faults(d, rng)
    return finalize(d, rng, out_root)
