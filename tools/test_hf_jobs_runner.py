"""Non-frozen pytest wrapper for the D-045 offline runner scenarios (also runnable via hf_jobs_runner_dryrun.py).

Deliberately carries no T-Pxx docstring tags: frozen test-ID registry (tests/python/) is unchanged.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hf_jobs_runner_dryrun as D  # noqa: E402


@pytest.mark.parametrize("name,fn", D.SCENARIOS, ids=[fn.__name__ for _, fn in D.SCENARIOS])
def test_hf_jobs_runner_scenario(name, fn):
    fn()
