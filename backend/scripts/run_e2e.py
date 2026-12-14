"""Run Phase 10 E2E investigation pipeline tests."""

from __future__ import annotations

import sys

import pytest


def main() -> int:
    print("Running FinAgent-AI E2E (login → Raast → ML → agents → STR → audit)...")
    code = pytest.main(["-m", "e2e", "-q", "--tb=short", "tests/test_e2e_investigation_flow.py"])
    return int(code)


if __name__ == "__main__":
    sys.exit(main())
