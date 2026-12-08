"""V4 prospective semantic relation compiler. No target-specific adapters."""
import ast
import doctest
import hashlib
import inspect
import itertools
import json
import math
import numbers
import re
from pathlib import Path

_CONVERT=re.compile(r"\b(convert|transform|represent|return|correspond)\w*\b",re.I)

def _mentions(doc, token):
    words=re.findall(r"[a-z]+",doc.lower())
    if any(w.startswith(token) for w in words): return True
    # Conservative compound abbreviation, e.g. two named representations.
    return any(any(w.startswith(token[:i]) for w in words) and
               any(w.startswith(token[i:]) for w in words)
               for i in range(3,len(token)-2))

def _pair(name):
    m=re.fullmatch(r"([a-z][a-z0-9_]*)_to_([a-z][a-z0-9_]*)",name)
    if m: return m[2]+"_to_"+m[1],(m[1],m[2])
    m=re.fullmatch(r"([a-z][a-z_]*)2([a-z][a-z_]*)",name)
    if m: return m[2]+"2"+m[1],(m[1],m[2])
    m=re.fullmatch(r"(from|to)_([a-z][a-z_]*)",name)
    if m: return ("to_" if m[1]=="from" else "from_")+m[2],(m[2],)
    return None

def _module(path):
    parts=list(Path(path).with_suffix("").parts)
    if parts[0]=="src": parts.pop(0)
    if parts[-1]=="__init__": parts.pop()
    return ".".join(parts) if parts and all(x.isidentifier() for x in parts) else None

def _finite_literal(x):
    if isinstance(x,bool): return False
    if isinstance(x,(int,float)): return math.isfinite(x)
    if isinstance(x,str): return len(x)<=200
    if isinstance(x,(tuple,list)): return len(x)<=32 and all(_finite_literal(v) for v in x)
    return False

def compile_relations(root,source,tracked):
    functions={}; blocks=[]; skipped=[]
    for p in source:
        try: tree=ast.parse((root/p).read_bytes()); mod=_module(p)
        except (SyntaxError,OSError): continue
        if not mod: continue
        for node in ast.walk(tree):
            if isinstance(node,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                doc=ast.get_docstring(node)
                if doc and ">>>" in doc:
                    blocks.append((p,getattr(node,"name",mod),doc,mod))
        for node in tree.body:
            if not isinstance(node,ast.FunctionDef) or node.name.startswith("_"): continue
            doc=ast.get_docstring(node) or ""
            pos=node.args.posonlyargs+node.args.args
            required=len(pos)-len(node.args.defaults)
            functions[(mod,node.name)]={"path":p,"line":node.lineno,"doc":doc,"required":required}
    for p in tracked:
        if Path(p).suffix.lower() not in (".md",".rst",".txt") or p.startswith("."): continue
        try: doc=(root/p).read_text()
        except (OSError,UnicodeError): continue
        if ">>>" in doc: blocks.append((p,"documentation",doc,None))
        if Path(p).suffix.lower()==".md":
            from doc_examples import documentation_examples
            for name,body in documentation_examples(doc):
                blocks.append((p,name,body,None))
    pairs={}
    for (mod,name),f in sorted(functions.items()):
        pair=_pair(name)
        if not pair: continue
        other,tokens=pair; g=functions.get((mod,other))
        if not g: continue
        if not all(_CONVERT.search(d["doc"]) and all(_mentions(d["doc"],t) for t in tokens)
                   for d in (f,g)):
            skipped.append({"module":mod,"forward":name,"inverse":other,"reason":"missing documented conversion/representation relation"})
            continue
        pairs.setdefault(name,[]).append((mod,other,f,g))
    groups=[];seen=set()
    for path,symbol,body,localmod in sorted(blocks,key=lambda x:(x[0],x[1],x[2])):
        try: examples=doctest.DocTestParser().get_examples(body)
        except ValueError as e:
            skipped.append({"path":path,"symbol":symbol,"reason":"doctest parse: "+str(e)});continue
        for example in examples:
            try: tree=ast.parse(example.source)
            except SyntaxError: continue
            for statement in tree.body:
                node=statement.value if isinstance(statement,(ast.Expr,ast.Assign)) else None
                if not isinstance(node,ast.Call): continue
                name=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ""
                if name not in pairs: continue
                choices=pairs[name]
                if localmod and any(c[0]==localmod for c in choices): choices=[c for c in choices if c[0]==localmod]
                if len(choices)!=1:
                    skipped.append({"path":path,"symbol":symbol,"name":name,"reason":"ambiguous documented call target"});continue
                mod,other,f,g=choices[0]
                try: args=tuple(ast.literal_eval(a) for a in node.args)
                except (ValueError,SyntaxError,TypeError): args=None
                if node.keywords or args is None or len(args)!=f["required"] or not all(_finite_literal(v) for v in args):
                    skipped.append({"path":path,"symbol":symbol,"name":name,"reason":"not default-option literal positional seed","example":example.source});continue
                evidence={"module":mod,"forward":name,"inverse":other,"forward_source":f,"inverse_source":g,
                          "seed_path":path,"seed_symbol":symbol,"seed_line_in_block":example.lineno,
                          "seed_expression":example.source,"seed_args":args,"property":"f(g(f(x))) ~= f(x)",
                          "threshold":{"absolute":1e-10,"relative":1e-10},"authority":"candidate inferred from reciprocal documented API"}
                key=hashlib.sha256(repr((mod,name,other,args)).encode()).hexdigest()[:24]
                if key in seen: continue
                seen.add(key)
                text=">>> __mg_relation("+name+", "+other+", "+repr(args)+")\nTrue\n"
                groups.append({"id":"rel-"+key,"path":path,"symbol":name+" / "+other,"module":mod,
                               "text":text,"candidate":None,"kind":"derived_relation","relation":evidence})
    groups.sort(key=lambda x:(x["path"],x["symbol"],x["id"]))
    return groups[:40],{"eligible_total":len(groups),"truncated":max(0,len(groups)-40),
                       "documented_pairs":sum(map(len,pairs.values())),"skipped":skipped}

def _apply(func,value):
    sig=inspect.signature(func)
    required=[p for p in sig.parameters.values() if p.kind in (p.POSITIONAL_ONLY,p.POSITIONAL_OR_KEYWORD) and p.default is p.empty]
    # One required argument is a single value; multiple require a documented product.
    if len(required)==1:
        sig.bind(value)
        return func(value)
    if not isinstance(value,tuple): raise ValueError("UNKNOWN: inverse input shape")
    sig.bind(*value)
    return func(*value)

def _equivalent(a,b):
    import numpy as np
    if type(a) is not type(b): raise ValueError("UNKNOWN: type mismatch")
    if isinstance(a,np.ndarray):
        if a.shape!=b.shape or a.dtype.kind not in "iuf" or b.dtype.kind not in "iuf":
            raise ValueError("UNKNOWN: array shape or dtype")
        if not np.isfinite(a).all() or not np.isfinite(b).all(): raise ValueError("UNKNOWN: nonfinite output")
        return bool(np.allclose(a,b,rtol=1e-10,atol=1e-10))
    if isinstance(a,(tuple,list)):
        if len(a)!=len(b): raise ValueError("UNKNOWN: shape mismatch")
        return all([_equivalent(x,y) for x,y in zip(a,b)])
    if isinstance(a,bool): return a==b
    if isinstance(a,numbers.Real):
        if not math.isfinite(a) or not math.isfinite(b): raise ValueError("UNKNOWN: nonfinite scalar")
        return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
    if isinstance(a,str): return a==b
    raise ValueError("UNKNOWN: unsupported representation")

def relation(f,g,args):
    first=f(*args)
    reconstructed=_apply(f,_apply(g,first))
    if _equivalent(first,reconstructed): return True
    return {"screening_mismatch":True,"first":repr(first)[:1000],"reconstructed":repr(reconstructed)[:1000]}
