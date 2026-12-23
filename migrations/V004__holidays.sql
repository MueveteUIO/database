-- On a holiday the buses keep the hours of a Sunday, and there is no rush hour.

-- Holidays of Quito: the national ones, on the day the law moves them to, and
-- the one of the city. Same rule as isHoliday in the app.
create function network.is_holiday(day date) returns boolean
language plpgsql immutable as $$
declare
  y      int := extract(year from day);
  -- Easter (Meeus, Jones and Butcher).
  a      int := y % 19;
  b      int := y / 100;
  c      int := y % 100;
  h      int := (19 * a + b - b / 4 - (b - (b + 8) / 25 + 1) / 3 + 15) % 30;
  l      int := (32 + 2 * (b % 4) + 2 * (c / 4) - h - c % 4) % 7;
  n      int := h + l - 7 * ((a + 11 * h + 22 * l) / 451) + 114;
  easter date := make_date(y, n / 31, n % 31 + 1);
  souls  date := make_date(y, 11, 2);
begin
  return day in (make_date(y, 1, 1), make_date(y, 12, 25),
                 easter - 48, easter - 47, easter - 2)
    -- Tuesday rests on Monday; Wednesday and Thursday, on Friday; Saturday, on
    -- Friday; and Sunday, on Monday.
    or exists (
      select from unnest(array[make_date(y, 5, 1), make_date(y, 5, 24), make_date(y, 8, 10),
                               make_date(y, 10, 9), make_date(y, 12, 6)]) d
      where day = d + (array[0, -1, 2, 1, 0, -1, 1])[extract(isodow from d)::int])
    -- 2 and 3 November move together.
    or day = souls + (array[0, -1, 1, 0, -1, -1, 1])[extract(isodow from souls)::int]
    or day = souls + (array[1, 0, 2, 1, 0, 2, 2])[extract(isodow from souls)::int];
end $$;

-- Same rules as Schedule.isOperating and Headway.isPeak in the app.
create or replace function network.operates(schedule jsonb, at timestamptz) returns boolean
language plpgsql immutable as $$
declare
  local_day timestamp := at at time zone 'America/Guayaquil';
  minute    int := network.minute_of_day(at);
  day       date;
  w         jsonb;
  opens     int;
  closes    int;
begin
  for back in 0..1 loop
    day := local_day::date - back;
    w := case
      when extract(isodow from day) = 7 or network.is_holiday(day) then schedule -> 'sunday'
      when extract(isodow from day) = 6 then schedule -> 'saturday'
      else schedule -> 'weekday' end;
    continue when w is null or jsonb_typeof(w) <> 'object';
    opens  := split_part(w ->> 'start', ':', 1)::int * 60 + split_part(w ->> 'start', ':', 2)::int;
    closes := split_part(w ->> 'end', ':', 1)::int * 60 + split_part(w ->> 'end', ':', 2)::int;
    if closes <= opens then closes := closes + 1440; end if;
    if minute + back * 1440 between opens and closes then return true; end if;
  end loop;
  return false;
end $$;

create or replace function network.headway_min(l network.line, at timestamptz) returns numeric
language sql immutable
return case
  when extract(isodow from at at time zone 'America/Guayaquil') < 6
   and not network.is_holiday((at at time zone 'America/Guayaquil')::date)
   and (network.minute_of_day(at) between 360 and 539
     or network.minute_of_day(at) between 990 and 1169)
  then l.headway_peak_min else l.headway_off_min end;

revoke execute on function network.is_holiday(date) from public;

-- A day without service is null in the schedule, and it has to reach the
-- clients: a missing day means another thing to them.
create or replace function network.bundle() returns jsonb language sql stable
begin atomic
  select jsonb_build_object(
    'meta', (select meta from network.release order by imported_at desc limit 1),
    'fares', (
      select jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
        'mode', mode, 'integratesWith', to_jsonb(integrates_with),
        'full', full_cents / 100.0, 'reduced', reduced_cents / 100.0,
        'notes', notes,
        'validFrom', lower(valid), 'validUntil', upper(valid) - 1,
        'confirmed', case when confirmed then null else false end)) order by ord)
      from network.fare),
    'stops', (
      select jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
        'id', id, 'name', name, 'parish', parish, 'modes', to_jsonb(modes),
        'lat', st_y(position::geometry), 'lng', st_x(position::geometry))) order by ord)
      from network.stop where active),
    'lines', (
      select jsonb_agg(l.details || jsonb_strip_nulls(jsonb_build_object(
        'id', l.id, 'mode', l.mode, 'oneWay', l.one_way, 'verified', l.verified,
        'headwayMin', jsonb_build_object('peak', l.headway_peak_min, 'offPeak', l.headway_off_min),
        'avgSpeedKmh', l.avg_speed_kmh,
        'stopIds', (select jsonb_agg(stop_id order by seq)
                    from network.line_stop where line_id = l.id),
        'shape', (select jsonb_agg(jsonb_build_array(st_y(d.geom), st_x(d.geom)) order by d.path)
                  from st_dumppoints(l.shape) d)))
        || jsonb_build_object('schedule', l.schedule) order by l.ord)
      from network.line l where l.active));
end;
