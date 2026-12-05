"""Non-security numerical correctness audit: nearest resize must transpose its actual forward map."""
import json, math
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F

torch.set_num_threads(1)
torch.manual_seed(0)
print("TORCH",torch.__version__,torch.version.git_version,flush=True)
receipts=[]
def case(shape,size,dtype,mode,layout=None):
    n=math.prod(shape)
    # Exactly representable, unique labels expose the actual native forward map.
    x=torch.arange(n,dtype=dtype).reshape((1,1)+shape)
    if layout=="channels_last": x=x.expand(1,3,*shape).clone().contiguous(memory_format=torch.channels_last)
    if layout=="channels_last_3d": x=x.expand(1,3,*shape).clone().contiguous(memory_format=torch.channels_last_3d)
    x=x.detach().requires_grad_(True)
    y=F.interpolate(x,size=size,mode=mode)
    labels=y.detach().reshape(x.shape[1],-1).to(torch.int64)
    weights=(torch.arange(math.prod(size),dtype=dtype)%7+1).reshape((1,1)+size).expand_as(y).contiguous()
    native=torch.autograd.grad(y,x,weights)[0].reshape(x.shape[1],-1).detach().numpy()
    exact=np.stack([np.bincount(q.numpy(),weights=w.detach().numpy(),minlength=n)
        for q,w in zip(labels,weights.reshape(x.shape[1],-1))])
    # The proposed reference repair is a differentiable gather of the exact
    # observed forward indices; not an upstream kernel patch.
    zg=x.reshape(x.shape[1],-1).gather(1,labels)
    assert torch.equal(zg.reshape_as(y),y)
    control=torch.autograd.grad(zg,x,weights.reshape_as(zg))[0].reshape(x.shape[1],-1).detach().numpy()
    assert np.array_equal(control,exact)
    return {"shape":shape,"size":size,"dtype":str(dtype),"mode":mode,"layout":layout,
        "wrong":int(np.count_nonzero(native!=exact)),"max_error":float(np.max(np.abs(native-exact)))}
for mode in ("nearest","nearest-exact"):
    for dtype in (torch.float32,torch.float64):
        rows=[case((i,),(j,),dtype,mode) for i in range(2,101) for j in range(2,101)]
        bad=[r for r in rows if r["wrong"]]
        summary={"mode":mode,"dtype":str(dtype),"dimension":1,"cases":len(rows),"failures":len(bad),"first":bad[:5]}
        print("GRID",json.dumps(summary),flush=True); receipts.append(summary)
        for i,j in ((16,82),(32,82),(32,94),(64,164),(64,188),(128,282),(28,65),(224,299)):
            for layout in (None,"channels_last"):
                row=case((i,i),(j,j),dtype,mode,layout)
                print("IMAGE",json.dumps(row),flush=True); receipts.append(row)
        for shape,size in (((2,2,2),(41,41,41)),((4,4,4),(41,23,47)),((8,8,8),(23,47,41))):
            for layout in (None,"channels_last_3d"):
                row=case(shape,size,dtype,mode,layout)
                print("VOLUME",json.dumps(row),flush=True); receipts.append(row)
for dtype in (torch.float32,torch.float64):
    x=torch.tensor([[[0.,1.]]],dtype=dtype,requires_grad=True)
    y=F.interpolate(x,size=41,mode="nearest-exact")[0,0,20]
    grad=torch.autograd.grad(y,x)[0].flatten().tolist()
    print("UNIT_WITNESS",str(dtype),y.item(),grad,flush=True)
    for corrected in (False,True):
        z=torch.nn.Parameter(torch.tensor([[[0.,1.]]],dtype=dtype))
        opt=torch.optim.SGD([z],lr=.1)
        losses=[]
        for _ in range(6):
            opt.zero_grad()
            if corrected:
                # Preserve the native forward choice while differentiating the selected input.
                labels=F.interpolate(torch.arange(2,dtype=dtype).reshape(1,1,2),size=41,mode="nearest-exact").long()
                loss=z.gather(2,labels)[0,0,20].square()
            else: loss=F.interpolate(z,size=41,mode="nearest-exact")[0,0,20].square()
            losses.append(loss.item());loss.backward();opt.step()
        print("OPTIMIZATION",str(dtype),corrected,losses,flush=True)
        receipts.append({"dtype":str(dtype),"corrected":corrected,"losses":losses})
    ok=torch.autograd.gradcheck(lambda v:F.interpolate(v,size=41,mode="nearest-exact")[0,0,20],
           x.detach().double().requires_grad_(),raise_exception=False)
    print("GRADCHECK",str(dtype),ok,flush=True)
Path("receipts/results.json").write_text(json.dumps(receipts,indent=2))
