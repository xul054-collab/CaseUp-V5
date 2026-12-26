-- S32-S43
create table basket5 as select * from (values
(1,1,1,'北','茶',100,10,'paid'),(2,1,1,'北','果',60,0,'paid'),(3,1,4,'北','果',40,5,'cancel'),(4,2,2,'南','茶',80,0,'paid'),(5,2,4,'南','米',70,5,'paid'),(6,3,2,'北','茶',100,10,'paid'),(7,4,3,'南','米',25,0,'cancel'),(8,3,4,'北','茶',50,0,'paid'),(9,5,5,'南','米',40,10,'paid')) t(oid,uid,d,region,sku,price,coupon,state);
create table returns5 as select * from (values(1,20),(1,5),(5,65),(9,5)) t(oid,amt);
-- S44-S55
create table cohort5 as select * from (values (1,'广告',0),(2,'广告',1),(3,'自然',0),(4,'自然',4),(5,'自然',8),(6,'广告',10),(7,'自然',2)) t(uid,channel,reg);
create table log5 as select * from (values(1,0),(1,1),(1,1),(1,2),(1,5),(1,7),(2,1),(2,3),(2,8),(3,1),(3,2),(3,3),(3,4),(3,9),(5,8),(5,9),(6,10),(7,5),(7,6)) t(uid,d);
-- S56-S66
create table touch5 as select * from (values (1,1,0,'view'),(1,1,1,'click'),(1,1,1,'click'),(1,1,4,'pay'),(1,2,12,'view'),(2,3,2,'view'),(2,3,5,'pay'),(2,3,7,'click'),(3,4,1,'view'),(3,4,2,'click'),(3,4,9,'pay'),(3,4,10,'pay'),(4,5,0,'view'),(4,5,4,'view'),(5,6,3,'view'),(5,6,3,'click')) t(uid,sid,minute_no,action);
-- S67-S77
create table exp5 as select * from (values(1,'A','ios',1,0),(1,'A','ios',1,0),(2,'A','ios',0,0),(3,'B','ios',1,1),(4,'B','web',1,0),(5,'A','web',1,1),(6,'B','ios',0,0),(7,'A','web',1,0),(7,'B','web',1,0)) t(uid,arm,os,clicked,bought);
create table spend5 as select * from (values(1,8),(1,2),(2,1),(3,10),(4,3),(5,5),(6,4),(7,12)) t(uid,cost);
-- S78-S89
create table shop5 as select city,store,d,case when d=3 and store=1 then 0 else 10*store+if(d%3=0,10,0) end visitors,
if(d=3 and store=1,0,store+d%3) deals,if(d=3 and store=1,0,(store+d%3)*10) revenue
from (values('杭州',1),('杭州',2),('北京',3),('北京',4)) t(city,store) cross join range(1,8) u(d);
-- S90-S100
create table jobs5 as select * from (values(1,'DA','沪',1,2,4,6),(2,'BA','沪',1,null,null,null),(3,'DA','京',2,4,null,null),(4,'BA','京',3,4,6,null),(5,'DA','沪',4,5,7,9),(6,'BA','京',4,5,6,7),(7,'DA','京',5,null,null,null),(8,'BA','沪',9,10,null,null)) t(id,role_name,city,sent,screen,interview,offer_day);
