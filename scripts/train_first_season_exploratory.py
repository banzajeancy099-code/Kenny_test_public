#!/usr/bin/env python3
"""Retired unsafe trainer.

This entry point intentionally performs no fitting. The former implementation
fit and evaluated on the same rows, used target_result (1X2), and did not
certify feature availability. Use scripts/kte_training_preflight.py for a
fail-closed audit. Predictive training remains blocked pending certification
review and explicit authorization.
"""
import argparse

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    raise SystemExit(
        "TRAINING_BLOCKED: this legacy trainer is retired. "
        "It must not fit a model. Run kte_training_preflight.py instead."
    )

if __name__ == "__main__":
    main()
