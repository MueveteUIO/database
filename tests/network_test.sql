begin;
create extension if not exists pgtap;
select plan(34);

\set original `cat /data/transit_uio.json`
create temp table original as select :'original'::jsonb as doc;

select is(network.bundle() -> k, doc -> k, 'the bundle comes back the same: ' || k)
from original, unnest(array['meta', 'fares', 'stops', 'lines']) k;

select lives_ok(
  'select network.import_bundle(doc) from original', 'importing twice is harmless');
select is(network.bundle(), doc, 'and changes nothing') from original;

-- 1 January 2027
select results_eq(
  $$ select full_cents, reduced_cents from network.fare_on('bus_urbano', '2026-12-31') $$,
  $$ values (35, 17) $$, 'last day at the old fare');
select results_eq(
  $$ select full_cents, reduced_cents from network.fare_on('bus_urbano', '2027-01-01') $$,
  $$ values (40, 20) $$, 'first day at the new fare');
select throws_ok(
  $$ insert into network.fare
     values ('bus_urbano', '[2027-06-01,)', 99, 45, 22, false, '{}') $$,
  '23P01', null, 'two fares cannot cover the same day');

-- Retired, not deleted
select lives_ok($$
  select network.import_bundle(jsonb_set(doc, '{lines}', (doc -> 'lines') - 0)) from original
$$, 'a line can disappear from a release');
select is((select active from network.line where id = 'metro_l1'), false, 'it is retired');
select is(jsonb_array_length(network.bundle() -> 'lines'), jsonb_array_length(doc -> 'lines') - 1,
          'and no longer published') from original;

-- Peak hours, in Quito's clock whatever the server's
set local timezone = 'Asia/Tokyo';
select is(
  array(select network.headway_min(l, t) from network.line l,
        unnest(array['2027-01-04 07:30-05', '2027-01-04 11:00-05',
                     '2027-01-09 07:30-05']::timestamptz[]) with ordinality u(t, n)
        where l.id = 'trole_c1' or l.id = (select min(id) from network.line where mode = 'trolebus')
        order by l.id, n limit 3),
  array(select unnest(array[headway_peak_min, headway_off_min, headway_off_min])
        from network.line where id = (select min(id) from network.line where mode = 'trolebus')),
  'weekday peak, weekday noon, Saturday');

-- Holidays, against the official calendars of 2026 and 2027
select results_eq(
  $$ select d::date from generate_series(date '2026-01-01', '2027-12-31', '1 day') d
     where network.is_holiday(d::date) $$,
  $$ values (date '2026-01-01'), ('2026-02-16'), ('2026-02-17'), ('2026-04-03'), ('2026-05-01'),
            ('2026-05-25'), ('2026-08-10'), ('2026-10-09'), ('2026-11-02'), ('2026-11-03'),
            ('2026-12-07'), ('2026-12-25'),
            ('2027-01-01'), ('2027-02-08'), ('2027-02-09'), ('2027-03-26'), ('2027-04-30'),
            ('2027-05-24'), ('2027-08-09'), ('2027-10-08'), ('2027-11-01'), ('2027-11-02'),
            ('2027-12-06'), ('2027-12-25') $$,
  'the days Quito rests');

create temp table runs as
select t.what, t.line, t.at::timestamptz, t.expected
from (values
  -- What the operators announced for each day.
  ('a Friday',                         'trole_c1', '2026-12-18 21:30-05', true),
  ('Christmas, a Friday, until 21:00', 'trole_c1', '2026-12-25 20:30-05', true),
  ('Christmas after 21:00',            'trole_c1', '2026-12-25 21:30-05', false),
  ('Christmas, without the C2',        'trole_c2', '2026-12-25 12:00-05', false),
  ('Christmas, with the E1',           'eco_e1',   '2026-12-25 12:00-05', true),
  ('Christmas, with the E2',           'eco_e2',   '2026-12-25 12:00-05', true),
  ('Christmas, without the E4',        'eco_e4',   '2026-12-25 12:00-05', false),
  ('Christmas, the Metro from 07:00',  'metro_l1', '2026-12-25 06:30-05', false),
  ('Christmas, the Metro until 22:00', 'metro_l1', '2026-12-25 22:30-05', false),
  ('Tuesday, 3 November',              'trole_c1', '2026-11-03 20:30-05', true),
  ('Monday, 7 December, until 20:00',  'trole_c1', '2026-12-07 20:30-05', false),
  ('Monday, 7 December, without E1',   'eco_e1',   '2026-12-07 12:00-05', false),
  ('Monday, 7 December, with the E4',  'eco_e4',   '2026-12-07 12:00-05', true),
  ('New Year''s Day before 08:00',     'trole_c1', '2027-01-01 07:30-05', false),
  ('New Year''s Day at 08:00',         'trole_c1', '2027-01-01 08:00-05', true),
  ('New Year''s Day after 20:00',      'trole_c1', '2027-01-01 20:30-05', false),
  ('New Year''s Day, the Metro',       'metro_l1', '2027-01-01 07:30-05', true)) t(what, line, at, expected);
select is(network.operates(l.schedule, r.at), r.expected, 'on ' || r.what)
from runs r join network.line l on l.id = r.line;

select is(network.headway_min(l, '2027-01-01 07:30-05'), l.headway_off_min,
          'no rush hour on New Year''s Day')
from network.line l where l.id = 'trole_c1';

-- The contract of this one gives 10/11 minutes on weekdays, 15 on a Saturday and 23 on a Sunday
select is(
  array(select network.headway_min(l, t) from network.line l,
        unnest(array['2027-01-04 07:30-05', '2027-01-04 11:00-05', '2027-01-09 07:30-05',
                     '2027-01-10 11:00-05', '2027-02-08 07:30-05']::timestamptz[]) with ordinality u(t, n)
        where l.id = 'bus_reino_de_quito_096' order by n),
  array[10, 11, 15, 23, 23]::numeric[], 'the interval of each day, and of a holiday');
select ok((select bool_or(approx) and not bool_and(approx) from network.stop where active),
          'a corner nobody mapped says so');

select * from finish();
rollback;
