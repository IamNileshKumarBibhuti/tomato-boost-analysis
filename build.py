import duckdb, pathlib
db=duckdb.connect()
db.execute(open('models.sql').read())
for x in ['orders order_id','clicks click_id','restaurants restaurant_id','campaigns campaign_id','calendar city,date','sessions city,date,platform,app_version','impressions campaign_id,date','weekly restaurant_id,w','matches order_id']:
 t,k=x.split()
 assert db.execute(f"select count(*)=count(distinct ({k})) and count(*)=count(*) filter(where "+' and '.join(c+' is not null' for c in k.split(','))+f') from {t}').fetchone()[0],x
for x in ['orders restaurants restaurant_id','campaigns restaurants restaurant_id','clicks campaigns campaign_id,restaurant_id','impressions campaigns campaign_id','sessions calendar city,date']:
 a,b,k=x.split()
 assert not db.execute(f'select * from {a} anti join {b} using({k})').fetchone(),x
assert db.execute('select sum(gmv) from weekly').fetchone()==db.execute('select sum(gmv) from orders').fetchone()
assert db.execute('select sum(spend) from weekly').fetchone()==db.execute('select sum(cost_inr) from clicks').fetchone()
if __name__=='__main__':
 for t in ('weekly','orders','matches','sessions','clicks','campaigns','restaurants','calendar'):
  db.execute(f"copy {t} to '../{t}.parquet' (format parquet)")
