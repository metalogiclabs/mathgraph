"""Three visible positions against the compiled L4YAML binding."""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path.cwd()), str(Path(__file__).parent)]
os.environ["L4YAML_LIB"] = str(Path.cwd() / "libl4yaml.so")
import l4yaml
from selection import selected_label

labels = ["west", "east", "south"]
sequence = l4yaml.load("[west, east, south]")
observed = []
for position in [1, 2, 3]:
    try:
        observed.append(selected_label(sequence, position))
    except Exception as error:
        observed.append({"exception": type(error).__name__})
print(json.dumps({"case": {"sequence": labels, "positions": [1, 2, 3]}, "expected": labels, "observed": observed}))
sys.exit(int(observed != labels))
