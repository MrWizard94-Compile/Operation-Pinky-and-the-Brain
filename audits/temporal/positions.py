"""Post hoc replay only. Verify each archived exchange count and loss before grouping."""
from collections import Counter
import json
import numpy as np
from experiments.revision import revised, fit, infer, metric
np.seterr(all="raise")
from pathlib import Path
rows=json.loads(Path("docs/REVISION-RESULTS.json").read_text())["rows"]
counts=Counter()
for seed in range(9201,9211):
    train,test=map(np.random.default_rng,np.random.SeedSequence(seed).spawn(2))
    batches=[revised(train,d,8,"corridor") for _ in range(64) for d in (2,4,8)]
    model=fit(seed,"exchange",batches)
    for d in (12,16):
        for layout in ("corridor","zigzag"):
            x,y=revised(test,d,32,layout)
            _,p=infer(model,x)
            changed=(x[0,:,0]>0)!=y
            position=1+np.argmax(abs(x[1:-1,:,0]),axis=0)
            for name,mask in (("changed",changed),("confirmed",~changed)):
                if metric(p[mask],y[mask])!=rows[str(seed)][f"{layout}-{d}"][name]["exchange"]:
                    raise ValueError("archive differs")
                for i in np.flatnonzero(mask):
                    key=(d,name,int(position[i]))
                    counts[key,"total"]+=1
                    counts[key,"wrong"]+=int((p[i]>=.5)!=y[i])
print("delay,subset,position,decisions,errors")
for key in sorted({k for k,_ in counts}):
    print(*key,counts[key,"total"],counts[key,"wrong"],sep=",")
