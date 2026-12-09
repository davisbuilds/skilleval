#!/bin/bash
. /app/calc.sh
if [ "$(add 2 3)" = "5" ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
