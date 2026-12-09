#!/bin/bash
set -euo pipefail
sed -i 's/$1 - $2/$1 + $2/' /app/calc.sh
