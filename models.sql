CREATE TABLE restaurants AS SELECT *, city in ('Bengaluru','Hyderabad','Pune','Chennai') early,
if(early,DATE '2026-06-01',DATE '2026-07-27') launched FROM '../data/restaurants.csv';
CREATE TABLE campaigns AS FROM '../data/campaigns.csv';
CREATE TABLE calendar AS FROM '../data/calendar.csv';
CREATE TABLE sessions AS FROM '../data/sessions.csv';
CREATE TABLE impressions AS FROM '../data/ad_impressions.csv';
CREATE TABLE clicks AS SELECT * REPLACE(cost_inr::DECIMAL(12,2) AS cost_inr) FROM '../data/ad_clicks.csv';
CREATE TABLE raw_orders AS FROM '../data/orders.csv';
CREATE TABLE orders AS SELECT *, if(status='delivered',items_value_inr,0) gmv
FROM raw_orders QUALIFY row_number() OVER(PARTITION BY order_id ORDER BY customer_id NULLS LAST,order_ts)=1;
CREATE MACRO wk(d) AS 1+((d::date-DATE '2026-04-06')//7);
CREATE TABLE matches AS
SELECT o.order_id,c.click_id,c.customer_id,c.restaurant_id,c.click_ts,o.order_ts,o.gmv
FROM orders o JOIN clicks c USING(restaurant_id,customer_id)
WHERE o.status='delivered' AND o.order_ts>=c.click_ts AND o.order_ts<c.click_ts+INTERVAL 24 HOUR
QUALIFY row_number() OVER(PARTITION BY order_id ORDER BY click_ts DESC,click_id DESC)=1;
CREATE TABLE weekly AS
WITH sales AS (SELECT restaurant_id,wk(order_ts) w,count(*) attempts,sum(gmv) gmv,
countif(status='delivered') delivered,countif(status='cancelled') cancelled,countif(status='payment_failed') failed,
sum(if(status='delivered',items_value_inr-discount_inr,0)) net FROM orders GROUP BY ALL),
ads AS (SELECT restaurant_id,wk(click_ts) w,count(*) clicks,sum(cost_inr) spend FROM clicks GROUP BY ALL),
attr AS (SELECT restaurant_id,wk(click_ts) w,count(distinct click_id) converted,count(*) attributed,sum(gmv) revenue FROM matches GROUP BY ALL),
views AS (SELECT restaurant_id,wk(date) w,sum(impressions) served,sum(viewable_impressions) viewable FROM impressions JOIN campaigns USING(campaign_id) GROUP BY ALL)
SELECT r.restaurant_id,r.name,r.city,r.cuisine,r.early,w,w>=wk(launched) postlaunch,
r.restaurant_id IN (SELECT restaurant_id FROM clicks) advertiser,
attempts,gmv,delivered,cancelled,failed,net,coalesce(clicks,0) clicks,coalesce(spend,0) spend,coalesce(converted,0) converted,coalesce(attributed,0) attributed,coalesce(revenue,0) revenue,coalesce(served,0) served,coalesce(viewable,0) viewable
FROM restaurants r CROSS JOIN range(1,27) t(w) LEFT JOIN sales USING(restaurant_id,w)
LEFT JOIN ads USING(restaurant_id,w) LEFT JOIN attr USING(restaurant_id,w) LEFT JOIN views USING(restaurant_id,w);
