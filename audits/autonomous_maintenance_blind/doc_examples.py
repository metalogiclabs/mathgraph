"""Generic explicit-output adapters. No subject names, expected values or repair hints."""
import ast, builtins, contextlib, io, re, runpy, shlex, sys

def literal(want):
    s=want.strip()
    m=re.fullmatch(r"(?:np\.|numpy\.)?(?:array|float(?:16|32|64)|int(?:16|32|64))\((.*)\)",s,re.S)
    if m: s=m.group(1)
    try: return True,ast.literal_eval(s)
    except (ValueError,SyntaxError): return False,None

def prompt(statement):
    lines=statement.splitlines()
    return "\n".join((">>> " if i==0 else "... ")+s for i,s in enumerate(lines))

def aliases(node):
    if isinstance(node,ast.Import):
        for a in node.names:
            key=a.asname or a.name.split(".")[0]
            yield key,"import "+a.name+(" as "+a.asname if a.asname else "")
    elif isinstance(node,ast.ImportFrom) and node.level==0 and node.module:
        for a in node.names:
            if a.name!="*":
                yield a.asname or a.name,"from "+node.module+" import "+a.name+(" as "+a.asname if a.asname else "")

def marked_python(body,prior):
    lines=body.splitlines(); code=list(lines); markers={}
    i=0
    while i<len(lines):
        match=re.match(r"^\s*>>(?!>)\s*(.+)$",lines[i])
        if not match: match=re.match(r"^\s*#\s*returns?\s+(?:(?:tuple|list|array|value)\s+)?(.+)$",lines[i],re.I)
        if not match: i+=1;continue
        expected=match.group(1).strip(); end=i
        while not literal(expected)[0] and end+1<len(lines) and end-i<10 and expected.count("[")>expected.count("]"):
            end+=1;expected+="\n"+lines[end].strip()
        ok,_=literal(expected)
        if not ok: i+=1;continue
        # Preserve syntactic array wrappers, remove prose comments, collapse multiline literals.
        try:
            parsed=ast.parse(expected,mode="eval")
            want=ast.unparse(parsed.body)
        except SyntaxError: i+=1;continue
        markers[i+1]=want
        for n in range(i,end+1): code[n]=""
        i=end+1
    try: tree=ast.parse("\n".join(code))
    except SyntaxError: return None,{}
    imported={}
    for n in tree.body:
        for key,statement in aliases(n): imported.setdefault(key,set()).add(statement)
    if not markers: return None,imported
    mapping={}
    for line,want in markers.items():
        prev=[n for n in tree.body if n.end_lineno<line]
        if not prev or not isinstance(prev[-1],ast.Expr): continue
        node=prev[-1]
        if any(s.strip() and not s.lstrip().startswith("#") for s in code[node.end_lineno:line-1]): continue
        mapping[node.lineno]=want
    if not mapping: return None,imported
    nodes=[n for n in tree.body if n.lineno<=max(mapping)]
    if any(not isinstance(n,(ast.Import,ast.ImportFrom,ast.Assign,ast.AnnAssign,ast.Expr)) for n in nodes): return None,imported
    if any(isinstance(n,ast.Expr) and n.lineno not in mapping for n in nodes): return None,imported
    used={n.id for node in nodes for n in ast.walk(node) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load)}
    assigned={n.id for node in nodes for n in ast.walk(node) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
    missing=used-assigned-set(imported)-set(dir(builtins))
    carry=[]
    for name in sorted(missing):
        choices=prior.get(name,set())
        if len(choices)!=1: return None,imported
        carry.append(next(iter(choices)))
    rendered=[prompt(x) for x in carry]
    for n in nodes:
        rendered.append(prompt(ast.unparse(n)))
        if n.lineno in mapping: rendered.append(mapping[n.lineno])
    return "\n".join(rendered)+"\n",imported

def cli_example(body,following):
    # Strictly a single documented Python module invocation; never execute a shell.
    if len(body.strip().splitlines())!=1:return None
    try: argv=shlex.split(body.strip())
    except ValueError:return None
    if len(argv)<3 or not re.fullmatch(r"python(?:3(?:\.\d+)?)?",argv[0]) or argv[1]!="-m" or not all(p.isidentifier() for p in argv[2].split(".")): return None
    match=re.match(r"\s*>\s*([^\n]+)",following)
    if not match:return None
    tokens=match.group(1).split()
    if not tokens or not all(re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?",x) for x in tokens):return None
    wanted="("+", ".join(tokens)+("," if len(tokens)==1 else "")+")"
    return ">>> __mg_cli("+repr(argv[2])+", "+repr(argv[3:])+")\n"+wanted+"\n"

def documentation_examples(raw):
    prior={}
    fence=chr(96)*3
    for i,m in enumerate(re.finditer(r"(?ms)^[ \t]*"+fence+r"([a-zA-Z0-9_-]*)[ \t]*\n(.*?)^[ \t]*"+fence+r"[ \t]*$",raw)):
        kind,body=m.group(1).lower(),m.group(2)
        if kind in ("python","py","python3") and ">>>" not in body:
            converted,imported=marked_python(body,prior)
            if converted: yield "explicit-output-"+str(i),converted
            for key,statements in imported.items():prior.setdefault(key,set()).update(statements)
        elif kind in ("sh","bash","shell","console"):
            converted=cli_example(body,raw[m.end():])
            if converted:yield "cli-output-"+str(i),converted

def cli(module,args):
    previous=sys.argv[:]
    output=io.StringIO()
    try:
        sys.argv=[module,*args]
        with contextlib.redirect_stdout(output):
            try:runpy.run_module(module,run_name="__main__",alter_sys=True)
            except SystemExit as e:
                if e.code not in (0,None):raise
        return tuple(float(x) for x in output.getvalue().split())
    finally:sys.argv=previous
