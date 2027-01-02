-- What riders know better than the map: whether the bus really stops at a place,
-- and which routes are missing. Nothing here changes the network by itself: it is
-- one more source, read by hand with the rules of docs/FUENTES.md.

create table live.correction (
  id          uuid primary key default uuidv7(),
  kind        text not null check (kind in ('para', 'no_para', 'falta_ruta')),
  stop_id     text references network.stop,
  line_id     text references network.line,
  -- What the sign of the missing bus says.
  sign        text check (length(sign) between 3 and 80),
  on_day      date not null default (now() at time zone 'America/Guayaquil')::date,
  contributor bytea not null check (length(contributor) = 32),
  check (case when kind = 'falta_ruta'
    then sign is not null and stop_id is null and line_id is null
    else sign is null and stop_id is not null end),
  -- One phone, one vote per day. Changing one's mind replaces it.
  unique nulls not distinct (contributor, stop_id, line_id, sign)
);
create index correction_day_idx on live.correction (on_day);

create function live.submit_correction(
  p_kind text, p_contributor bytea,
  p_stop text default null, p_line text default null, p_sign text default null)
returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(hashtextextended(encode(p_contributor, 'hex'), 0));
  if (select count(*) from live.correction c where c.contributor = p_contributor) >= 40 then
    raise exception 'too many corrections' using errcode = 'MU002';
  end if;
  insert into live.correction (kind, stop_id, line_id, sign, contributor)
  values (p_kind, p_stop, p_line, regexp_replace(btrim(p_sign), '\s+', ' ', 'g'), p_contributor)
  on conflict (contributor, stop_id, line_id, sign) do update set kind = excluded.kind;
end $$;

-- For whoever keeps the network: what several phones say, on several days.
create view live.stop_votes as
select stop_id, line_id,
       count(*) filter (where kind = 'para')::int    as yes,
       count(*) filter (where kind = 'no_para')::int as no,
       count(distinct on_day)::int as days
from live.correction
where stop_id is not null
group by stop_id, line_id
having count(*) >= 3;

create or replace function live.purge() returns void
language sql security definer set search_path = '' as $$
  delete from live.report where expires_at < now() - interval '30 days';
  delete from live.ride where on_day < current_date - 120;
  delete from live.correction where on_day < current_date - 365;
$$;

revoke execute on function live.submit_correction(text, bytea, text, text, text) from public;
grant execute on function live.submit_correction(text, bytea, text, text, text) to muevete_api;
