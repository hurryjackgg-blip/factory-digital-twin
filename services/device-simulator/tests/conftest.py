"""共享测试夹具。

测试直接驱动 ``state`` / ``metrics`` / ``engine``，不需要 MQTT 代理或数据库。
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from simulator.catalog import Catalog, LineSpec, load_catalog  # noqa: E402
from simulator.engine import build_telemetry_batch  # noqa: E402
from simulator.state import new_line_state  # noqa: E402

FIXED_TIMESTAMP = "2026-10-15T02:00:00+00:00"
FIXED_SEED = 20261015
BASE_NOW = 1000.0


@pytest.fixture(scope="session")
def catalog() -> Catalog:
    return load_catalog()


@pytest.fixture
def line_001(catalog: Catalog) -> LineSpec:
    return catalog.line("LINE_001")


@pytest.fixture
def make_states(catalog: Catalog):
    def _make(line_codes: tuple[str, ...] = ("LINE_001",), *, running: bool = True,
              jog_duration_ms: int = 3000):
        return {
            code: new_line_state(catalog.line(code), index=index, running=running,
                                 jog_duration_ms=jog_duration_ms)
            for index, code in enumerate(line_codes)
        }
    return _make


@pytest.fixture
def run_batch(catalog: Catalog):
    def _run(states, *, now: float = BASE_NOW, dt: float = 1.0, elapsed: float | None = None,
             lines: tuple[str, ...] | None = None, seed: int = FIXED_SEED,
             timestamp: str = FIXED_TIMESTAMP):
        return build_telemetry_batch(
            catalog=catalog, states=states, now=now, dt=dt,
            elapsed=(now - BASE_NOW) if elapsed is None else elapsed,
            rng=random.Random(seed), line_codes=lines, timestamp=timestamp)
    return _run


@pytest.fixture
def payload_for():
    def _find(batch, device_code: str):
        suffix = f"/{device_code}/telemetry"
        for item in batch:
            if item.topic.endswith(suffix):
                return item.payload
        raise AssertionError(f"遥测批次中没有 {device_code}")
    return _find
