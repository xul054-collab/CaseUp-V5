-- 独立模拟场景。w=0 基期，1 对比期。金额单位为元。
create table traffic as select * from (values(0,100000),(1,98000)) t(w,sessions);
create table orders as
select w,i oid,case when w=1 and i<=2000 then 'B' else 'A' end ver,100 amount
from range(1,10001) r(i) cross join range(2) t(w) where w=0 or i<=9800;
-- 订单键为 (w,oid)，支付尝试可能重复，elapsed_h 为下单后小时数
create table attempts as
select w,oid,1 elapsed_h,case when (w=0 and oid<=8000) or (w=1 and (oid<=1120 or oid between 2001 and 8240)) then 1 else 0 end ok from orders
union all select 1,1,2,1 union all select 1,1200,25,1;
-- 已满 7 天的注册分组。d7 是第七个自然日回访人数
create table cohort as select * from (values
(0,'自然',800,320),(0,'付费',200,20),(1,'自然',400,160),(1,'付费',600,60)) t(w,channel,signups,d7);
-- 调整前身份锁组，每人每周一行，含零单。margin 未计运费、配送成本和补贴
create table panel as select w,uid,uid<=50 member,
case when uid%5=0 then 0 when w=1 and uid>50 then 1 else 2 end n,
case when member or w=0 then 65 when uid%2=0 then 79 else 69 end basket,
n*(case when w=1 then 13 else 12 end) margin,
if(member or basket>=if(w=1,79,59),0,n*6) freight,n*5 delivery,n*2 subsidy
from range(1,101) r(uid) cross join range(2) t(w);
-- 去年与今年同月，日历汇总。closed 全月闭店，near 附近新开竞店
create table shops as select w,store,(store=1 and w=1) closed,store between 2 and 4 near_rival,
case when closed then 0 when near_rival and w=1 then 8000 else 10000 end visits,
case when closed then 0 when near_rival and w=1 then (case when store=2 then 800 else 700 end) else 1000 end tickets,
tickets*100 revenue from range(1,31) r(store) cross join range(2) t(w);
-- 净销售额与已含损耗的成本，不另扣促销
create table items as select * from (values
(0,'食品','梨',300,210),(0,'食品','桃',300,210),(0,'饮料','茶',400,320),
(1,'食品','梨',250,180),(1,'食品','桃',250,180),(1,'饮料','茶',500,400)) t(w,category,sku,sales,cost);
create view procurement as select *,if(category='食品','甲','乙') supplier,
category='饮料' and w=1 promo,0.01 loss_rate,cost/sales-0.01 purchase_ratio from items;
create view segment as select *,if(ver='B','Android',if(oid%2=0,'iOS','小程序')) platform from orders;
create view weather as select *,if(w=0,4,8) rainy_days,if(near_rival and w=1,1,null) rival_open_day from shops;
-- 独立 SQL 小样本，d 为模拟日序号，0 是周一。观察截止第 34 日结束
create table users as select * from (values (1,0),(2,0),(3,7),(4,34)) t(uid,reg);
create table activity as select * from (values (1,1),(1,1),(1,7),(1,14),(1,28),(2,8),(3,15)) t(uid,d);
create table sales as select * from (values (1,1,1,30),(2,1,28,100),(3,1,30,90),(4,2,4,40),(5,3,32,60)) t(oid,uid,d,amount);
create table lines as select * from (values (1,'茶',30),(2,'茶',30),(2,'茶',20),(2,'果',50),(3,'果',90),(4,'茶',40),(5,'茶',60)) t(oid,category,amt);
create table daily as select if(store<=4,'沪','杭') city,store,d,if(d=3,0,store*10+d) revenue from range(1,7) a(store) cross join range(7) b(d);
create table funnel as select * from (values (1,0,1,2,3),(2,0,1,2,null),(3,0,1,null,null),(4,0,null,null,null),(5,1,0,2,3)) t(sid,visit,cart,placed,paid);
-- V2 独立样本。两个完整周，买家按周去重
create table trade as select * from (values (1,21,30),(1,23,70),(2,25,60),(3,27,80),(1,28,120),(2,30,80)) t(uid,d,amount);
create table visits as select * from (values (1,0,'A',1),(1,0,'A',1),(2,0,'A',0),(3,0,'B',1),(4,1,'B',1),(5,1,'A',0),(6,1,'B',0)) t(uid,d,arm,bought);
create table refunds as select * from (values (2,10),(2,5),(4,40)) t(oid,refund);
-- V3 模拟订单。m 为从 1 开始连续编号的自然月。
create table checkout as select * from (values
(1,1,1,31,20,'paid'),(2,1,1,31,50,'cancelled'),(3,1,2,1,100,'paid'),
(4,2,1,1,50,'paid'),(5,2,1,31,50,'paid'),(6,2,1,31,50,'paid'),
(7,3,1,5,50,'paid'),(8,3,3,5,50,'paid')) t(oid,uid,m,d,amount,status);
-- V4 独立模拟样本
create table acquisition as select * from (values (1,'A',2,1),(2,'A',3,0),(3,'B',34,0),(4,'B',1,1)) t(uid,channel,reg,returned);
create table outlets as select * from (values (1,0,1,90),(1,1,1,80),(2,0,1,60),(2,1,0,0),(3,1,1,100)) t(store,w,opened,gmv);
create table campaign as select * from (values ('a',120,70,30,25),('b',80,40,10,5),('a',60,45,10,10)) t(sku,gmv,cost,coupon,shipping);
create table parcels as select * from (values (1,'东',2,2),(2,'东',3,null),(3,'西',4,5),(4,'西',8,null),(5,'南',8,6)) t(oid,hub,promised,delivered);
create table trial as select * from (values (1,'A',1,1),(1,'A',1,1),(2,'A',0,1),(3,'B',1,0),(4,'B',1,1)) t(uid,arm,clicked,retained);
create table rebuy as select * from (values (1,1),(1,31),(2,2),(2,2),(3,3),(3,34),(4,5),(4,6)) t(uid,d);
create table notes as select * from (values (1,'新',100,700),(2,'新',10,250),(3,'老',100,1350),(4,'老',0,0)) t(author,kind,views,seconds);
create table rides as select * from (values ('东',17,10,7),('东',18,20,15),('西',18,10,7),('西',19,10,6),('南',20,80,0)) t(zone,h,requested,accepted);

