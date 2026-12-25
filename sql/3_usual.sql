-- What the ministry usually reported at this crossing, by season and part of the day (cars only).
create or replace table usual as
select crossing, direction, season,
       (hour(local_time) // 3) * 3 as from_hour,
       count(*) as readings,
       count(distinct local_time::date) as days,
       quantile_disc(wait_max, 0.5) as median_max,
       quantile_disc(wait_max, 0.9) as p90_max,
       max(wait_max) as longest,
       avg((wait_max >= 20)::int) as share_20,
       avg((wait_max >= 60)::int) as share_60
from readings join days on days.day = local_time::date
where vehicle = 'car'
group by all;
