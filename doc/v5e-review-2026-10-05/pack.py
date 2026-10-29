import numpy as np, json, collections
V="/data/scmd/scratch/v5e/view/v5e-ml-b5"
uf=np.fromfile(f"{V}/universe/family.u8",np.uint8); role=np.fromfile(f"{V}/universe/role.u8",np.uint8)
vo=np.fromfile(f"{V}/universe/view.off",np.int64); full=np.diff(vo)
sd=np.fromfile(f"{V}/universe/segs.i32",np.int32); so=np.fromfile(f"{V}/universe/segs.off",np.int64)
own=np.array([sd[so[i]:so[i]+2][1]-sd[so[i]:so[i]+2][0]+1 for i in range(len(full))])
names={0:'pad',1:'target',2:'theorem',3:'definition',4:'inductive',5:'class',6:'ctor',7:'proj',8:'instance',9:'axiom',10:'other'}
print("term-family slots by role:",{names[r]:int(c) for r,c in zip(*np.unique(role[uf==1],return_counts=True))})
print("print-family slots by role:",{names[r]:int(c) for r,c in zip(*np.unique(role[uf==0],return_counts=True))})
r=0.5936  # fitted/base, sig prints (provisional fit)
for fam,lab in ((0,'print'),(1,'term'),(None,'all')):
    m = np.ones_like(uf,bool) if fam is None else uf==fam
    for kind,a in (('own',own[m]*r),('with_comp',full[m]*r)):
        row={}
        for cap in (80,128,256,512):
            row[cap]=dict(mean_real=round(float(np.minimum(a,cap).mean()),1), fit=round(float((a<=cap).mean()),3))
        print(lab,kind,json.dumps(row))
