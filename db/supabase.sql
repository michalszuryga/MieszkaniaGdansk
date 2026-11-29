-- Mieszkania Gdańsk – tabele i uprawnienia w Supabase (ten sam projekt co JOffers).
-- Uruchom w Supabase → SQL Editor. Można uruchamiać wielokrotnie.
--
-- Strona (przeglądarka) używa klucza publicznego; dostęp pilnuje RLS poniżej.
-- Skrypt w GitHub Actions używa klucza sekretnego (omija RLS).
-- Nic tu nie dotyka tabel JOffers; członkostwo jest osobne (mieszkania_members).

-- Kto może oglądać raport
create table if not exists public.mieszkania_members (
  user_id uuid primary key references auth.users (id) on delete cascade,
  created_at timestamptz not null default now()
);

-- Ulubione, notatki, 👎, ukryte, „przejrzane”…
-- scope = 'wspolne' (wspólna lista) albo id użytkownika (np. co kto już przejrzał)
create table if not exists public.mieszkania_stan (
  scope text not null,
  key text not null,
  value jsonb,
  updated_at timestamptz not null default now(),
  updated_by uuid default auth.uid(),
  primary key (scope, key)
);

alter table public.mieszkania_members enable row level security;
alter table public.mieszkania_stan enable row level security;

create or replace function public.is_mieszkania_member() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.mieszkania_members where user_id = auth.uid())
$$;

revoke all on public.mieszkania_members, public.mieszkania_stan from anon, authenticated;
grant select on public.mieszkania_members to authenticated;
grant select, insert, update on public.mieszkania_stan to authenticated;

drop policy if exists own_membership on public.mieszkania_members;
create policy own_membership on public.mieszkania_members for select to authenticated using (user_id = auth.uid());

drop policy if exists stan_read on public.mieszkania_stan;
create policy stan_read on public.mieszkania_stan for select to authenticated
  using (public.is_mieszkania_member() and (scope = 'wspolne' or scope = auth.uid()::text));
drop policy if exists stan_insert on public.mieszkania_stan;
create policy stan_insert on public.mieszkania_stan for insert to authenticated
  with check (public.is_mieszkania_member() and (scope = 'wspolne' or scope = auth.uid()::text));
drop policy if exists stan_update on public.mieszkania_stan;
create policy stan_update on public.mieszkania_stan for update to authenticated
  using (public.is_mieszkania_member() and (scope = 'wspolne' or scope = auth.uid()::text))
  with check (public.is_mieszkania_member() and (scope = 'wspolne' or scope = auth.uid()::text));

-- Prywatny bucket na pliki: db/… tylko dla skryptu, web/… do odczytu dla członków
insert into storage.buckets (id, name, public) values ('mieszkania', 'mieszkania', false)
on conflict (id) do nothing;

drop policy if exists mieszkania_web_read on storage.objects;
create policy mieszkania_web_read on storage.objects for select to authenticated
  using (bucket_id = 'mieszkania' and name like 'web/%' and public.is_mieszkania_member());

-- Członkowie: Ty (konto z JOffers) …
insert into public.mieszkania_members (user_id)
values ('ab1ec11f-d243-401a-a480-fd028a0c6463')
on conflict do nothing;

-- … i dziewczyna: najpierw Authentication → Users → Add user → „Send invitation” na jej e-mail,
-- potem odkomentuj i uruchom (wpisz jej adres):
-- insert into public.mieszkania_members (user_id)
-- select id from auth.users where email = 'JEJ_EMAIL@example.com'
-- on conflict do nothing;
