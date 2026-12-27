"""Run after analysis.py. Placebo label permutations are diagnostics, not randomized assignment."""
import pandas as pd
import numpy as np
from itertools import combinations
p=pd.read_csv('panel.csv')
rows=[]
for metric in ['orders','gmv']:
 y=p.pivot(index='city',columns='w',values=metric)
 treated=set(p.loc[p.early,'city'])
 d=y.loc[:,9:16].mean(axis=1)-y.loc[:,1:8].mean(axis=1)
 def diff(s,series=d):
  z=series.index.isin(s)
  return series[z].mean()-series[~z].mean()
 obs=diff(treated)
 perm=np.array([diff(s) for s in combinations(d.index,4)])
 print(metric,obs,'two-sided label placebo',np.mean(abs(perm)>=abs(obs)-1e-8))
 loo=[diff(treated,d.drop(c))*32 for c in d.index]
 print('standardized leave-one-city-out',min(loo),max(loo))
 for w in range(1,17):
  a=y.loc[y.index.isin(treated),w].mean()
  b=y.loc[~y.index.isin(treated),w].mean()
  rows.append([metric,w,a,b,a-b])
pd.DataFrame(rows,columns=['metric','week','early_avg','late_avg','gap']).to_csv('trends.csv',index=False)
