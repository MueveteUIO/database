begin;
create extension if not exists pgtap;
select plan(27);

create function pg_temp.who(n int) returns bytea language sql
return sha256(n::text::bytea);
create temp table l as
  select id from network.line where mode = 'bus_urbano' and active order by ord limit 1;
create function pg_temp.says(n int, kind text, ago interval, waited int default null)
returns void language sql as $$
  insert into live.report (kind, line_id, position, waited_min, reported_at, expires_at, contributor)
  select kind, l.id, st_makepoint(-78.49, -0.2), waited, now_ - ago,
         now_ - ago + interval '90 minutes', pg_temp.who(n)
  from l, (select '2027-01-04 11:00-05'::timestamptz as now_) c $$;
create function pg_temp.status() returns text language sql
return (select status from l, live.line_status(l.id, '2027-01-04 11:00-05'));

-- Is it running?
select is(pg_temp.status(), 'sin_noticias', 'silence is not a stopped line');
select pg_temp.says(1, 'no_pasa', '1 minute', 60);
select is(pg_temp.status(), 'sin_noticias', 'one rider alone does not stop a line');
select pg_temp.says(2, 'no_pasa', '1 minute', 12);
select is(pg_temp.status(), 'posible_corte', 'an hour without a bus and two witnesses do');
select cmp_ok((select probability from l, live.line_status(l.id, '2027-01-04 11:00-05')),
  '>', 0.9, 'with the odds to match');
select is((select status from l, live.line_status(l.id, '2027-01-04 02:00-05')),
  'fuera_de_horario', 'at 2 am nobody expects it');
select pg_temp.says(3, 'paso_bus', '30 seconds');
select is(pg_temp.status(), 'pasando', 'a sighting clears the earlier waits');
select is_empty($$ select * from live.line_status('no-such-line') $$, 'unknown line, no row');

delete from live.report;
select pg_temp.says(1, 'no_pasa', '1 minute', 10);
select pg_temp.says(2, 'no_pasa', '1 minute', 12);
select is(pg_temp.status(), 'sin_noticias', 'twelve minutes on a 15-minute line are normal');
delete from live.report;

-- As the API
grant select on l to muevete_api;
create temp table s as select id from network.stop where active order by ord limit 1;
grant select on s, l to muevete_api;
set local role muevete_api;
select isnt(live.submit_report('demora', -0.2, -78.49, sha256('a')), null, 'saves a report');
select is(
  live.submit_report('demora', -0.2, -78.49, sha256('a')),
  live.submit_report('demora', -0.2, -78.49, sha256('a')), 'a double tap is one report');
select is((select count(*)::int from live.reports_near(-0.2, -78.49, 500)), 1, 'and it is found');
select is((select count(*)::int from live.reports_near(-0.3, -78.55, 500)), 0, 'only nearby');
select throws_ok($$ select live.submit_report('demora', 40.4, -3.7, sha256('a')) $$,
  'MU001', null, 'Madrid is not Quito');
select throws_ok($$ select live.submit_report('nada', -0.2, -78.49, sha256('a')) $$,
  'MU003', null, 'unknown kind');
select throws_ok($$ select live.submit_report('no_pasa', -0.2, -78.49, sha256('a')) $$,
  '23514', null, '"no pasa" needs the line and the wait');
select throws_ok($$
  select live.submit_report('demora', -0.2, -78.49, sha256('flood'), id)
  from network.line order by ord limit 20 $$, 'MU002', null, 'flooding is refused');
select throws_ok('select contributor from live.report', '42501', null,
  'the API cannot read who reported');
select throws_ok('delete from network.line', '42501', null, 'nor change the network');

select live.submit_correction('para', pg_temp.who(1), s.id, l.id) from s, l;
select live.submit_correction('no_para', pg_temp.who(1), s.id, l.id) from s, l;
select live.submit_correction('falta_ruta', pg_temp.who(1), null, null, '  Solanda   -  La Y ');
select throws_ok($$ select live.submit_correction('para', sha256('a')) $$,
  '23514', null, 'a vote needs its stop');
select throws_ok($$ select live.submit_correction('falta_ruta', sha256('a')) $$,
  '23514', null, 'a missing route needs its name');
select throws_ok($$ select live.submit_correction('para', sha256('a'), 'no_such_stop') $$,
  '23503', null, 'and the stop has to exist');
select throws_ok($$
  select live.submit_correction('falta_ruta', sha256('flood'), null, null, 'Ruta ' || n)
  from generate_series(1, 41) n $$, 'MU002', null, 'flooding corrections is refused');
select throws_ok('select * from live.correction', '42501', null, 'the API cannot read them');
reset role;
select results_eq('select kind, sign from live.correction order by kind',
  $$ values ('falta_ruta', 'Solanda - La Y'), ('no_para', null) $$,
  'changing one''s mind is still one vote');
select is_empty('select * from live.stop_votes', 'and one phone alone says nothing');
set local role muevete_api;

insert into live.ride
select l.id, 'lab.pico-am', current_date, 600, 600 + 120 * (n % 3), null, null, sha256(n::text::bytea)
from l, generate_series(1, 4) n;
select is_empty('select * from live.line_time', 'four rides are not published');
insert into live.ride
select l.id, 'lab.pico-am', current_date, 600, 2400, null, null, sha256('5') from l;
select is((select ride_factor from live.line_time), 1.200,
  'five are, and an absurd one does not move the median');

select * from finish();
rollback;
