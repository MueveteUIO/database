-- What the API may do, and nothing else. The login user of each environment is
-- created outside the migrations and only joins this role.

do $$ begin
  if not exists (select from pg_roles where rolname = 'muevete_api') then
    create role muevete_api nologin;
  end if;
end $$;

-- Reports without the contributor column.
create function live.reports_near(lat float8, lng float8, radius_m int,
                                  at timestamptz default now())
returns table (id uuid, kind text, line_id text, stop_id text, lat float8, lng float8,
               reported_at timestamptz, expires_at timestamptz)
language sql stable security definer set search_path = '' as $$
  select r.id, r.kind, r.line_id, r.stop_id,
         public.st_y(r.position::public.geometry), public.st_x(r.position::public.geometry),
         r.reported_at, r.expires_at
  from live.report r
  where r.expires_at > $4 and r.reported_at <= $4
    and public.st_dwithin(r.position, public.st_makepoint($2, $1)::public.geography,
                          least($3, 20000))
  order by r.reported_at desc
  limit 300;
$$;

-- Saves a report. A repeated tap returns the first one instead of a second vote,
-- and a phone that floods is refused.
create function live.submit_report(
  p_kind text, p_lat float8, p_lng float8, p_contributor bytea,
  p_line text default null, p_stop text default null, p_waited_min int default null)
returns uuid
language plpgsql security definer set search_path = '' as $$
declare
  found_id uuid;
begin
  -- One request at a time per contributor, or two taps would both pass the checks.
  perform pg_advisory_xact_lock(hashtextextended(encode(p_contributor, 'hex'), 0));

  if not public.st_dwithin(public.st_makepoint(p_lng, p_lat)::public.geography,
                           public.st_makepoint(-78.49, -0.19)::public.geography, 45000) then
    raise exception 'outside Quito' using errcode = 'MU001';
  end if;

  select r.id into found_id from live.report r
  where r.contributor = p_contributor and r.kind = p_kind
    and r.line_id is not distinct from p_line
    and r.reported_at > now() - interval '10 minutes'
  limit 1;
  if found_id is not null then return found_id; end if;

  if (select count(*) from live.report r
      where r.contributor = p_contributor
        and r.reported_at > now() - interval '1 hour') >= 12 then
    raise exception 'too many reports' using errcode = 'MU002';
  end if;

  insert into live.report (kind, line_id, stop_id, position, waited_min, expires_at, contributor)
  select k.id, p_line, p_stop, public.st_makepoint(p_lng, p_lat)::public.geography,
         p_waited_min, now() + k.lasts, p_contributor
  from live.report_kind k where k.id = p_kind
  returning id into found_id;
  if found_id is null then
    raise exception 'unknown kind of report' using errcode = 'MU003';
  end if;
  return found_id;
end $$;

-- Removes what is no longer needed. Run it daily.
create function live.purge() returns void
language sql security definer set search_path = '' as $$
  delete from live.report where expires_at < now() - interval '30 days';
  delete from live.ride where on_day < current_date - 120;
$$;

alter function live.line_status(text, timestamptz) security definer set search_path = network, live, pg_temp;

revoke execute on all functions in schema network, live from public;
grant usage on schema network, live to muevete_api;
grant select on all tables in schema network to muevete_api;
grant select on live.line_time, live.alert, live.report_kind to muevete_api;
grant insert on live.ride to muevete_api;
grant execute on function
  network.bundle(), network.fare_on(text, date),
  live.reports_near(float8, float8, int, timestamptz),
  live.submit_report(text, float8, float8, bytea, text, text, int),
  live.line_status(text, timestamptz), live.purge()
to muevete_api;
