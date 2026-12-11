"""Ridge baseline: predict HS->college improvement_pct from HS-only features. Train grad<=2020, test 2021-22."""
import pandas as pd, numpy as np
e=pd.read_csv('swimcloud_outputs/event_bests.csv')
S=pd.read_csv('swimcloud_outputs/swimmers_college.csv',low_memory=False)
S=S[(S.match_status=='time_verified')&(S.merged_profile_suspected!=True)]
d=e.merge(S[['identity_id','gender','grad_year']],on='identity_id')
d=d[d.improvement_pct.notna()&d.hs_pb_seconds.notna()&(d.grad_year<=2022)]
print('rows',len(d),'people',d.identity_id.nunique())
print(d.improvement_pct.describe().round(2).to_dict()); print('improved',(d.improvement_pct>0).mean().round(3))
d=d[d.improvement_pct.between(-15,15)].copy()
d['gap_sr']=(d.senior_pb_seconds-d.hs_pb_seconds)/d.hs_pb_seconds*100
d['key']=d.event+'_'+d.gender
feats=['hs_pb_fina','hs_trend_pct_per_year','gap_sr','n_hs_swims','hs_pb_grade']
for c in feats: d[c]=pd.to_numeric(d[c],errors='coerce')
tr,te=d.grad_year<=2020,d.grad_year>=2021
print('train',tr.sum(),'test',te.sum())
y=d.improvement_pct.values
def fit(cols):
    X=[pd.get_dummies(d.key).values.astype(float)]
    for c in cols: X.append(np.c_[d[c].fillna(d[c][tr].median()),d[c].isna()].astype(float))
    X=np.hstack(X); mu=X[tr].mean(0); sd=X[tr].std(0)+1e-9; Z=np.c_[np.ones(len(X)),(X-mu)/sd]
    L=np.eye(Z.shape[1]); L[0,0]=0
    p=Z@np.linalg.solve(Z[tr].T@Z[tr]+L,Z[tr].T@y[tr])
    r2=1-((y[te]-p[te])**2).sum()/((y[te]-y[tr].mean())**2).sum()
    r2t=1-((y[te]-p[te])**2).sum()/((y[te]-y[te].mean())**2).sum()
    print(f"n_features={len(cols)} {cols}\n   R2 vs train mean={r2:.3f}  R2 vs test mean={r2t:.3f}  MAE={np.abs(y[te]-p[te]).mean():.3f}")
print('guess train mean MAE',np.abs(y[te]-y[tr].mean()).mean().round(3),'train mean',y[tr].mean().round(2),'test mean',y[te].mean().round(2))
fit([]); fit(feats[:1]); fit(feats)
d['q']=pd.qcut(d.hs_pb_fina,4,labels=['slowest','2nd','3rd','fastest'])
print(d.groupby('q',observed=True).improvement_pct.median().round(2))
print(d.groupby('grad_year').improvement_pct.agg(['median','size']).round(2))
