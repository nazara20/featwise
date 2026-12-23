#!/bin/sh
# Menjalankan semua test secara paralel (4 proses).
cd "$(dirname "$0")/.." || exit 1
grep -o 'def test_[a-z_]*' tests/test_petakode.py | sed 's/def /tests.test_petakode.PetakodeTest./' |
  xargs -P 4 -n 5 "${PYTHON:-python3}" -m unittest
