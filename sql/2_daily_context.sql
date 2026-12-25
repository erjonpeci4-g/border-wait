-- What kind of day it was. "Season" is the diaspora's calendar, not the weather's.
create or replace table days as
select d::date as day,
       isodow(d) as weekday,
       coalesce(s.DE, 0) as de, coalesce(s.CH, 0) as ch, coalesce(s.AT, 0) as at_,
       (coalesce(s.DE, 0) + coalesce(s.CH, 0) + coalesce(s.AT, 0)) / 3 as abroad_free,
       case when (month(d) = 7 and day(d) >= 10) or month(d) = 8 then 'summer'
            when (month(d) = 12 and day(d) >= 18) or (month(d) = 1 and day(d) <= 10) then 'new-year'
            else 'normal' end as season
from generate_series(date '2016-01-01', date '2027-12-31', interval 1 day) g(d)
left join school_breaks s on s.day = d::date;
