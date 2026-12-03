import ast,copy,itertools,math,pickle

AFF_SEEDS = [(1,0,0,0,1,0),(1,0,3,0,1,-2),(2,0,2,0,3,4),(0,-1,0,1,0,0),(-1,0,0,0,1,0),(1,2,0,2,4,0),(1,1e-7,0,0,1,0),(0,0,0,0,0,0),(1,0,3,0,-1,2),(0,2,1,-2,0,1),(3,4,0,4,-3,0)]

def norm(x):
    if isinstance(x,bool) or x is None or isinstance(x,(int,str)): return x
    if isinstance(x,float):
        if not math.isfinite(x): return str(x)
        return round(x,10)
    if isinstance(x,(list,tuple)): return [norm(y) for y in x]
    if isinstance(x,dict): return sorted([[norm(k),norm(v)] for k,v in x.items()],key=str)
    if hasattr(x,'tolist'): return norm(x.tolist())
    return str(x)

def affine_value(mod,q):
    i,j,p,c=q
    A=mod.Affine
    a,b=A(*AFF_SEEDS[i]), A(*AFF_SEEDS[j])
    if p=='inverse': a=~a
    elif p=='compose': a=a*b
    elif p=='translate': a=a*A.translation(3,-2)
    elif p=='scale': a=a*A.scale(-2,3)
    elif p=='rotate': a=a*A.rotation(90)
    elif p=='pivot': a=a*A.rotation(45,(2,-1))
    elif p=='shear': a=a*A.shear(20,10)
    elif p=='permutation': a=a*A.permutation()
    elif p=='from_gdal': a=A.from_gdal(*a.to_gdal())
    elif p=='double_inverse': a=~(~a)
    elif p=='copy': a=copy.copy(a)
    elif p=='pickle': a=pickle.loads(pickle.dumps(a))
    if c=='xy': return [a*pt for pt in [(0,0),(1,2),(-3,.5)]]
    if c=='matrix': return list(a)
    if c=='itransform':
        pts=[(0,0),(1,2),(-3,.5)]; a.itransform(pts); return pts
    if c=='gdal': return a.to_gdal()
    if c=='shapely': return a.to_shapely()
    if c=='almost_equals': return a.almost_equals(b)
    if c=='inverse_point': return (~a)*(a*(2,-3))
    if c=='array':
        import numpy
        return numpy.asarray(a).tolist()
    return getattr(a,c)

SAFE={'range','iter','list','tuple','set','bool','str','int','len','abs','sum','min','max','sorted','enumerate','reversed'}

NODES=(ast.Expression,ast.Constant,ast.Tuple,ast.List,ast.Set,ast.Dict,ast.UnaryOp,ast.USub,ast.UAdd,ast.Name,ast.Load,ast.Call,ast.keyword,ast.Lambda,ast.arguments,ast.arg,ast.BinOp,ast.Compare,ast.Mod,ast.Add,ast.Sub,ast.Eq,ast.NotEq,ast.Gt,ast.Lt,ast.GtE,ast.LtE,ast.Subscript,ast.Slice,ast.Not,ast.IfExp)

def accept_expr(x):
    ns=list(ast.walk(x))
    argnames={n.arg for n in ns if isinstance(n,ast.arg)}
    return (len(ns)<=65 and all(isinstance(n,NODES) for n in ns)
            and all(n.id in SAFE|argnames for n in ns if isinstance(n,ast.Name))
            and all(isinstance(n.func,ast.Name) and n.func.id in SAFE for n in ns if isinstance(n,ast.Call))
            and all(abs(n.value)<=24 for n in ns if isinstance(n,ast.Constant) and type(n.value) in (int,float))
            and all(len(n.value)<=50 for n in ns if isinstance(n,ast.Constant) and isinstance(n.value,(bytes,str))))

def expr(s):
    import builtins
    tree=ast.parse(s,mode='eval')
    assert accept_expr(tree.body)
    return eval(compile(tree,'<inherited finite example>','eval'),{'__builtins__':{k:getattr(builtins,k) for k in SAFE}},{})

def material(x,depth=0):
    if x is None or isinstance(x,(bool,int,float,str)): return x
    if depth>=4: return {'type':type(x).__name__}
    if isinstance(x,dict): return {'dict':[[material(k,depth+1),material(v,depth+1)] for k,v in list(x.items())[:10]]}
    if isinstance(x,(set,frozenset)): return {'set':sorted((material(y,depth+1) for y in x),key=str)}
    try: it=iter(x)
    except TypeError: return {'type':type(x).__name__}
    return [material(y,depth+1) for y in itertools.islice(it,10)]

def execute(fn,spec,mode,consumer):
    args=[expr(s) for s in spec[1]]; kw={k:expr(v) for k,v in spec[2].items()}
    if mode!='base':
        for i,v in enumerate(args):
            if isinstance(v,(tuple,list,range,str)):
                a=list(v)
                args[i]={'list':a,'iter':iter(a),'tuple':tuple(a),'trim':a[:-1],'repeat_last':a+a[-1:],'empty':[]}[mode]
                break
        else: return {'unsupported':'no sequence argument'}
    x=fn(*args,**kw)
    if consumer=='drain': return material(x)
    if consumer=='drain_again': return [material(x),material(x)]
    it=iter(x); marker=object(); f=next(it,marker); first={'end':True} if f is marker else material(f)
    if consumer=='copy_after_one': return [first,material(copy.copy(it)),material(it)]
    return [first,material(it)]
