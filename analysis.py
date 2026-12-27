import duckdb, pandas as pd,numpy as np
from scipy import stats
from pathlib import Path
db=duckdb.connect()
for t in 'weekly orders matches sessions clicks campaigns restaurants calendar'.split():
 db.execute(f"create view {t} as from '../{t}.parquet'")
def sql(q):return db.execute(q).df()
answers=[]
for i,q in enumerate(open('answers.sql').read().strip().splitlines(),1):
 a=sql(q);print(i,a.values.tolist()); answers.append([i,open('../data/questions.md').read().splitlines()[i+1],a.to_json(orient='records'),q])
pd.DataFrame(answers,columns=['No','Question','Answer','SQL']).to_csv('answers.csv',index=False)
print(sql('select sum(clicks),sum(served),sum(delivered),sum(attempts),sum(attributed),sum(converted),sum(net),countif(attempts is null) from weekly'))
print(sql("select count(*) from clicks join campaigns using(campaign_id) where click_ts::date not between start_date and end_date"))
panel=sql('select city,early,w,sum(delivered) orders,sum(gmv) gmv,sum(spend) spend,sum(revenue) revenue from weekly group by all order by city,w')
panel.to_csv('panel.csv',index=False)
def contrast(df):
 a,b=[df.loc[df.early==x,'change'].to_numpy() for x in (True,False)]
 t=stats.ttest_ind(a,b,equal_var=False)
 ci=t.confidence_interval()
 return np.array([a.mean()-b.mean(),ci.low,ci.high]),t.pvalue
for m in ['orders','gmv']:
 wide=panel.pivot(index=['city','early'],columns='w',values=m)
 def test(change,scale=1):
  est,p=contrast(change.rename('change').reset_index())
  print(m,est*scale,'p',p)
  return est*scale
 test(wide.loc[:,1:8].apply(lambda x:np.polyfit(range(8),x,1)[0],axis=1))
 test(wide.loc[:,5:8].mean(axis=1)-wide.loc[:,1:4].mean(axis=1))
 test(wide.loc[:,9:15].mean(axis=1)-wide.loc[:,1:7].mean(axis=1),28)
 main=test(wide.loc[:,9:16].mean(axis=1)-wide.loc[:,1:8].mean(axis=1),32)
 if m=='orders': order_est=main[0]
 if m=='gmv':
  v=panel[panel.early & panel.w.between(9,16)].sum(numeric_only=True)
  print('spend',v.spend,'naive',v.revenue/v.spend,'iroas',main/v.spend)
funnel=sql("""with s as (select city,1+((date-date '2026-04-06')//7) w,sum(sessions) traffic from sessions group by all)
select city,w,traffic,orders,orders/traffic cvr,gmv/orders aov,gmv from panel join s using(city,w) order by city,w""")
funnel.to_csv('funnel.csv',index=False)
k=funnel[(funnel.city=='Kolkata') & (funnel.w.between(20,22))]
print(k.to_string(index=False))
a,b=k.iloc[0],k.iloc[1]
print('bridge',(b.traffic-a.traffic)*a.cvr*a.aov,b.traffic*(b.cvr-a.cvr)*a.aov,b.orders*(b.aov-a.aov))
issue=sql("""select 1+((order_ts::date-date '2026-04-06')//7) w,platform,app_version,payment_method,count(*) attempts,countif(status='payment_failed') failed,countif(status='delivered') delivered,sum(gmv) gmv,sum(items_value_inr) filter(where status='payment_failed') failed_basket from orders join restaurants r using(restaurant_id) where r.city='Kolkata' and w between 20 and 22 group by all order by all""")
issue.to_csv('incident.csv',index=False)
print(issue[issue.payment_method=='UPI'].to_string(index=False))
print(sql("select sum(delivered),sum(attempts),sum(attributed),sum(converted),sum(cancelled),sum(failed) from weekly").values)
print(sql("select * from calendar where city='Kolkata' and date between '2026-08-24' and '2026-08-30'"))
bad=issue.query("w==21 and app_version=='7.4.0' and payment_method=='UPI'").iloc[0]
peer=issue.query("w==21 and platform=='android' and app_version!='7.4.0' and payment_method=='UPI'").sum(numeric_only=True)
excess=bad.failed-bad.attempts*peer.failed/peer.attempts
print('excess failures and modeled loss',excess,excess*bad.failed_basket/bad.failed*peer.delivered/(peer.attempts-peer.failed))
# A monitoring rule with no look-ahead, minimum 100 attempts
alerts=sql("""with x as (select r.city,1+((order_ts::date-date '2026-04-06')//7) w,platform,app_version,payment_method,count(*) attempts,countif(status='payment_failed') failed,failed/attempts rate from orders join restaurants r using(restaurant_id) group by all)
select * from x where attempts>=100 and rate>0.1 order by rate desc""")
print(alerts.head());alerts.to_csv('alerts.csv',index=False)
import json
metrics='attempts gmv delivered cancelled failed net clicks spend converted attributed revenue served viewable'.split()
def cube(group):
 return sql('select '+group+','+','.join(f'coalesce(sum({m}),0) as {m}' for m in metrics)+' from weekly group by all order by all')
def compact(d):
 return [d.columns.tolist(),[[int(v) if isinstance(v,float) and v.is_integer() else v for v in row] for row in d.values.tolist()]]
data={'facts':compact(cube('city,cuisine,w')),'stores':compact(cube('restaurant_id,name,city,cuisine')),'traffic':compact(funnel[['city','w','traffic']]),'incident':compact(issue.assign(city='Kolkata')),'alerts':alerts.to_dict('records')}
data['study']=[['incremental_orders','incremental_gmv','iroas','customers','unbounded_customers'],[[order_est,main[0],main[0]/v.spend,*sql(answers[-1][-1]).values.tolist()[0]]]]
# Forecast next week's nationwide GMV with prequential calibration.
series=panel.groupby('w').gmv.sum()
base=series.rolling(4).mean().shift(1)
errors=(series-base).dropna().abs()
level=.90
half=np.sort(errors)[int(np.ceil((len(errors)+1)*level))-1]
pred=series.tail(4).mean()
print('forecast',pred,half,'mae',errors.mean(),'persistence mae',series.diff().abs().loc[5:].mean())
pd.DataFrame({'w':series.index,'actual':series,'forecast':base,'abs_error':errors}).to_csv('backtest.csv',index=False)
data['forecast']=[pred,pred-half,pred+half,errors.mean()]
# Keep the runtime query small by using a separate post-launch summary.
data['cohorts']=compact(sql("""select city,cuisine,if(advertiser,'Boost','No Boost') cohort,sum(gmv) gmv,sum(delivered) delivered from weekly where postlaunch group by all order by all"""))
data['monthly']=compact(sql("""with sales as (select city,cuisine,month(order_ts) mo,count(*) attempts,sum(gmv) gmv,countif(status='delivered') delivered,countif(status='cancelled') cancelled,countif(status='payment_failed') failed,sum(if(status='delivered',items_value_inr-discount_inr,0)) net from (select * exclude(city) from orders) join restaurants using(restaurant_id) group by all),
ads as (select city,cuisine,month(click_ts) mo,count(*) clicks,sum(cost_inr) spend from clicks join restaurants using(restaurant_id) group by all),
attr as (select city,cuisine,month(click_ts) mo,count(distinct click_id) converted,count(*) attributed,sum(gmv) revenue from matches join restaurants using(restaurant_id) group by all),
imp as (select city,cuisine,month(date) mo,sum(impressions) served,sum(viewable_impressions) viewable from '../data/ad_impressions.csv' join campaigns using(campaign_id) join restaurants using(restaurant_id) group by all)
select * from sales left join ads using(city,cuisine,mo) left join attr using(city,cuisine,mo) left join imp using(city,cuisine,mo) order by all""").fillna(0))
Path('../public.json').write_text(json.dumps(data,separators=(',',':')))
# Aggregate recent spend for a bounded reallocation scenario.
recent=panel.query("w>=23").groupby('city')[['spend','revenue']].sum()
recent['ratio']=recent.revenue/recent.spend
recent=recent.sort_values('ratio')
print(recent)
data['budget']=recent.reset_index().values.tolist()
Path('../public.json').write_text(json.dumps(data,separators=(',',':')))
