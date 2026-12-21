import sys,tomllib
for s in sys.stdin.read().splitlines():
    try:
        tomllib.loads('x='+s)
    except tomllib.TOMLDecodeError:
        print(0,end='')
    else:
        print(1,end='')
