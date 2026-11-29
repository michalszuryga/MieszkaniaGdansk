-- Jednorazowo, w projekcie JOffers: usuwa to, co utworzył pierwszy supabase.sql (puste tabele mieszkań).
-- Tabel i danych JOffers to nie dotyka.
drop policy if exists mieszkania_web_read on storage.objects;
drop table if exists public.mieszkania_stan;
drop table if exists public.mieszkania_members cascade;
drop function if exists public.is_mieszkania_member();
