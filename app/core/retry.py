import random
def backoff_delay(attempt_number: int, base: float = 2, cap: float = 60,
                  jitter_ratio: float = 0.2, rng=None) -> float:
    """attempt_number is the failed attempt number, starting at 1."""
    raw = min(cap, base * (2 ** max(0, attempt_number - 1)))
    rand = rng or random
    return max(0.0, raw * (1 + rand.uniform(-jitter_ratio, jitter_ratio)))
