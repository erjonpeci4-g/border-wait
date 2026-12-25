-- One row per crossing, direction, vehicle and ministry time stamp.
-- The same table is seen many times (repeats) and archive copies arrive years late, in any order:
-- the key is the ministry's own time stamp, so neither changes the result.
create or replace table readings as
with seen as (
    select b.updated_at, r.crossing, r.direction, r.vehicle, r.wait_min, r.wait_max, r.queue_m,
           v.block, v.url, v.source, v.fetched_at,
           min(v.fetched_at) over w as first_seen,
           max(v.fetched_at) over w as last_seen,
           count(*) over w as times_seen
    from parsed_readings r
    join blocks b using (block)
    join visits v using (block)
    where b.accepted
    window w as (partition by b.updated_at, r.crossing, r.direction, r.vehicle)
)
select * exclude (fetched_at),
       timezone('Europe/Belgrade', updated_at) as local_time
from seen
-- two different tables under one time stamp: the one fetched last is the correction
qualify row_number() over (partition by updated_at, crossing, direction, vehicle order by fetched_at desc, block) = 1;
