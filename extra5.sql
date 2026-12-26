insert into basket5 values(10,1,6,'北','茶',5,0,'paid'),(11,8,2,'南','果',80,0,'paid'),(12,9,1,'东','米',150,30,'paid'),(13,9,5,'东','果',60,0,'paid'),(14,10,3,'北','米',20,15,'cancel');
insert into returns5 values(11,10),(11,70),(12,50);
insert into cohort5 values(8,'搜索',3),(9,'广告',9),(10,'搜索',10);
insert into log5 values(8,3),(8,3),(8,5),(8,6),(8,7),(8,10),(9,10),(10,10);
insert into touch5 values (6,7,2,'view'),(6,7,4,'click'),(6,7,7,'pay'),(6,7,8,'click'),(2,8,9,'view'),(2,8,11,'click'),(2,8,13,'pay');
insert into exp5 values(8,'B','web',1,1),(8,'B','web',1,1),(9,'A','web',0,0),(10,'B','web',0,0),(10,'A','web',0,0);
insert into spend5 values (8,8),(9,17),(10,2);
insert into shop5 select '上海',x,d,20,1,10 from range(5,7) t(x) cross join range(1,8) u(d);
insert into jobs5 values(9,'DA','杭',2,4,6,9),(10,'BA','沪',6,6,7,7),(11,'DA','沪',1,null,null,null);
-- Counterexamples for missing activity, event ties, late clicks and duplicated payments.
insert into cohort5 values (11,'自然',3);
insert into touch5 values (7,9,18,'view'),(8,10,11,'view'),(8,10,11,'pay'),(8,10,12,'click'),(8,10,13,'pay');
insert into exp5 values (11,'B','ios',1,0);
insert into spend5 values (11,9);
insert into shop5 select '上海',7,d,25,if(d=3,1,3),if(d=3,10,30) from range(1,8) u(d);
insert into jobs5 values (12,'BA','杭',2,3,4,null),(13,'BA','杭',1,1,2,3),(14,'DA','杭',4,null,null,null);
