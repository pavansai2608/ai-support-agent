import os
import time


def stay_under_model_rate_limits() -> None:
    """Free model tiers allow only a few calls a minute, so real runs can be paced."""
    time.sleep(float(os.getenv("E2E_PAUSE_SECONDS", "0")))
