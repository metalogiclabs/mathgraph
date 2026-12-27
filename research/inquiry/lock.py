from discover import discover
from domains import adapter
import json
for d in json.load(open('public.json')):
    print(json.dumps(discover(d['base'],5,*adapter(d)),separators=(',',':')))
