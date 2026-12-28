import os
import time

import pytest


@pytest.fixture(autouse=True)
def stay_under_model_rate_limits():
    """Free model tiers allow only a few calls a minute, so real runs can be paced."""
    time.sleep(float(os.getenv("E2E_PAUSE_SECONDS", "0")))
