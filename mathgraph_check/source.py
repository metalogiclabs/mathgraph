"""Read-only static inference for pure unary count expressions."""
import hashlib
import json
import math
import operator
import re
import sys

OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
       "<=": operator.le, ">=": operator.ge, "&&": lambda a,b: bool(a) and bool(b),
       "||": lambda a,b: bool(a) or bool(b)}
REVERSE = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!="}


def lower(node, truth=False):
    from pycparser import c_ast as ast
    def var(x):
        return isinstance(x, ast.ID) and x.name == "n"
    def number(x):
        if not isinstance(x, ast.Constant) or not re.fullmatch("0|[1-9][0-9]{0,8}", x.value):
            raise ValueError("expected nonnegative decimal literal")
        return int(x.value)
    if var(node) and truth:
        return ["!", ["equal", 0]]
    if isinstance(node, ast.Constant):
        return ["lit", number(node)]
    if isinstance(node, ast.UnaryOp) and node.op == "!":
        return ["!", lower(node.expr, True)]
    if isinstance(node, ast.TernaryOp):
        return ["if", lower(node.cond, True), lower(node.iftrue), lower(node.iffalse)]
    if not isinstance(node, ast.BinaryOp):
        raise ValueError("unsupported or unbounded expression")
    op, a, b = node.op, node.left, node.right
    if op == "%" and var(a):
        d = number(b)
        if not d:
            raise ValueError("zero modulus")
        return ["mod", d]
    if op not in OPS:
        raise ValueError("unsupported operator")
    if op in REVERSE and (var(a) or var(b)):
        if var(b):
            a, b, op = b, a, REVERSE[op]
        k = number(b)
        atom = ["equal", k] if op in ("==","!=") else ["lt", k + int(op in ("<=",">"))]
        return ["!", atom] if op in ("!=",">=",">") else atom
    return [op, lower(a, op in ("&&","||")), lower(b, op in ("&&","||"))]


def derive(tree):
    op, x, *rest = tree
    if op == "lit":
        return 0, 1, lambda n: x
    if op == "mod":
        return 0, x, lambda n: n % x
    if op == "equal":
        return x+1, 1, lambda n: int(n == x)
    if op == "lt":
        return x, 1, lambda n: int(n < x)
    children = [derive(t) for t in tree[1:]]
    def evaluate(n):
        a = children[0][2](n)
        if op == "!":
            return int(not a)
        if op == "if":
            return children[1 if a else 2][2](n)
        return int(OPS[op](a, children[1][2](n)))
    return max(c[0] for c in children), math.lcm(*(c[1] for c in children)), evaluate


def analyze(item):
    if not isinstance(item,dict) or not isinstance(item.get("source"),str):
        return dict(status="UNKNOWN",reason="missing source")
    src = item["source"]
    if hashlib.sha256(src.encode()).hexdigest() != item.get("sha256"):
        return dict(status="UNKNOWN",reason="missing or mismatched source pin")
    try:
        from pycparser import c_parser
        if len(src)>2048 or not re.fullmatch(r"[n0-9 \t\n()%!:?&|<>=]+",src):
            raise ValueError("outside count-expression grammar")
        unit = c_parser.CParser().parse("int f(int n){return ("+src+");}")
        tree = lower(unit.ext[0].body.block_items[0].expr)
        m,p,fn = derive(tree)
        if m+p>65536:
            raise ValueError("materialization limit")
        return dict(status="CANDIDATE",sha256=item["sha256"],tree=tree,
                    cutoff=m,period=p,contexts=m+p,outputs=[fn(i) for i in range(m+p)])
    except (ValueError, RecursionError, ImportError, AssertionError, OverflowError) as ex:
        return dict(status="UNKNOWN",reason=str(ex))
    except Exception as ex:
        if type(ex).__name__!="ParseError":
            raise
        return dict(status="UNKNOWN",reason="parse error")


def main():
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:
            raise ValueError("input too large")
        items = json.loads(raw)
        if not isinstance(items,list) or not 1<=len(items)<=64:
            raise ValueError("expected 1..64 records")
        result=[analyze(i) for i in items]
        print(json.dumps(result))
        return 0 if all(r["status"]=="CANDIDATE" for r in result) else 2
    except (ValueError,RecursionError) as ex:
        print(json.dumps(dict(status="UNKNOWN",reason=str(ex))))
        return 2


if __name__=="__main__":
    sys.exit(main())
