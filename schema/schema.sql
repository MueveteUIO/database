--
-- PostgreSQL database dump
--



SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: live; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA live;


--
-- Name: SCHEMA live; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA live IS 'Reports, alerts and learned times. Anonymous by design.';


--
-- Name: network; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA network;


--
-- Name: SCHEMA network; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA network IS 'Lines, stops and fares. Open data, ODbL 1.0.';


--
-- Name: line_status(text, timestamp with time zone); Type: FUNCTION; Schema: live; Owner: -
--

CREATE FUNCTION live.line_status(p_line text, at timestamp with time zone DEFAULT now()) RETURNS TABLE(status text, probability numeric, last_seen timestamp with time zone, witnesses integer)
    LANGUAGE plpgsql STABLE SECURITY DEFINER
    SET search_path TO 'network', 'live', 'pg_temp'
    AS $$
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


--
-- Name: purge(); Type: FUNCTION; Schema: live; Owner: -
--

CREATE FUNCTION live.purge() RETURNS void
    LANGUAGE sql SECURITY DEFINER
    SET search_path TO ''
    AS $$
  delete from live.report where expires_at < now() - interval '30 days';
  delete from live.ride where on_day < current_date - 120;
  delete from live.correction where on_day < current_date - 365;
$$;


--
-- Name: reports_near(double precision, double precision, integer, timestamp with time zone); Type: FUNCTION; Schema: live; Owner: -
--

CREATE FUNCTION live.reports_near(lat double precision, lng double precision, radius_m integer, at timestamp with time zone DEFAULT now()) RETURNS TABLE(id uuid, kind text, line_id text, stop_id text, lat double precision, lng double precision, reported_at timestamp with time zone, expires_at timestamp with time zone)
    LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path TO ''
    AS $_$
  select r.id, r.kind, r.line_id, r.stop_id,
         public.st_y(r.position::public.geometry), public.st_x(r.position::public.geometry),
         r.reported_at, r.expires_at
  from live.report r
  where r.expires_at > $4 and r.reported_at <= $4
    and public.st_dwithin(r.position, public.st_makepoint($2, $1)::public.geography,
                          least($3, 20000))
  order by r.reported_at desc
  limit 300;
$_$;


--
-- Name: submit_correction(text, bytea, text, text, text); Type: FUNCTION; Schema: live; Owner: -
--

CREATE FUNCTION live.submit_correction(p_kind text, p_contributor bytea, p_stop text DEFAULT NULL::text, p_line text DEFAULT NULL::text, p_sign text DEFAULT NULL::text) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER
    SET search_path TO ''
    AS $$
begin
  perform pg_advisory_xact_lock(hashtextextended(encode(p_contributor, 'hex'), 0));
  if (select count(*) from live.correction c where c.contributor = p_contributor) >= 40 then
    raise exception 'too many corrections' using errcode = 'MU002';
  end if;
  insert into live.correction (kind, stop_id, line_id, sign, contributor)
  values (p_kind, p_stop, p_line, regexp_replace(btrim(p_sign), '\s+', ' ', 'g'), p_contributor)
  on conflict (contributor, stop_id, line_id, sign) do update set kind = excluded.kind;
end $$;


--
-- Name: submit_report(text, double precision, double precision, bytea, text, text, integer); Type: FUNCTION; Schema: live; Owner: -
--

CREATE FUNCTION live.submit_report(p_kind text, p_lat double precision, p_lng double precision, p_contributor bytea, p_line text DEFAULT NULL::text, p_stop text DEFAULT NULL::text, p_waited_min integer DEFAULT NULL::integer) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER
    SET search_path TO ''
    AS $$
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


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: fare; Type: TABLE; Schema: network; Owner: -
--

CREATE TABLE network.fare (
    mode text NOT NULL,
    valid daterange NOT NULL,
    ord integer NOT NULL,
    full_cents integer NOT NULL,
    reduced_cents integer NOT NULL,
    confirmed boolean NOT NULL,
    integrates_with text[] NOT NULL,
    notes text,
    CONSTRAINT fare_check CHECK (((reduced_cents >= 0) AND (reduced_cents <= full_cents))),
    CONSTRAINT fare_full_cents_check CHECK ((full_cents > 0))
);


--
-- Name: line; Type: TABLE; Schema: network; Owner: -
--

CREATE TABLE network.line (
    id text NOT NULL,
    ord integer NOT NULL,
    mode text NOT NULL,
    one_way boolean NOT NULL,
    verified boolean NOT NULL,
    headway_peak_min numeric NOT NULL,
    headway_off_min numeric NOT NULL,
    avg_speed_kmh numeric NOT NULL,
    schedule jsonb NOT NULL,
    shape public.geometry(LineString,4326),
    details jsonb NOT NULL,
    active boolean DEFAULT true NOT NULL,
    CONSTRAINT line_avg_speed_kmh_check CHECK (((avg_speed_kmh >= (3)::numeric) AND (avg_speed_kmh <= (100)::numeric))),
    CONSTRAINT line_headway_off_min_check CHECK ((headway_off_min > (0)::numeric)),
    CONSTRAINT line_headway_peak_min_check CHECK ((headway_peak_min > (0)::numeric))
);


--
-- Name: line_stop; Type: TABLE; Schema: network; Owner: -
--

CREATE TABLE network.line_stop (
    line_id text NOT NULL,
    seq integer NOT NULL,
    stop_id text NOT NULL,
    CONSTRAINT line_stop_seq_check CHECK ((seq >= 0))
);


--
-- Name: release; Type: TABLE; Schema: network; Owner: -
--

CREATE TABLE network.release (
    version text NOT NULL,
    generated_on date NOT NULL,
    imported_at timestamp with time zone DEFAULT now() NOT NULL,
    meta jsonb NOT NULL
);


--
-- Name: stop; Type: TABLE; Schema: network; Owner: -
--

CREATE TABLE network.stop (
    id text NOT NULL,
    ord integer NOT NULL,
    name text NOT NULL,
    parish text,
    modes text[] NOT NULL,
    "position" public.geography(Point,4326) NOT NULL,
    active boolean DEFAULT true NOT NULL,
    approx boolean DEFAULT false NOT NULL,
    CONSTRAINT stop_name_check CHECK ((name <> ''::text))
);


--
-- Name: bundle(); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.bundle() RETURNS jsonb
    LANGUAGE sql STABLE
    BEGIN ATOMIC
 SELECT jsonb_build_object('meta', ( SELECT release.meta
            FROM network.release
           ORDER BY release.imported_at DESC
          LIMIT 1), 'fares', ( SELECT jsonb_agg(jsonb_strip_nulls(jsonb_build_object('mode', fare.mode, 'integratesWith', to_jsonb(fare.integrates_with), 'full', ((fare.full_cents)::numeric / 100.0), 'reduced', ((fare.reduced_cents)::numeric / 100.0), 'notes', fare.notes, 'validFrom', lower(fare.valid), 'validUntil', (upper(fare.valid) - 1), 'confirmed',
                 CASE
                     WHEN fare.confirmed THEN NULL::boolean
                     ELSE false
                 END)) ORDER BY fare.ord) AS jsonb_agg
            FROM network.fare), 'stops', ( SELECT jsonb_agg(jsonb_strip_nulls(jsonb_build_object('id', stop.id, 'name', stop.name, 'parish', stop.parish, 'modes', to_jsonb(stop.modes), 'lat', public.st_y((stop."position")::public.geometry), 'lng', public.st_x((stop."position")::public.geometry), 'approx', NULLIF(stop.approx, false))) ORDER BY stop.ord) AS jsonb_agg
            FROM network.stop
           WHERE stop.active), 'lines', ( SELECT jsonb_agg(((l.details || jsonb_strip_nulls(jsonb_build_object('id', l.id, 'mode', l.mode, 'oneWay', l.one_way, 'verified', l.verified, 'headwayMin', jsonb_build_object('peak', l.headway_peak_min, 'offPeak', l.headway_off_min), 'avgSpeedKmh', l.avg_speed_kmh, 'stopIds', ( SELECT jsonb_agg(line_stop.stop_id ORDER BY line_stop.seq) AS jsonb_agg
                    FROM network.line_stop
                   WHERE (line_stop.line_id = l.id)), 'shape', ( SELECT jsonb_agg(jsonb_build_array(public.st_y(d.geom), public.st_x(d.geom)) ORDER BY d.path) AS jsonb_agg
                    FROM public.st_dumppoints(l.shape) d(path, geom))))) || jsonb_build_object('schedule', l.schedule)) ORDER BY l.ord) AS jsonb_agg
            FROM network.line l
           WHERE l.active)) AS jsonb_build_object;
END;


--
-- Name: fare_on(text, date); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.fare_on(p_mode text, p_day date) RETURNS network.fare
    LANGUAGE sql STABLE
    BEGIN ATOMIC
 SELECT f.*::network.fare AS f
    FROM network.fare f
   WHERE ((f.mode = fare_on.p_mode) AND (f.valid @> fare_on.p_day));
END;


--
-- Name: is_holiday(date); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.is_holiday(day date) RETURNS boolean
    LANGUAGE plpgsql IMMUTABLE
    AS $$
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


--
-- Name: minute_of_day(timestamp with time zone); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.minute_of_day(at timestamp with time zone) RETURNS integer
    LANGUAGE sql IMMUTABLE
    RETURN ((EXTRACT(hour FROM (at AT TIME ZONE 'America/Guayaquil'::text)) * (60)::numeric) + EXTRACT(minute FROM (at AT TIME ZONE 'America/Guayaquil'::text)));


--
-- Name: headway_min(network.line, timestamp with time zone); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.headway_min(l network.line, at timestamp with time zone) RETURNS numeric
    LANGUAGE sql IMMUTABLE
    RETURN CASE WHEN ((EXTRACT(isodow FROM (at AT TIME ZONE 'America/Guayaquil'::text)) = (7)::numeric) OR network.is_holiday(((at AT TIME ZONE 'America/Guayaquil'::text))::date)) THEN COALESCE((((l).details #>> '{weekendHeadwayMin,sunday}'::text[]))::numeric, (l).headway_off_min) WHEN (EXTRACT(isodow FROM (at AT TIME ZONE 'America/Guayaquil'::text)) = (6)::numeric) THEN COALESCE((((l).details #>> '{weekendHeadwayMin,saturday}'::text[]))::numeric, (l).headway_off_min) WHEN (((network.minute_of_day(at) >= 360) AND (network.minute_of_day(at) <= 539)) OR ((network.minute_of_day(at) >= 990) AND (network.minute_of_day(at) <= 1169))) THEN (l).headway_peak_min ELSE (l).headway_off_min END;


--
-- Name: import_bundle(jsonb); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.import_bundle(bundle jsonb) RETURNS text
    LANGUAGE plpgsql
    AS $$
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


--
-- Name: operates(jsonb, timestamp with time zone); Type: FUNCTION; Schema: network; Owner: -
--

CREATE FUNCTION network.operates(schedule jsonb, at timestamp with time zone) RETURNS boolean
    LANGUAGE plpgsql IMMUTABLE
    AS $$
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


--
-- Name: alert; Type: TABLE; Schema: live; Owner: -
--

CREATE TABLE live.alert (
    id uuid DEFAULT uuidv7() NOT NULL,
    title text NOT NULL,
    body text NOT NULL,
    during tstzrange NOT NULL,
    line_ids text[] DEFAULT '{}'::text[] NOT NULL,
    modes text[] DEFAULT '{}'::text[] NOT NULL,
    source_url text NOT NULL,
    CONSTRAINT alert_body_check CHECK ((length(body) <= 600)),
    CONSTRAINT alert_source_url_check CHECK ((source_url ~~ 'https://%'::text)),
    CONSTRAINT alert_title_check CHECK (((length(title) >= 5) AND (length(title) <= 120)))
);


--
-- Name: correction; Type: TABLE; Schema: live; Owner: -
--

CREATE TABLE live.correction (
    id uuid DEFAULT uuidv7() NOT NULL,
    kind text NOT NULL,
    stop_id text,
    line_id text,
    sign text,
    on_day date DEFAULT ((now() AT TIME ZONE 'America/Guayaquil'::text))::date NOT NULL,
    contributor bytea NOT NULL,
    CONSTRAINT correction_check CHECK (
CASE
    WHEN (kind = 'falta_ruta'::text) THEN ((sign IS NOT NULL) AND (stop_id IS NULL) AND (line_id IS NULL))
    ELSE ((sign IS NULL) AND (stop_id IS NOT NULL))
END),
    CONSTRAINT correction_contributor_check CHECK ((length(contributor) = 32)),
    CONSTRAINT correction_kind_check CHECK ((kind = ANY (ARRAY['para'::text, 'no_para'::text, 'falta_ruta'::text]))),
    CONSTRAINT correction_sign_check CHECK (((length(sign) >= 3) AND (length(sign) <= 80)))
);


--
-- Name: ride; Type: TABLE; Schema: live; Owner: -
--

CREATE TABLE live.ride (
    line_id text NOT NULL,
    bucket text NOT NULL,
    on_day date NOT NULL,
    planned_s integer NOT NULL,
    observed_s integer NOT NULL,
    planned_wait_s integer,
    waited_s integer,
    contributor bytea NOT NULL,
    CONSTRAINT ride_bucket_check CHECK ((bucket ~ '^(lab|sab|dom)\.[a-z-]+$'::text)),
    CONSTRAINT ride_check CHECK (((observed_s >= (planned_s / 4)) AND (observed_s <= (planned_s * 4)))),
    CONSTRAINT ride_check1 CHECK (((waited_s >= 0) AND (waited_s <= (planned_wait_s * 6)))),
    CONSTRAINT ride_check2 CHECK (((planned_wait_s IS NULL) = (waited_s IS NULL))),
    CONSTRAINT ride_contributor_check CHECK ((length(contributor) = 32)),
    CONSTRAINT ride_planned_s_check CHECK (((planned_s >= 60) AND (planned_s <= 14400))),
    CONSTRAINT ride_planned_wait_s_check CHECK ((planned_wait_s >= 30))
);


--
-- Name: line_time; Type: VIEW; Schema: live; Owner: -
--

CREATE VIEW live.line_time AS
 SELECT line_id,
    bucket,
    (count(*))::integer AS rides,
    round((exp(percentile_cont((0.5)::double precision) WITHIN GROUP (ORDER BY (ln(((observed_s)::double precision / (planned_s)::double precision))))))::numeric, 3) AS ride_factor,
        CASE
            WHEN (count(waited_s) >= 5) THEN round(avg(((waited_s)::numeric / (planned_wait_s)::numeric)), 3)
            ELSE NULL::numeric
        END AS wait_factor
   FROM live.ride
  WHERE (on_day > (CURRENT_DATE - 60))
  GROUP BY line_id, bucket
 HAVING (count(*) >= 5);


--
-- Name: report; Type: TABLE; Schema: live; Owner: -
--

CREATE TABLE live.report (
    id uuid DEFAULT uuidv7() NOT NULL,
    kind text NOT NULL,
    line_id text,
    stop_id text,
    "position" public.geography(Point,4326) NOT NULL,
    waited_min integer,
    reported_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    contributor bytea NOT NULL,
    CONSTRAINT report_check CHECK (((kind <> 'no_pasa'::text) OR ((line_id IS NOT NULL) AND (waited_min IS NOT NULL)))),
    CONSTRAINT report_contributor_check CHECK ((length(contributor) = 32)),
    CONSTRAINT report_waited_min_check CHECK (((waited_min >= 1) AND (waited_min <= 240)))
);


--
-- Name: report_kind; Type: TABLE; Schema: live; Owner: -
--

CREATE TABLE live.report_kind (
    id text NOT NULL,
    lasts interval NOT NULL,
    saw_the_bus boolean DEFAULT false NOT NULL
);


--
-- Name: stop_votes; Type: VIEW; Schema: live; Owner: -
--

CREATE VIEW live.stop_votes AS
 SELECT stop_id,
    line_id,
    (count(*) FILTER (WHERE (kind = 'para'::text)))::integer AS yes,
    (count(*) FILTER (WHERE (kind = 'no_para'::text)))::integer AS no,
    (count(DISTINCT on_day))::integer AS days
   FROM live.correction
  WHERE (stop_id IS NOT NULL)
  GROUP BY stop_id, line_id
 HAVING (count(*) >= 3);


--
-- Name: mode; Type: TABLE; Schema: network; Owner: -
--

CREATE TABLE network.mode (
    id text NOT NULL,
    headway_cv numeric NOT NULL,
    CONSTRAINT mode_headway_cv_check CHECK (((headway_cv >= (0)::numeric) AND (headway_cv <= 1.5)))
);


--
-- Name: alert alert_pkey; Type: CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.alert
    ADD CONSTRAINT alert_pkey PRIMARY KEY (id);


--
-- Name: correction correction_contributor_stop_id_line_id_sign_key; Type: CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.correction
    ADD CONSTRAINT correction_contributor_stop_id_line_id_sign_key UNIQUE NULLS NOT DISTINCT (contributor, stop_id, line_id, sign);


--
-- Name: correction correction_pkey; Type: CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.correction
    ADD CONSTRAINT correction_pkey PRIMARY KEY (id);


--
-- Name: report_kind report_kind_pkey; Type: CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.report_kind
    ADD CONSTRAINT report_kind_pkey PRIMARY KEY (id);


--
-- Name: report report_pkey; Type: CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.report
    ADD CONSTRAINT report_pkey PRIMARY KEY (id);


--
-- Name: ride ride_pkey; Type: CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.ride
    ADD CONSTRAINT ride_pkey PRIMARY KEY (line_id, bucket, on_day, contributor);


--
-- Name: fare fare_mode_valid_excl; Type: CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.fare
    ADD CONSTRAINT fare_mode_valid_excl EXCLUDE USING gist (mode WITH =, valid WITH &&);


--
-- Name: line line_pkey; Type: CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.line
    ADD CONSTRAINT line_pkey PRIMARY KEY (id);


--
-- Name: line_stop line_stop_pkey; Type: CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.line_stop
    ADD CONSTRAINT line_stop_pkey PRIMARY KEY (line_id, seq);


--
-- Name: mode mode_pkey; Type: CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.mode
    ADD CONSTRAINT mode_pkey PRIMARY KEY (id);


--
-- Name: release release_pkey; Type: CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.release
    ADD CONSTRAINT release_pkey PRIMARY KEY (version);


--
-- Name: stop stop_pkey; Type: CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.stop
    ADD CONSTRAINT stop_pkey PRIMARY KEY (id);


--
-- Name: alert_during_idx; Type: INDEX; Schema: live; Owner: -
--

CREATE INDEX alert_during_idx ON live.alert USING gist (during);


--
-- Name: correction_day_idx; Type: INDEX; Schema: live; Owner: -
--

CREATE INDEX correction_day_idx ON live.correction USING btree (on_day);


--
-- Name: report_contributor_idx; Type: INDEX; Schema: live; Owner: -
--

CREATE INDEX report_contributor_idx ON live.report USING btree (contributor, reported_at DESC);


--
-- Name: report_line_idx; Type: INDEX; Schema: live; Owner: -
--

CREATE INDEX report_line_idx ON live.report USING btree (line_id, reported_at DESC);


--
-- Name: report_position_idx; Type: INDEX; Schema: live; Owner: -
--

CREATE INDEX report_position_idx ON live.report USING gist ("position");


--
-- Name: ride_day_idx; Type: INDEX; Schema: live; Owner: -
--

CREATE INDEX ride_day_idx ON live.ride USING btree (on_day);


--
-- Name: line_shape_idx; Type: INDEX; Schema: network; Owner: -
--

CREATE INDEX line_shape_idx ON network.line USING gist (shape) WHERE active;


--
-- Name: line_stop_stop_idx; Type: INDEX; Schema: network; Owner: -
--

CREATE INDEX line_stop_stop_idx ON network.line_stop USING btree (stop_id);


--
-- Name: stop_position_idx; Type: INDEX; Schema: network; Owner: -
--

CREATE INDEX stop_position_idx ON network.stop USING gist ("position") WHERE active;


--
-- Name: correction correction_line_id_fkey; Type: FK CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.correction
    ADD CONSTRAINT correction_line_id_fkey FOREIGN KEY (line_id) REFERENCES network.line(id);


--
-- Name: correction correction_stop_id_fkey; Type: FK CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.correction
    ADD CONSTRAINT correction_stop_id_fkey FOREIGN KEY (stop_id) REFERENCES network.stop(id);


--
-- Name: report report_kind_fkey; Type: FK CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.report
    ADD CONSTRAINT report_kind_fkey FOREIGN KEY (kind) REFERENCES live.report_kind(id);


--
-- Name: report report_line_id_fkey; Type: FK CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.report
    ADD CONSTRAINT report_line_id_fkey FOREIGN KEY (line_id) REFERENCES network.line(id);


--
-- Name: report report_stop_id_fkey; Type: FK CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.report
    ADD CONSTRAINT report_stop_id_fkey FOREIGN KEY (stop_id) REFERENCES network.stop(id);


--
-- Name: ride ride_line_id_fkey; Type: FK CONSTRAINT; Schema: live; Owner: -
--

ALTER TABLE ONLY live.ride
    ADD CONSTRAINT ride_line_id_fkey FOREIGN KEY (line_id) REFERENCES network.line(id);


--
-- Name: fare fare_mode_fkey; Type: FK CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.fare
    ADD CONSTRAINT fare_mode_fkey FOREIGN KEY (mode) REFERENCES network.mode(id);


--
-- Name: line line_mode_fkey; Type: FK CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.line
    ADD CONSTRAINT line_mode_fkey FOREIGN KEY (mode) REFERENCES network.mode(id);


--
-- Name: line_stop line_stop_line_id_fkey; Type: FK CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.line_stop
    ADD CONSTRAINT line_stop_line_id_fkey FOREIGN KEY (line_id) REFERENCES network.line(id);


--
-- Name: line_stop line_stop_stop_id_fkey; Type: FK CONSTRAINT; Schema: network; Owner: -
--

ALTER TABLE ONLY network.line_stop
    ADD CONSTRAINT line_stop_stop_id_fkey FOREIGN KEY (stop_id) REFERENCES network.stop(id);


--
-- Name: SCHEMA live; Type: ACL; Schema: -; Owner: -
--

GRANT USAGE ON SCHEMA live TO muevete_api;


--
-- Name: SCHEMA network; Type: ACL; Schema: -; Owner: -
--

GRANT USAGE ON SCHEMA network TO muevete_api;


--
-- Name: FUNCTION line_status(p_line text, at timestamp with time zone); Type: ACL; Schema: live; Owner: -
--

REVOKE ALL ON FUNCTION live.line_status(p_line text, at timestamp with time zone) FROM PUBLIC;
GRANT ALL ON FUNCTION live.line_status(p_line text, at timestamp with time zone) TO muevete_api;


--
-- Name: FUNCTION purge(); Type: ACL; Schema: live; Owner: -
--

REVOKE ALL ON FUNCTION live.purge() FROM PUBLIC;
GRANT ALL ON FUNCTION live.purge() TO muevete_api;


--
-- Name: FUNCTION reports_near(lat double precision, lng double precision, radius_m integer, at timestamp with time zone); Type: ACL; Schema: live; Owner: -
--

REVOKE ALL ON FUNCTION live.reports_near(lat double precision, lng double precision, radius_m integer, at timestamp with time zone) FROM PUBLIC;
GRANT ALL ON FUNCTION live.reports_near(lat double precision, lng double precision, radius_m integer, at timestamp with time zone) TO muevete_api;


--
-- Name: FUNCTION submit_correction(p_kind text, p_contributor bytea, p_stop text, p_line text, p_sign text); Type: ACL; Schema: live; Owner: -
--

REVOKE ALL ON FUNCTION live.submit_correction(p_kind text, p_contributor bytea, p_stop text, p_line text, p_sign text) FROM PUBLIC;
GRANT ALL ON FUNCTION live.submit_correction(p_kind text, p_contributor bytea, p_stop text, p_line text, p_sign text) TO muevete_api;


--
-- Name: FUNCTION submit_report(p_kind text, p_lat double precision, p_lng double precision, p_contributor bytea, p_line text, p_stop text, p_waited_min integer); Type: ACL; Schema: live; Owner: -
--

REVOKE ALL ON FUNCTION live.submit_report(p_kind text, p_lat double precision, p_lng double precision, p_contributor bytea, p_line text, p_stop text, p_waited_min integer) FROM PUBLIC;
GRANT ALL ON FUNCTION live.submit_report(p_kind text, p_lat double precision, p_lng double precision, p_contributor bytea, p_line text, p_stop text, p_waited_min integer) TO muevete_api;


--
-- Name: TABLE fare; Type: ACL; Schema: network; Owner: -
--

GRANT SELECT ON TABLE network.fare TO muevete_api;


--
-- Name: TABLE line; Type: ACL; Schema: network; Owner: -
--

GRANT SELECT ON TABLE network.line TO muevete_api;


--
-- Name: TABLE line_stop; Type: ACL; Schema: network; Owner: -
--

GRANT SELECT ON TABLE network.line_stop TO muevete_api;


--
-- Name: TABLE release; Type: ACL; Schema: network; Owner: -
--

GRANT SELECT ON TABLE network.release TO muevete_api;


--
-- Name: TABLE stop; Type: ACL; Schema: network; Owner: -
--

GRANT SELECT ON TABLE network.stop TO muevete_api;


--
-- Name: FUNCTION bundle(); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.bundle() FROM PUBLIC;
GRANT ALL ON FUNCTION network.bundle() TO muevete_api;


--
-- Name: FUNCTION fare_on(p_mode text, p_day date); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.fare_on(p_mode text, p_day date) FROM PUBLIC;
GRANT ALL ON FUNCTION network.fare_on(p_mode text, p_day date) TO muevete_api;


--
-- Name: FUNCTION is_holiday(day date); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.is_holiday(day date) FROM PUBLIC;


--
-- Name: FUNCTION minute_of_day(at timestamp with time zone); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.minute_of_day(at timestamp with time zone) FROM PUBLIC;


--
-- Name: FUNCTION headway_min(l network.line, at timestamp with time zone); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.headway_min(l network.line, at timestamp with time zone) FROM PUBLIC;


--
-- Name: FUNCTION import_bundle(bundle jsonb); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.import_bundle(bundle jsonb) FROM PUBLIC;


--
-- Name: FUNCTION operates(schedule jsonb, at timestamp with time zone); Type: ACL; Schema: network; Owner: -
--

REVOKE ALL ON FUNCTION network.operates(schedule jsonb, at timestamp with time zone) FROM PUBLIC;


--
-- Name: TABLE alert; Type: ACL; Schema: live; Owner: -
--

GRANT SELECT ON TABLE live.alert TO muevete_api;


--
-- Name: TABLE ride; Type: ACL; Schema: live; Owner: -
--

GRANT INSERT ON TABLE live.ride TO muevete_api;


--
-- Name: TABLE line_time; Type: ACL; Schema: live; Owner: -
--

GRANT SELECT ON TABLE live.line_time TO muevete_api;


--
-- Name: TABLE report_kind; Type: ACL; Schema: live; Owner: -
--

GRANT SELECT ON TABLE live.report_kind TO muevete_api;


--
-- Name: TABLE mode; Type: ACL; Schema: network; Owner: -
--

GRANT SELECT ON TABLE network.mode TO muevete_api;


--
-- PostgreSQL database dump complete
--


