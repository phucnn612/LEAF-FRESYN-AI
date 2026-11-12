import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.name == "nt", reason="POSIX resource/socket benchmark")
@pytest.mark.parametrize("test_url", [None,
    "postgresql+psycopg://fresyn_test@127.0.0.1:1/production",
    "postgresql+psycopg://production@127.0.0.1:1/fresyn_test"])
def test_benchmark_refuses_unsafe_database_before_connecting(test_url, tmp_path):
    env = {**os.environ, "DATABASE_URL": "postgresql+psycopg://production@127.0.0.1:1/production"}
    env.pop("FRESYN_TEST_DATABASE_URL", None)
    if test_url is not None:
        env["FRESYN_TEST_DATABASE_URL"] = test_url
    script = Path(__file__).resolve().parents[1] / "scripts/benchmark_backend.py"
    result = subprocess.run([sys.executable, str(script)], env=env, cwd=tmp_path,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 2
    assert "fresyn_test" in result.stderr or "FRESYN_TEST_DATABASE_URL" in result.stderr
    assert "Traceback" not in result.stderr  # Parser rejection, never a connection attempt.
