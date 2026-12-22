-- The transit network: what runs, where and for how much.
-- Rows come from data/transit_uio.json (ODbL) through network.import_bundle().

create extension if not exists postgis;
create extension if not exists btree_gist;

create schema network;
comment on schema network is 'Lines, stops and fares. Open data, ODbL 1.0.';

create table network.release (
  version      text primary key,
  generated_on date        not null,
  imported_at  timestamptz not null default now(),
  meta         jsonb       not null
);

create table network.mode (
  id         text primary key,
  -- Coefficient of variation of the headway: how unevenly buses arrive.
  -- Starting assumptions, the same as TimetableTimes in the app.
  headway_cv numeric not null check (headway_cv between 0 and 1.5)
);
insert into network.mode (id, headway_cv) values
  ('metro', 0.10), ('trolebus', 0.40), ('ecovia', 0.40), ('corredor', 0.50),
  ('alimentador', 0.50), ('bus_urbano', 0.65), ('interparroquial', 0.65);

create table network.stop (
  id       text primary key,
  ord      int  not null,
  name     text not null check (name <> ''),
  parish   text,
  modes    text[] not null,
  position geography(point, 4326) not null,
  active   boolean not null default true
);
create index stop_position_idx on network.stop using gist (position) where active;

create table network.line (
  id               text primary key,
  ord              int  not null,
  mode             text not null references network.mode,
  one_way          boolean not null,
  verified         boolean not null,
  headway_peak_min numeric not null check (headway_peak_min > 0),
  headway_off_min  numeric not null check (headway_off_min > 0),
  avg_speed_kmh    numeric not null check (avg_speed_kmh between 3 and 100),
  schedule         jsonb   not null,
  -- [lat, lng] vertices, as published. Null when there is no surveyed path.
  shape            geometry(linestring, 4326),
  -- Names, colours, sources and notes: shown as they are, never queried.
  details          jsonb   not null,
  active           boolean not null default true
);
create index line_shape_idx on network.line using gist (shape) where active;

create table network.line_stop (
  line_id text not null references network.line,
  seq     int  not null check (seq >= 0),
  stop_id text not null references network.stop,
  primary key (line_id, seq)
);
create index line_stop_stop_idx on network.line_stop (stop_id);

create table network.fare (
  mode            text      not null references network.mode,
  valid           daterange not null,
  ord             int       not null,
  full_cents      int       not null check (full_cents > 0),
  reduced_cents   int       not null check (reduced_cents between 0 and full_cents),
  -- False when no official source backs the amount.
  confirmed       boolean   not null,
  integrates_with text[]    not null,
  notes           text,
  -- Two prices for the same day would be a data error, not a choice.
  exclude using gist (mode with =, valid with &&)
);

create function network.fare_on(p_mode text, p_day date)
returns network.fare language sql stable
begin atomic
  select f from network.fare f where f.mode = p_mode and f.valid @> p_day;
end;

-- Loads a bundle (the JSON the app ships). Replaces the network in one
-- transaction; lines and stops that disappear are retired, not deleted,
-- because reports and learned times still point at them.
create function network.import_bundle(bundle jsonb) returns text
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
  insert into network.stop (id, ord, name, parish, modes, position)
  select s ->> 'id', ord, s ->> 'name', s ->> 'parish',
         array(select jsonb_array_elements_text(s -> 'modes')),
         st_makepoint((s ->> 'lng')::float8, (s ->> 'lat')::float8)::geography
  from jsonb_array_elements(bundle -> 'stops') with ordinality t(s, ord)
  on conflict (id) do update
    set ord = excluded.ord, name = excluded.name, parish = excluded.parish,
        modes = excluded.modes, position = excluded.position, active = true;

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

-- The current network in the format the clients read. Importing a bundle and
-- calling this gives the same document back (tests/network_test.sql).
create function network.bundle() returns jsonb language sql stable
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
        'avgSpeedKmh', l.avg_speed_kmh, 'schedule', l.schedule,
        'stopIds', (select jsonb_agg(stop_id order by seq)
                    from network.line_stop where line_id = l.id),
        'shape', (select jsonb_agg(jsonb_build_array(st_y(d.geom), st_x(d.geom)) order by d.path)
                  from st_dumppoints(l.shape) d))) order by l.ord)
      from network.line l where l.active));
end;
