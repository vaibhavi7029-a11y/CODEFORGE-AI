#!/bin/bash
set +e
mkdir -p /logs/verifier
PYTHONPATH=/workspace/click/src pytest -q /tests/test_feature.py
status=$?
if [ "$status" -eq 0 ]; then
  echo "1.0" > /logs/verifier/reward.txt
else
  echo "0.0" > /logs/verifier/reward.txt
fi
exit 0
