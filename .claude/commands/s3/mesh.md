---
description: Start S³ mesh (Fly + Dev) and print registry pointers
allowed-tools: Bash
---
~/AiCan_2.0/bin/s3ctl mesh
echo "Pointers:"; redis-cli KEYS "s3:aican:group:*:role:*" | sed '1d' | while read k; do echo "$k -> $(redis-cli GET "$k" | sed "1d")"; done
