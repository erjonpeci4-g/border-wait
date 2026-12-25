-- Each test returns the rows that break it. A test marked STOP blocks publishing.
-- name: every reading has one row | STOP
select updated_at, crossing, direction, vehicle, count(*) from readings group by all having count(*) > 1;
-- name: no crossing is listed twice in one table | STOP
select block, crossing, direction, vehicle from parsed_readings group by all having count(*) > 1;
-- name: waits are between 0 and 720 minutes and not backwards | STOP
select * from readings where wait_min < 0 or wait_max > 720 or wait_min > wait_max;
-- name: every reading can be traced to a stored page and link | STOP
select * from readings where block is null or url is null;
-- name: no reading comes from the future | STOP
select * from readings where updated_at > first_seen + interval 10 minute;
-- name: the newest table holds all thirteen crossings in both directions, open or closed | STOP
select count(*) from (
    select crossing, direction from readings where vehicle = 'car' and updated_at = (select max(updated_at) from readings)
    union select crossing, direction from closures join blocks using (block)
    where vehicle = 'car' and accepted and updated_at = (select max(updated_at) from readings)
) having count(*) <> 26;
-- name: no fewer readings than last time | STOP
select n.readings, l.readings from (select count(*) readings from readings) n, last_publish l where n.readings < l.readings;
-- name: something was read in the last six hours | WARN
select max(fetched_at) from visits where source = 'mpb' having max(fetched_at) < now() - interval 6 hour or max(fetched_at) is null;
-- name: the ministry changed its table in the last twelve hours | WARN
select max(updated_at) from readings having max(updated_at) < now() - interval 12 hour;
