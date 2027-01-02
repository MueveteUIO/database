-- Where nobody has mapped a stop, the bus takes people on at a corner it passes:
-- "approx" says so. And the contracts of the companies give the interval of
-- Saturdays and Sundays, which every line keeps in "weekendHeadwayMin".

alter table network.stop add column approx boolean not null default false;

create or replace function network.import_bundle(bundle jsonb) returns text
language plpgsql as $$
declare
  v text := bundle #>> '{meta,version}';
begin
  if v is null then
    raise exception 'bundle without meta.version';
  end if;

  insert into network.release (version, generated_on, meta)
  values (v, (bundle #>> '{meta,generatedAt}')::date, bundle -> 'meta')
  on conflict (version) do update
    set generated_on = excluded.generated_on, meta = excluded.meta, imported_at = now();

  update network.stop set active = false where active;
  insert into network.stop (id, ord, name, parish, modes, position, approx)
  select s ->> 'id', ord, s ->> 'name', s ->> 'parish',
         array(select jsonb_array_elements_text(s -> 'modes')),
         st_makepoint((s ->> 'lng')::float8, (s ->> 'lat')::float8)::geography,
         coalesce((s ->> 'approx')::boolean, false)
  from jsonb_array_elements(bundle -> 'stops') with ordinality t(s, ord)
  on conflict (id) do update
    set ord = excluded.ord, name = excluded.name, parish = excluded.parish,
        modes = excluded.modes, position = excluded.position,
        approx = excluded.approx, active = true;

  delete from network.line_stop;
  update network.line set active = false where active;
  insert into network.line (id, ord, mode, one_way, verified, headway_peak_min,
                            headway_off_min, avg_speed_kmh, schedule, shape, details)
  select l ->> 'id', ord, l ->> 'mode', (l ->> 'oneWay')::boolean,
         (l ->> 'verified')::boolean,
         (l #>> '{headwayMin,peak}')::numeric, (l #>> '{headwayMin,offPeak}')::numeric,
         (l ->> 'avgSpeedKmh')::numeric, l -> 'schedule',
         (select st_setsrid(st_makeline(
                   st_makepoint((p ->> 1)::float8, (p ->> 0)::float8) order by n), 4326)
          from jsonb_array_elements(l -> 'shape') with ordinality q(p, n)),
         l - array['id', 'mode', 'oneWay', 'verified', 'headwayMin',
                   'avgSpeedKmh', 'schedule', 'shape', 'stopIds']
  from jsonb_array_elements(bundle -> 'lines') with ordinality t(l, ord)
  on conflict (id) do update
    set ord = excluded.ord, mode = excluded.mode, one_way = excluded.one_way,
        verified = excluded.verified, headway_peak_min = excluded.headway_peak_min,
        headway_off_min = excluded.headway_off_min, avg_speed_kmh = excluded.avg_speed_kmh,
        schedule = excluded.schedule, shape = excluded.shape, details = excluded.details,
        active = true;
  insert into network.line_stop (line_id, seq, stop_id)
  select l ->> 'id', n - 1, s
  from jsonb_array_elements(bundle -> 'lines') l,
       jsonb_array_elements_text(l -> 'stopIds') with ordinality q(s, n);

  delete from network.fare;
  insert into network.fare (mode, valid, ord, full_cents, reduced_cents, confirmed,
                            integrates_with, notes)
  select f ->> 'mode',
         daterange((f ->> 'validFrom')::date, (f ->> 'validUntil')::date, '[]'), ord,
         round((f ->> 'full')::numeric * 100), round((f ->> 'reduced')::numeric * 100),
         coalesce((f ->> 'confirmed')::boolean, true),
         array(select jsonb_array_elements_text(f -> 'integratesWith')), f ->> 'notes'
  from jsonb_array_elements(bundle -> 'fares') with ordinality t(f, ord);
  return v;
end $$;

-- V004 with "approx".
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
        'lat', st_y(position::geometry), 'lng', st_x(position::geometry),
        'approx', nullif(approx, false))) order by ord)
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

-- Same rules as Headway.minutesAt in the app.
create or replace function network.headway_min(l network.line, at timestamptz) returns numeric
language sql immutable
return case
  when extract(isodow from at at time zone 'America/Guayaquil') = 7
    or network.is_holiday((at at time zone 'America/Guayaquil')::date)
  then coalesce((l.details #>> '{weekendHeadwayMin,sunday}')::numeric, l.headway_off_min)
  when extract(isodow from at at time zone 'America/Guayaquil') = 6
  then coalesce((l.details #>> '{weekendHeadwayMin,saturday}')::numeric, l.headway_off_min)
  when network.minute_of_day(at) between 360 and 539
    or network.minute_of_day(at) between 990 and 1169
  then l.headway_peak_min else l.headway_off_min end;
