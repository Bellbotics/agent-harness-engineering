"""Standalone fictional receiver. Reads one bounded JSON message from standard input."""

import json
import sys

data = json.loads(sys.stdin.readline(2048))
message = data["message"]
accepted = message["schema"] in data["allowed"] and message["kind"] == "synthetic"
print(json.dumps({"accepted": accepted, "processed": int(accepted)}))
