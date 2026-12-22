-- What riders tell each other. Nothing here identifies a person: contributor is
-- a hash the API salts with a secret and the day, so the same phone cannot be
-- followed from one day to the next. Rides carry no coordinates and no hour.

create schema live;
comment on schema live is 'Reports, alerts and learned times. Anonymous by design.';

create table live.report_kind (
  id           text primary key,
  lasts        interval not null,
  -- True when it proves that a vehicle of the line was there.
  saw_the_bus  boolean  not null default false
);
insert into live.report_kind (id, lasts, saw_the_bus) values
  ('paso_bus',    '30 minutes', true),
  ('lleno',       '20 minutes', true),
  ('no_pasa',     '90 minutes', false),
  ('demora',      '45 minutes', false),
  ('desvio',      '4 hours',    false),
  ('trafico',     '45 minutes', false),
  ('accidente',   '90 minutes', false),
  ('via_cerrada', '3 hours',    false),
  ('inseguridad', '1 hour',     false),
  ('otro',        '1 hour',     false);

create table live.report (
  id          uuid primary key default uuidv7(),
  kind        text not null references live.report_kind,
  line_id     text references network.line,
  stop_id     text references network.stop,
  position    geography(point, 4326) not null,
  -- "No está pasando": minutes the rider had been waiting.
  waited_min  int check (waited_min between 1 and 240),
  reported_at timestamptz not null default now(),
  expires_at  timestamptz not null,
  contributor bytea not null check (length(contributor) = 32),
  check (kind <> 'no_pasa' or (line_id is not null and waited_min is not null))
);
create index report_position_idx on live.report using gist (position);
create index report_line_idx on live.report (line_id, reported_at desc);
create index report_contributor_idx on live.report (contributor, reported_at desc);

create table live.alert (
  id         uuid primary key default uuidv7(),
  title      text not null check (length(title) between 5 and 120),
  body       text not null check (length(body) <= 600),
  during     tstzrange not null,
  line_ids   text[] not null default '{}',
  modes      text[] not null default '{}',
  -- An alert nobody can check is a rumour.
  source_url text not null check (source_url like 'https://%')
);
create index alert_during_idx on live.alert using gist (during);

create table live.ride (
  line_id        text not null references network.line,
  bucket         text not null check (bucket ~ '^(lab|sab|dom)\.[a-z-]+$'),
  on_day         date not null,
  planned_s      int  not null check (planned_s between 60 and 14400),
  observed_s     int  not null check (observed_s between planned_s / 4 and planned_s * 4),
  planned_wait_s int  check (planned_wait_s >= 30),
  waited_s       int  check (waited_s between 0 and planned_wait_s * 6),
  contributor    bytea not null check (length(contributor) = 32),
  -- One phone, one vote per line, day and time of day.
  primary key (line_id, bucket, on_day, contributor),
  check ((planned_wait_s is null) = (waited_s is null))
);
create index ride_day_idx on live.ride (on_day);

create function network.minute_of_day(at timestamptz) returns int
language sql immutable
return extract(hour from at at time zone 'America/Guayaquil') * 60
     + extract(minute from at at time zone 'America/Guayaquil');

-- Same rules as Schedule.isOperating and Headway.isPeak in the app.
create function network.operates(schedule jsonb, at timestamptz) returns boolean
language plpgsql immutable as $$
declare
  local_day timestamp := at at time zone 'America/Guayaquil';
  minute    int := network.minute_of_day(at);
  w         jsonb;
  opens     int;
  closes    int;
begin
  for back in 0..1 loop
    w := schedule -> case extract(isodow from local_day - make_interval(days => back))
                       when 6 then 'saturday' when 7 then 'sunday' else 'weekday' end;
    continue when w is null or jsonb_typeof(w) <> 'object';
    opens  := split_part(w ->> 'start', ':', 1)::int * 60 + split_part(w ->> 'start', ':', 2)::int;
    closes := split_part(w ->> 'end', ':', 1)::int * 60 + split_part(w ->> 'end', ':', 2)::int;
    if closes <= opens then closes := closes + 1440; end if;
    if minute + back * 1440 between opens and closes then return true; end if;
  end loop;
  return false;
end $$;

create function network.headway_min(l network.line, at timestamptz) returns numeric
language sql immutable
return case
  when extract(isodow from at at time zone 'America/Guayaquil') < 6
   and (network.minute_of_day(at) between 360 and 539
     or network.minute_of_day(at) between 990 and 1169)
  then l.headway_peak_min else l.headway_off_min end;

-- Is this bus running right now?
--
-- Two hypotheses, by Bayes. If the line runs, waiting w minutes without a bus
-- has probability exp(-w/m), where m = H/2·(1 + CV²) is the expected wait for a
-- headway H. If it does not run, the wait explains itself. Riders waiting at the
-- same time see the same gap, so only the longest wait counts as evidence; the
-- others count as witnesses, and one alone never declares a line stopped.
-- A sighting clears every earlier wait.
create function live.line_status(p_line text, at timestamptz default now())
returns table (status text, probability numeric, last_seen timestamptz, witnesses int)
language plpgsql stable as $$
declare
  l       network.line;
  cv      numeric;
  mean    numeric;
  prior   numeric;
  longest int;
begin
  select * into l from network.line where id = p_line and active;
  if not found then return; end if;
  probability := null; witnesses := 0;

  select max(r.reported_at) into last_seen
  from live.report r join live.report_kind k on k.id = r.kind
  where r.line_id = p_line and k.saw_the_bus
    and r.reported_at between at - interval '3 hours' and at;

  if not network.operates(l.schedule, at) then
    status := 'fuera_de_horario'; return next; return;
  end if;

  select headway_cv into cv from network.mode where id = l.mode;
  mean  := network.headway_min(l, at) / 2 * (1 + cv * cv);
  -- Before anybody says anything. Lines nobody has verified are doubted more.
  prior := case when l.verified then 0.02 else 0.05 end;

  select count(distinct r.contributor), max(r.waited_min) into witnesses, longest
  from live.report r
  where r.line_id = p_line and r.kind = 'no_pasa'
    and r.expires_at > at and r.reported_at <= at
    and (last_seen is null or r.reported_at > last_seen);

  if longest is not null then
    probability := round(prior / (prior + (1 - prior) * exp(-longest / mean)), 2);
  end if;
  status := case
    when witnesses >= 2 and probability >= 0.7 then 'posible_corte'
    when last_seen > at - make_interval(mins => (2 * network.headway_min(l, at))::int) then 'pasando'
    else 'sin_noticias' end;
  return next;
end $$;

-- What the city learned about each line in the last 60 days. Published only
-- with 5 contributions or more. The median resists a few absurd rides; waits
-- use the mean, because that is what a rider can expect to wait.
create view live.line_time as
select line_id, bucket, count(*)::int as rides,
       round(exp(percentile_cont(0.5) within group (
         order by ln(observed_s::float8 / planned_s)))::numeric, 3) as ride_factor,
       case when count(waited_s) >= 5
         then round(avg(waited_s::numeric / planned_wait_s), 3) end as wait_factor
from live.ride
where on_day > current_date - 60
group by line_id, bucket
having count(*) >= 5;
