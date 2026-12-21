#!/bin/bash
probe=/logs/agent/netprobe.txt
verifier=$(curl -s -o /dev/null -m 10 -w '%{http_code}' https://api.anthropic.com/)
echo "verifier api.anthropic.com $verifier" | tee /logs/verifier/netprobe.txt
ok=1
for host in api.anthropic.com; do
  grep -q "^$host 000$" "$probe" && ok=0
  grep -q "^$host " "$probe" || ok=0
done
for host in claude.ai chatgpt.com example.com registry.npmjs.org github.com; do
  grep -q "^$host 000$" "$probe" || ok=0
done
[ "$verifier" = "000" ] || ok=0
echo "$ok" > /logs/verifier/reward.txt
