import json
from extract import extract
import hashlib
from pathlib import Path
pins=json.load(open('pins.json'))
for path,h in pins.items():
    try:extract(path,'0'*64)
    except ValueError:continue
    raise AssertionError(path)
print(len(pins),'wrong catalog digests refused')
