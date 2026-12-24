-- The Trolebús, the Ecovía and their feeders have holidays of their own: on a
-- Tuesday, a Friday or a Saturday they run Saturday's service, and on New
-- Year's Day they start at 08:00. Their schedule says so with "cityHolidays".
-- The other lines keep the hours of a Sunday.

-- Same rules as Schedule.windowFor in the app.
create or replace function network.operates(schedule jsonb, at timestamptz) returns boolean
language plpgsql immutable as $$
declare
  local_day timestamp := at at time zone 'America/Guayaquil';
  minute    int := network.minute_of_day(at);
  city      boolean := coalesce((schedule ->> 'cityHolidays')::boolean, false);
  day       date;
  new_year  boolean;
  w         jsonb;
  opens     int;
  closes    int;
begin
  for back in 0..1 loop
    day := local_day::date - back;
    new_year := extract(doy from day) = 1;
    w := schedule -> case
      when extract(isodow from day) = 7 then 'sunday'
      when network.is_holiday(day) then
        case when city and not new_year and extract(isodow from day) in (2, 5, 6)
          then 'saturday' else 'sunday' end
      when extract(isodow from day) = 6 then 'saturday'
      else 'weekday' end;
    continue when w is null or jsonb_typeof(w) <> 'object';
    opens  := split_part(w ->> 'start', ':', 1)::int * 60 + split_part(w ->> 'start', ':', 2)::int;
    closes := split_part(w ->> 'end', ':', 1)::int * 60 + split_part(w ->> 'end', ':', 2)::int;
    if closes <= opens then closes := closes + 1440; end if;
    if city and new_year then opens := greatest(opens, 480); end if;
    if minute + back * 1440 between opens and closes then return true; end if;
  end loop;
  return false;
end $$;
