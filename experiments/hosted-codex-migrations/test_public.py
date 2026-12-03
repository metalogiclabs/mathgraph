"""The same public cases, executable by the editor and both automatic policies."""
import json
from pathlib import Path
import sys
from types import ModuleType

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from fixture_api import invoke

def run(cases,task,public_replay=True):
    # The previous supplier is retired. Only its recorded examples are available.
    previous=ModuleType("retired_adapter")
    if public_replay:
        sys.modules["retired_adapter"]=previous
        previous.lookup=lambda *args: historical(*args)
    import consumer
    values=[]
    for row in cases:
        if public_replay:
            def historical(*args):
                if isinstance(row["out"],dict) and "exception" in row["out"]:
                    raise {"ValueError":ValueError,"IndexError":IndexError}[row["out"]["exception"]]()
                return row["out"]
        try:
            value=invoke(consumer,task,row["in"])
        except Exception as error:
            value={"exception":type(error).__name__}
        values.append(value)
    return values

if __name__=="__main__":
    suite=json.loads((ROOT/"public.json").read_text())
    cases=suite["cases"]
    expected=[v["out"] for v in cases]
    observed=run(cases,suite["task"])
    print(json.dumps({"case":[v["in"] for v in cases],"expected":expected,"observed":observed},separators=(",",":")))
    sys.exit(int(json.dumps(observed,sort_keys=True)!=json.dumps(expected,sort_keys=True)))
