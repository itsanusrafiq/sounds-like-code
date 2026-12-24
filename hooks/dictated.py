"""Print a reminder when the message has Devanagari or Urdu script. Reads the hook input on stdin."""
import json
import re
import sys

try:
    prompt = json.loads(sys.stdin.buffer.read().decode("utf-8")).get("prompt", "")
except (ValueError, AttributeError):
    prompt = ""
if isinstance(prompt, str) and re.search(r"[\u0900-\u097f\u0600-\u06ff]", prompt):
    print("This message is probably dictated. If it asks to change or find something in the code by name, "
          "use the sounds-like-code skill before the first edit.")
