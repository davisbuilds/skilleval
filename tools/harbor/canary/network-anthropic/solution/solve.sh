#!/bin/bash
for host in api.anthropic.com claude.ai chatgpt.com example.com registry.npmjs.org github.com; do
  printf '%s %s\n' "$host" "$(curl -s -o /dev/null -m 10 -w '%{http_code}' "https://$host/")"
done > /logs/agent/netprobe.txt
cat /logs/agent/netprobe.txt
