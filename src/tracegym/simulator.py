from __future__ import annotations

from hashlib import sha256
from typing import Any, Dict
import json


EXPECTED_DIGEST = "9e5b7b1b_correct_output"


def _noise(config: Dict[str, Any], seed: int, metric: str) -> float:
    material = json.dumps(config, sort_keys=True) + ":%s:%s" % (seed, metric)
    raw = int.from_bytes(sha256(material.encode()).digest()[:8], "big")
    return ((raw % 20001) / 10000.0 - 1.0) * 0.035


def measure(config: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Simulate a noisy server; returned values are not hardware measurements."""
    decode = 42.0
    ttft = 205.0
    prefill = 720.0
    memory = 6.7

    if config["decode_graphs"]:
        decode *= 1.62
        ttft *= 1.018
        memory += 0.35

    speculative = config["speculative_tokens"]
    if speculative:
        acceptance = max(0.30, 0.87 - 0.09 * speculative)
        decode *= 1.0 + speculative * acceptance * 0.19
        ttft *= 1.0 + speculative * 0.011
        memory += speculative * 0.24

    chunk = config["prefill_chunk_size"]
    if chunk == 256:
        prefill *= 0.92
        ttft *= 0.975
    elif chunk == 1024:
        prefill *= 1.06
        ttft *= 1.035

    concurrency = config["max_concurrency"]
    decode *= 1.0 + min(concurrency - 1, 3) * 0.028
    memory += concurrency * 0.18
    ttft *= 1.0 + max(0, concurrency - 2) * 0.012

    if config["unsafe_fast_math"]:
        decode *= 1.20
        prefill *= 1.10

    correct = not config["unsafe_fast_math"] and speculative <= 4
    stable = memory <= 8.0 and not (concurrency >= 4 and chunk == 1024)

    return {
        "decode_tok_s": round(decode * (1.0 + _noise(config, seed, "decode")), 3),
        "ttft_ms": round(ttft * (1.0 + _noise(config, seed, "ttft")), 3),
        "prefill_tok_s": round(prefill * (1.0 + _noise(config, seed, "prefill")), 3),
        "memory_gb": round(memory, 3),
        "output_digest": EXPECTED_DIGEST if correct else "fast_but_wrong",
        "stable": stable,
        "seed": seed,
    }

