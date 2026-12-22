"""Standalone interpreter. No equality oracle, training data or discovery imports."""
def run(t,x):
    q=0
    parts=[t['initial']]
    for c in x:
        if c not in t['rules'][q]['next']:raise ValueError('no production')
        token,q=t['rules'][q]['next'][c]
        parts.append(token)
    parts.append(t['rules'][q]['end'])
    return ''.join(parts)

def execute(m,w):
    s=''
    for a in w:
        s=run(m['updates'][int(a)],s)
        run(m['grammar'],s)
    return s[::m['direction']]
