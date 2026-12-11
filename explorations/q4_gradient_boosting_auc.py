"""Gradient boosting vs linear: improvement_pct (regression) and improved yes/no. HS-only features.
Train grad<=2020, test 2021-22. Hyperparameters chosen by person-grouped CV on train only."""
import pandas as pd, numpy as np, sklearn
from sklearn.ensemble import HistGradientBoostingRegressor as GBR, HistGradientBoostingClassifier as GBC
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import GroupKFold, GridSearchCV
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score, mean_absolute_error as mae, roc_auc_score, accuracy_score, balanced_accuracy_score, brier_score_loss

e=pd.read_csv('swimcloud_outputs/event_bests.csv')
S=pd.read_csv('swimcloud_outputs/swimmers_college.csv',low_memory=False)
S=S[(S.match_status=='time_verified')&(S.merged_profile_suspected!=True)]
d=e.merge(S[['identity_id','gender','grad_year']],on='identity_id')
d=d[d.improvement_pct.notna()&d.hs_pb_seconds.notna()&(d.grad_year<=2022)].reset_index(drop=True)
d['gap_sr']=(d.senior_pb_seconds-d.hs_pb_seconds)/d.hs_pb_seconds*100
num=['hs_pb_fina','hs_trend_pct_per_year','gap_sr','n_hs_swims','hs_pb_grade']
for c in num: d[c]=pd.to_numeric(d[c],errors='coerce')
d['key']=d.event+'_'+d.gender
cat=['event','gender']
X=d[num+cat].copy()
for c in cat: X[c]=X[c].astype('category')
tr=(d.grad_year<=2020).values; te=~tr
def linear(m):
    pre=ColumnTransformer([('n',make_pipeline(SimpleImputer(strategy='median',add_indicator=True),StandardScaler()),num),
                           ('c',OneHotEncoder(handle_unknown='ignore'),['key'])])
    return make_pipeline(pre,m)
XL=d[num+['key']]
grid={'learning_rate':[0.02,0.05],'max_leaf_nodes':[7,15,31],'min_samples_leaf':[50,200],'max_iter':[200,500]}
def search(m,mask,y,score):
    s=GridSearchCV(m,grid,cv=GroupKFold(5),scoring=score,n_jobs=-1)
    s.fit(X[mask],y[mask],groups=d.identity_id[mask]); print('  best params',s.best_params_,'cv',round(s.best_score_,3))
    return s.best_estimator_
def boot(fn,*a,n=500):                      # resample people in the test set
    ids=d.identity_id[te].values; u=np.unique(ids); by={i:np.where(ids==i)[0] for i in u}; r=np.random.default_rng(0)
    v=[fn(*[x[k] for x in a]) for k in (np.concatenate([by[i] for i in r.choice(u,len(u))]) for _ in range(n))]
    return np.percentile(v,[2.5,97.5]).round(3)

print('sklearn',sklearn.__version__,'| rows train',tr.sum(),'test',te.sum())
# ---- regression (rows within +/-15%)
y=d.improvement_pct.values; ok=d.improvement_pct.between(-15,15).values; a,b=tr&ok,te&ok
d_all=d
print('\nREGRESSION')
g=search(GBR(random_state=0,early_stopping=False,categorical_features='from_dtype'),a,y,'r2')
l=linear(Ridge()).fit(XL[a],y[a])
for n,p in [('guess average',np.full(b.sum(),y[a].mean())),('linear',l.predict(XL[b])),('gradient boosting',g.predict(X[b]))]:
    print(f'  {n:18s} R2={r2_score(y[b],p):.3f} MAE={mae(y[b],p):.3f}')
# ---- classification (all rows)
c=(d.improvement_pct>0).astype(int).values
print('\nIMPROVED yes/no | share yes: train',c[tr].mean().round(3),'test',c[te].mean().round(3))
gc=search(GBC(random_state=0,early_stopping=False,categorical_features='from_dtype'),tr,c,'roc_auc')
lc=linear(LogisticRegression(max_iter=3000)).fit(XL[tr],c[tr])
yt=c[te]
for n,p in [('always yes',np.full(te.sum(),c[tr].mean())),('logistic',lc.predict_proba(XL[te])[:,1]),('gradient boosting',gc.predict_proba(X[te])[:,1])]:
    h=(p>=0.5).astype(int)
    print(f'  {n:18s} AUC={roc_auc_score(yt,p):.3f} acc={accuracy_score(yt,h):.3f} bal_acc={balanced_accuracy_score(yt,h):.3f} brier={brier_score_loss(yt,p):.3f} says_yes={h.mean():.2f}')
p=gc.predict_proba(X[te])[:,1]
print('  boosting AUC 95% interval',boot(roc_auc_score,yt,p))
q=pd.qcut(p,5,labels=False)
print('  actual improved share by predicted fifth',[round(float(yt[q==k].mean()),2) for k in range(5)])
imp=permutation_importance(gc,X[te],yt,scoring='roc_auc',n_repeats=10,random_state=0,n_jobs=-1)
print('  importance (AUC drop)',{k:round(float(v),3) for k,v in sorted(zip(X.columns,imp.importances_mean),key=lambda t:-t[1])})
