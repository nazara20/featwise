#!/bin/sh
# Runs every test in parallel (4 processes).
cd "$(dirname "$0")/.." || exit 1
grep -o 'def test_[a-z_]*' tests/test_featwise.py | sed 's/def /tests.test_featwise.FeatwiseTest./' |
  xargs -P 4 -n 5 "${PYTHON:-python3}" -m unittest
