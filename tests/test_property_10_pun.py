import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from hypothesis import given, settings, strategies as st
from game_logic import PUNS, random_pun


# Feature: flappy-kiro, Property 10: Random pun is always one of the known puns
# **Validates: Requirements 5.1**
@settings(max_examples=100)
@given(seed=st.integers(min_value=0, max_value=2**32 - 1))
def test_random_pun_is_known_pun(seed):
    random.seed(seed)
    pun = random_pun()
    assert isinstance(pun, str)
    assert pun != ""
    assert pun in PUNS
