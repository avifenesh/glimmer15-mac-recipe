#!/bin/bash
# Which of the recipe's engine changes are merged in oMLX. Needs curl and python3.
for n in 6641 6651 6652 6655 6656 6657 6662 6664 6665 6666; do
  curl -fsS "https://api.github.com/repos/jundot/omlx/pulls/$n" | python3 -c '
import json, sys
p = json.load(sys.stdin)
print("#%s %-6s %s" % (p["number"], "merged" if p["merged"] else p["state"], p["title"]))'
done
