"""Generuje statyczny raport HTML (dane/raport.html): panel zmian, najlepsze oferty, mieszkania od deweloperów,
apartamenty inwestycyjne, inwestycje, rynek wtórny, mapa i własna lista ulubionych."""
import json
import os

TEMPLATE = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mieszkania Gdańsk</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" integrity="sha384-c6Rcwz4e4CITMbu/NBmnNS8yN2sC3cUElMEMfP3vqqKFp7GOYaaBBCqmaWBjmkjb" crossorigin="anonymous">
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1c1c1a;--mut:#6b6b66;--line:#e4e3de;--acc:#2f5d8a;--down:#1f7a4d;--up:#b3412e;--chip:#eef2f6;--warn:#a07a2c}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1d1d1b;--ink:#ecebe6;--mut:#9b9a94;--line:#2e2d2a;--acc:#7fb0e0;--down:#5cc28c;--up:#e5806c;--chip:#232a31;--warn:#d7b16a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}
.wrap{max-width:1320px;margin:0 auto;padding:22px 16px 48px}
h1{font-size:22px;margin:0 0 2px}h2{font-size:16px;margin:26px 0 10px}h3{font-size:14px;margin:0 0 6px}.mut{color:var(--mut)}
details.crit{margin:6px 0 0}details.crit summary{cursor:pointer;color:var(--acc)}details.crit div{margin-top:6px;max-width:900px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.today{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin:16px 0}
.today ul{margin:4px 0 0;padding-left:18px}.today li{margin:2px 0}
.kpis{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:9px 14px;min-width:170px;max-width:300px}
.kpi b{display:block;font-size:19px}.kpi small{display:block;color:var(--mut);font-size:12px}
.bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.bar input[type=search],.bar select,.bar input[type=number]{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:7px;background:var(--bg);color:var(--ink)}
.bar input[type=number]{width:105px}
.rng{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}.rng input[type=range]{width:140px;accent-color:#1f7a4d}.rng b{min-width:1.6em;text-align:right}
.tablebox{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px;margin-top:10px}
table{border-collapse:collapse;width:100%;min-width:960px}th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap;vertical-align:top}
th{position:sticky;top:0;background:var(--card);cursor:pointer;user-select:none;font-weight:600;font-size:13px}th:hover{color:var(--acc)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}tr:last-child td{border-bottom:none}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.down{color:var(--down);font-weight:600}.up{color:var(--up)}.chip{background:var(--chip);border-radius:20px;padding:1px 8px;font-size:12px;white-space:nowrap}
.chip.inw{background:var(--acc);color:var(--bg)}.chip.gym{background:var(--down);color:var(--bg)}.chip.warn{color:var(--up)}.chip.at{color:var(--down);border:1px solid var(--down);background:none}
.over{opacity:.5}.list li{margin:3px 0}.err{color:var(--up)}
svg.sp{vertical-align:middle}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:10px -16px 4px;padding:8px 16px;position:sticky;top:0;z-index:500;background:var(--bg);border-bottom:1px solid var(--line)}.tabs button{font:inherit;font-weight:600;padding:7px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--mut);cursor:pointer}
.tabs button.on{background:var(--acc);border-color:var(--acc);color:var(--bg)}.tabs .cnt{display:inline-block;background:#c2410c;color:#fff;border-radius:9px;font-size:11.5px;padding:0 6px;margin-left:5px;vertical-align:1px}
.prog{display:inline-block;width:90px;height:8px;border-radius:4px;background:var(--line);vertical-align:middle;overflow:hidden;margin-right:6px}.prog i{display:block;height:100%;background:var(--acc)}
.wsc{display:inline-block;min-width:34px;text-align:center;border-radius:6px;padding:2px 6px;font-weight:700;color:#fff}
.src{font-size:11.5px;color:var(--mut)}details.rcn{margin-top:3px;font-size:12px}details.rcn summary{cursor:pointer;color:var(--mut)}details.rcn summary:hover{color:var(--acc)}table.mini{min-width:0;width:auto;margin-top:4px;font-size:11.5px}table.mini th,table.mini td{padding:2px 6px;position:static;cursor:default}table.mini tr.to td{background:var(--chip)}.sold{display:block;font-size:11.5px;color:var(--down);white-space:nowrap}.rev{white-space:normal;font-size:12.5px;max-width:380px;margin-top:3px}
.net{display:block;font-size:11.5px;color:var(--mut)}td.tt{white-space:normal;min-width:230px;max-width:340px}td.wr{white-space:normal;min-width:140px}
.am{white-space:normal;font-size:12.5px;margin-top:3px;max-width:420px}td.inv{min-width:300px;white-space:normal}
a.hist{font-size:11px;color:var(--mut);margin-left:4px}
.ib{cursor:pointer;border:none;background:none;font:inherit;color:var(--mut);padding:0 2px;font-size:15px}.ib.on{color:#d9a400}
.ib.dis{font-size:13px;filter:grayscale(1);opacity:.35}.ib.dis.on{filter:none;opacity:1}tr.disl>td{opacity:.45}tr.disl>td:first-child{opacity:1}
.fot{display:flex;gap:4px;margin:4px 0 2px}.fot img{width:92px;height:66px;object-fit:cover;border-radius:4px;background:var(--chip)} .ib.wn{font-size:14px}.ib.wn:not(.on){filter:grayscale(1);opacity:.35} .why{font-size:11px;color:var(--up);max-width:110px;white-space:normal;line-height:1.2}
.newb{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.3px;color:#fff;background:#c2410c;border-radius:3px;padding:1px 4px;margin-right:3px;cursor:pointer;vertical-align:middle}
.newb.cheap{background:#1f7a4d}tr.isnew>td{background:rgba(217,72,15,.07)}tr.isnew>td:first-child{box-shadow:inset 3px 0 #d9480f}
.news{border:2px solid #c2410c;border-radius:10px;padding:10px 14px;margin:10px 0;background:rgba(217,72,15,.05)}.news[hidden]{display:none}
.news h3{margin:0 0 6px}.news ul{margin:4px 0 8px;padding-left:18px}.news li{margin:2px 0}.news button{font:inherit;padding:4px 10px;border-radius:7px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer;margin-right:6px}
.news button.on{background:#c2410c;color:#fff;border-color:#c2410c}
.news details.rs{margin:2px 0 8px;font-size:13px}.news details.rs summary{cursor:pointer}.news details.rs ul{margin:2px 0}.news h4{margin:8px 0 2px;font-size:14px}.news .nwday{border-top:1px dashed var(--line);padding-top:4px}.news .nwday:first-of-type{border-top:0}.news h4 button{font-size:12px;padding:1px 8px;margin-left:6px}.news button.ib{padding:0 4px;margin-right:2px;border:0;background:none}.news button.ib.on{color:#d9480f;background:none}
#map{height:640px;border-radius:10px;border:1px solid var(--line)}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;margin:8px 0}.dot{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:4px;vertical-align:middle}
textarea.note{width:100%;min-width:220px;font:inherit;font-size:12.5px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);padding:4px}
.kred{display:flex;gap:10px;flex-wrap:wrap;align-items:center;font-size:13px}
/* ---------- karta oferty: ten sam szablon wszędzie (K – wiersz kompaktowy, P – karta, R – szczegóły) */
.oflist{margin-top:10px}.oflist .k-list,.k-list{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--card)}
.of{background:var(--card);color:var(--ink)}
.of .sub{color:var(--mut);font-size:13px}
.of .z{display:inline-block;font-size:12px;font-weight:700;border-radius:6px;padding:0 6px;border:1.5px solid;line-height:18px;vertical-align:1px}
.of .z.A{color:var(--down);border-color:var(--down)}.of .z.B{color:var(--acc);border-color:var(--acc)}.of .z.C{color:var(--warn);border-color:var(--warn)}
.of .adr{font-weight:700;color:var(--ink)}.of .adr:hover{color:var(--acc)}
.of .facts{font-variant-numeric:tabular-nums}.of .facts b{font-weight:600}
.of .dj{font-size:13.5px}.of .dj .ok{color:var(--down);font-weight:600}.of .dj .pl{color:var(--warn);font-weight:600}
.of .chips{display:flex;flex-wrap:wrap;gap:4px}
.of .c{font-size:12.5px;border-radius:14px;padding:1px 8px;white-space:nowrap}
.of .c.at{color:var(--down);border:1px solid var(--down)}.of .c.uw{color:var(--up);background:color-mix(in srgb,var(--up) 10%,transparent)}.of .c.dn{color:var(--down);background:color-mix(in srgb,var(--down) 10%,transparent)}.of .c.mu{color:var(--mut);background:var(--chip)}
.of .pr{font-size:18px;font-weight:700;font-variant-numeric:tabular-nums}
.of .kc{font-size:13px;color:var(--mut);font-variant-numeric:tabular-nums}.of .kc b{color:var(--ink);font-weight:600}
.of .vd{display:inline-block;font-size:12px;font-weight:700;border-radius:5px;padding:1px 6px;background:var(--chip);color:var(--mut)}
.of .vd.w{background:color-mix(in srgb,var(--down) 15%,transparent);color:var(--down)}.of .vd.o{background:color-mix(in srgb,var(--up) 12%,transparent);color:var(--up)}
.of .act{display:flex;gap:2px;align-items:center}
.of .act .ib{width:36px;height:36px;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;font-size:18px;padding:0}
.of .act .ib:hover{background:var(--chip)}.of .act .ib.dis,.of .act .ib.wn:not(.on){filter:grayscale(1);opacity:.75}.of .act .ib.dis.on{filter:none;opacity:1}
.of .act .why{display:none}
.of .ph{background:var(--chip);border-radius:8px;overflow:hidden;display:flex;align-items:center;justify-content:center;color:var(--mut);font-size:12px;text-align:center;padding:2px}
.of .ph img{width:100%;height:100%;object-fit:cover;display:block}.of .ph:has(img){padding:0}
.of .more{font:inherit;font-size:13.5px;color:var(--acc);background:none;border:0;padding:4px 0;cursor:pointer}
.of.over{background:var(--bg);opacity:1}.of.over .adr,.of.over .pr{color:var(--mut)}
.of.disl{opacity:.55}.of.isnew{box-shadow:inset 4px 0 #c2410c}
.of .whyd{font-size:12px;color:var(--up)}
/* K */
.of.k{display:grid;grid-template-columns:64px 42px minmax(210px,1.3fr) minmax(190px,1.2fr) minmax(150px,1fr) minmax(140px,1.1fr) auto;gap:4px 12px;align-items:center;padding:8px 10px;border-bottom:1px solid var(--line)}
.of.k:last-child{border-bottom:0}.of.k .ph{width:64px;height:48px}.of.k .pr{font-size:15px}
.of.k .chips{flex-wrap:nowrap;overflow:hidden}.of.k .scm{display:none}
.of.k .r{grid-column:1/-1}.of.k .actk{display:flex;align-items:center;gap:6px}
/* P */
.of.p{display:grid;grid-template-columns:280px 1fr 220px;gap:6px 16px;padding:12px 14px;border:1px solid var(--line);border-radius:12px;margin-bottom:10px}
.of.p.nofot{grid-template-columns:110px 1fr 220px}
.of.p .phs{display:grid;grid-template-columns:2fr 1fr;grid-template-rows:1fr 1fr;gap:4px;height:160px}
.of.p .phs .ph:first-child{grid-row:1/3}.of.p.nofot .phs{display:block;height:auto}.of.p.nofot .ph{height:86px}
.of.p .hd{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.of.p .hd .adr{font-size:16.5px}
.of.p .main>*{margin:0 0 5px}
.of.p .side{text-align:right;display:flex;flex-direction:column;align-items:flex-end;gap:2px}
.of.p .side .act{margin-top:auto}
.of .cl{font-size:13.5px}.of .cl .tx{color:var(--mut)}
.of details.rcn{margin:0}
/* R */
.of .r{grid-column:1/-1;border-top:1px dashed var(--line);padding-top:10px;margin-top:4px;display:grid;grid-template-columns:1fr 1fr;gap:16px}
.of .r[hidden]{display:none}
.of .r h4{margin:0 0 6px;font-size:12.5px;color:var(--mut);text-transform:uppercase;letter-spacing:.4px}
.of .bars{display:grid;grid-template-columns:80px 1fr 58px;gap:3px 8px;font-size:13px;align-items:center}
.of .pbar{height:8px;background:var(--line);border-radius:4px;overflow:hidden}.of .pbar i{display:block;height:100%;background:var(--acc)}.of .pbar i.neg{background:var(--up)}
.pager{text-align:center;margin:8px 0 16px}.pager button,.sortsel{font:inherit;padding:7px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);cursor:pointer}
.sortsel{padding:5px 8px}
#linked{margin:10px 0}#linked[hidden]{display:none}
.srcdot{font-weight:600}.srcdot.ok{color:var(--down)}.srcdot.bad{color:var(--up)}
details.today{margin:10px 0}details.today>summary{cursor:pointer;font-weight:600}
/* wąskie miejsca (popup mapy) i telefon: wiersz K w pionie */
.leaflet-popup-content .of.k{display:grid;grid-template-columns:64px 1fr;gap:2px 10px;padding:0;border:0;min-width:250px}
.leaflet-popup-content .of.k>.c4,.leaflet-popup-content .of.k .actk{display:none}
.leaflet-popup-content .of.k .ph{grid-row:1/5}.leaflet-popup-content .of.k>div{grid-column:2}.leaflet-popup-content .of.k .scm{display:inline-flex}
.leaflet-popup-content .of.k .chips{flex-wrap:wrap}
@media (max-width:760px){
 body{font-size:15px}.wrap{padding:14px 10px 40px}h1{font-size:20px}
 .tabs{flex-wrap:nowrap;overflow-x:auto;margin:8px -10px 4px;padding:6px 10px;gap:4px;scrollbar-width:none}.tabs button{flex:none;padding:8px 11px}
 .bar{gap:8px}.bar input[type=search]{flex:1 1 100%}.bar label{min-height:32px;display:inline-flex;align-items:center;gap:4px}
 input[type=checkbox]{width:20px;height:20px}.rng input[type=range]{width:120px;height:28px}
 .kpis{flex-wrap:nowrap;overflow-x:auto}.kpi{min-width:150px}
 .src,.of .kc,.of .sub{font-size:13px}
 .news{padding:8px 10px}.news ul{padding-left:0}
 .of.k{grid-template-columns:72px 1fr;gap:3px 10px;padding:10px}
 .of.k .ph{grid-row:1/5;width:72px;height:72px}.of.k>.c4{display:none}.of.k>div{grid-column:2}.of.k .scm{display:inline-flex}
 .of.k .chips{flex-wrap:wrap}.of.k .actk{grid-column:1/-1}.of.k .act{gap:6px}
 .of.p{display:block;padding:0;overflow:hidden}
 .of.p .phs{display:flex;height:210px;overflow-x:auto;scroll-snap-type:x mandatory;gap:2px}
 .of.p .phs .ph{flex:0 0 86%;scroll-snap-align:start;border-radius:0}.of.p .phs .ph:only-child{flex-basis:100%}
 .of.p.nofot .phs{display:none}
 .of.p .main,.of.p .side{padding:0 12px}.of.p .main{padding-top:10px}
 .of.p .side{text-align:left;align-items:stretch;padding-bottom:4px}
 .of.p .side .act{border-top:1px solid var(--line);margin:8px -12px 0;padding:4px 8px;justify-content:space-between}
 .of .act .ib{width:46px;height:44px;font-size:21px}
 .of .r{grid-template-columns:1fr;padding:10px 12px}
}
</style></head><body><div class="wrap">
<h1>Mieszkania – Gdańsk</h1>
<div class="mut" id="meta"></div>
<details class="crit"><summary>Kryteria i założenia</summary><div class="mut" id="critText"></div>
 <div class="kred card" style="margin-top:8px"><b>Kredyt do raty:</b>
  <label>wkład własny <input type="number" id="kWk" step="10000"> zł</label>
  <label>oprocentowanie <input type="number" id="kPr" step="0.05"> %</label>
  <label>okres <input type="number" id="kLa" step="1"> lat</label>
  <span class="mut">Rata liczona od kosztu całkowitego (cena + PCC i prowizja na rynku wtórnym + wykończenie przy stanie deweloperskim) minus wkład.</span></div>
 <div class="card" id="rataInfo" style="margin:8px 0 0;font-size:13px"></div>
</details>
<div class="tabs" id="tabs"></div>
<div id="linked" hidden></div>

<div id="view-new" class="view" hidden>
<div class="news" id="news"></div>
<div id="today"></div>
</div>

<div id="view-best" class="view">
<h2>Wszystkie oferty – od deweloperów i rynek wtórny razem</h2>
<div class="kpis" id="kpi-best"></div>
<div class="bar"><input type="search" id="bQ" placeholder="Szukaj: ulica, dzielnica, inwestycja albo link/numer ogłoszenia…"><select id="bRyn"><option value="">Rynek: oba</option><option value="p">od deweloperów</option><option value="w">wtórny</option></select>
 <select id="bPok"><option value="">Pokoje: wszystkie</option><option value="2">2</option><option value="3">3+</option></select>
 <select id="bAdd"><option value="">Dodane: kiedykolwiek</option><option value="n">nieprzejrzane (NOWE/TANIEJ)</option><option value="0">dzisiaj</option><option value="2">ostatnie 3 dni</option><option value="6">ostatnie 7 dni</option><option value="13">ostatnie 14 dni</option></select>
  <select id="bDj"><option value="">Dojazd: każdy</option><option value="800">do 10 min pieszo</option><option value="1200">do 15 min pieszo</option></select>
 <label><input type="checkbox" id="bLim"> tylko w limicie</label>
 <label class="rng">Pokaż oferty od <input type="range" id="bMin" min="0" max="100" step="5" value="0"> <b id="bMinV">0</b> pkt</label>
 <label><input type="checkbox" id="bInw"> pokaż apartamenty inwestycyjne</label><span class="mut" id="bCount"></span></div>
<div class="bar" style="margin-top:8px"><label class="mut">Sortuj: <select id="bSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option></select></label></div><div class="oflist" id="tb-best"></div>
<p class="mut">Ocena 0–100 jest liczona tak samo dla obu rynków. <b>Strefa</b>: A – Dolny Taras (Wrzeszcz, Oliwa, Przymorze, Zaspa, Żabianka, Strzyża, Śródmieście, Aniołki, Siedlce) +10 pkt i budżet 800 tys.; B – do 850 m pieszo (≈11 min) do tramwaju/SKM albo budowanego tramwaju +5 i budżet 720 tys.; C – reszta, w tym sama planowana PKM, budżet 650 tys. Koszt całkowity ponad budżet strefy – ocena najwyżej 50, ponad budżet +5% – najwyżej 35. <b>Cena</b> (35): kwota (20 – pełne do 650 tys. kosztu całkowitego, zero przy budżecie strefy) + zł/m² na tle mediany ofert z budynków od 2000 r. w dzielnicy (15). <b>Dojazd</b> (30) – prawdziwa droga piesza z OpenStreetMap (80 m ≈ 1 min; „≈” = szacunek z linii prostej × 1,3): tramwaj/SKM do 6 min (500 m) = 30, do 11 min (850 m) = 24, do 15 min (1,2 km) = 15; budowany tramwaj 26 / 20 / 12; planowana PKM Południe 18 / 14 / 9 i nie spełnia warunku dojazdu. Dalej niż 15 min od tramwaju/SKM: sama PKM – najwyżej 65, inaczej najwyżej 40, a dalej niż ok. 20 min (1,6 km) – najwyżej 25. Wielkość (15), wiek budynku (10), dodatki (10: parking, komórka, balkon; winda przyjęta jako standard). <b>Atuty</b> (−3…10, zielone): siłownia na osiedlu +4 (plenerowa +1), taras/balkon/loggia od 8 m² +3, od 15 m² +5, czynsz do 8 zł/m² lub bez czynszu +4, do 10 zł/m² +2, „niski czynsz” w opisie +1; czynsz od 17 zł/m² −3. Życie okolicy (OpenStreetMap, 1 km): sypialnia −8, spokojnie −3, żywo +3, tętniąco +6. Położenie niepewne (np. długa ulica bez numeru): najwyżej 60; werdykt „odpuść”: najwyżej 40; „warte obejrzenia”: +5.</p>
</div>

<div id="view-dev" class="view" hidden>
<h2>Mieszkania od deweloperów</h2>
<div class="kpis" id="kpi-dev"></div>
<div class="bar"><input type="search" id="dQ" placeholder="Szukaj: inwestycja, lokal…"><select id="dInv"><option value="">Wszystkie inwestycje</option></select>
 <select id="dPok"><option value="">Pokoje: wszystkie</option><option value="2">2</option><option value="3">3</option><option value="4">4</option></select>
 <label><input type="checkbox" id="dLim" checked> tylko w limicie</label><label><input type="checkbox" id="dGym"> tylko z siłownią</label><label class="mut">Sortuj: <select id="dSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option><option value="chg:1">zmiana od 1. ceny</option></select></label><span class="mut" id="dCount"></span></div>
<div class="oflist" id="tb-dev"></div>
<h2>Zmiany cen w ostatnich 30 dniach</h2><ul class="list" id="dChanges"></ul>
<h2>Zniknęły z oferty (90 dni)</h2><ul class="list" id="dGone"></ul>
</div>

<div id="view-inw" class="view" hidden>
<h2>Apartamenty inwestycyjne (ceny netto, przy odliczeniu 23% VAT)</h2>
<div class="kpis" id="kpi-inw"></div>
<div class="bar"><select id="aInv"><option value="">Wszystkie inwestycje</option></select><label><input type="checkbox" id="aLim" checked> tylko w limicie</label><label class="mut">Sortuj: <select id="aSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option></select></label><span class="mut" id="aCount"></span></div>
<div class="oflist" id="tb-inw"></div>
<p class="mut">Apartamenty inwestycyjne to zwykle lokale usługowe: 23% VAT, trudniejszy kredyt (wkład 20–30%), bez ulgi mieszkaniowej. Rata liczona od ceny netto – zakłada odliczenie VAT.</p>
</div>

<div id="view-invs" class="view" hidden>
<h2>Inwestycje</h2>
<div class="kpis" id="kpi-invs"></div>
<div class="bar"><select id="iTyp"><option value="m">Mieszkaniowe</option><option value="i">Apartamenty inwestycyjne</option><option value="">Wszystkie</option></select><span class="mut" id="iCount"></span></div>
<div class="tablebox"><table><thead><tr><th data-s="fav"></th><th data-s="name">Inwestycja i udogodnienia</th><th data-s="available" class="n">Dostępne / łącznie</th><th data-s="soldpct">Sprzedane</th><th data-s="reserved" class="n">Rezerwacje</th><th data-s="in_limit" class="n">W kryteriach</th><th data-s="best" class="n">Najlepsza ocena</th><th data-s="min_price" class="n">Najtańsze</th><th data-s="min_ppm" class="n">Od zł/m²</th><th data-s="oddanie">Oddanie</th><th data-s="chg30" class="n">Zmiany cen (30 dni)</th><th>Deweloper</th><th>Moja notatka</th></tr></thead><tbody id="tb-invs"></tbody></table></div>
<p class="mut">☆ dodaje całą inwestycję do Mojej listy. Notatki przy inwestycjach <span class="gdzieZapis">zapisują się w tej przeglądarce</span> (te same widać w Mojej liście).</p>
<p class="mut">„Łącznie” = wszystkie lokale wystawione w inwestycji (także sprzedane), wg deweloperuch.pl, strony dewelopera lub dane.gov.pl; „?” = źródło tego nie podaje. Kliknij nazwę, żeby zobaczyć mieszkania.</p>
</div>

<div id="view-wt" class="view" hidden>
<h2>Rynek wtórny – Otodom i trojmiasto.pl</h2>
<div class="kpis" id="kpi-wt"></div>
<div class="bar"><input type="search" id="wQ" placeholder="Szukaj: tytuł, ulica, dzielnica albo link/numer ogłoszenia…"><select id="wAdd"><option value="">Dodane: kiedykolwiek</option><option value="n">nieprzejrzane (NOWE/TANIEJ)</option><option value="0">dzisiaj</option><option value="2">ostatnie 3 dni</option><option value="6">ostatnie 7 dni</option><option value="13">ostatnie 14 dni</option></select><select id="wDist"><option value="">Wszystkie dzielnice</option></select>
 <label class="rng">Pokaż oferty od <input type="range" id="wMin" min="0" max="100" step="5" value="0"> <b id="wMinV">0</b> pkt</label>
 <select id="wDj"><option value="">Dojazd: każdy</option><option value="800">do 10 min pieszo</option><option value="1200">do 15 min pieszo</option></select>
 <label><input type="checkbox" id="wLim"> tylko w limicie</label><label><input type="checkbox" id="wGym"> z siłownią</label><label><input type="checkbox" id="wTar"> z dużym tarasem/balkonem</label><label><input type="checkbox" id="wHid" checked> ukryj odrzucone</label><label class="mut">Sortuj: <select id="wSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option><option value="year:-1">rok budowy</option></select></label><span class="mut" id="wCount"></span></div>
<div class="oflist" id="tb-wt"></div>
<p class="mut">Duplikaty z różnych portali są połączone (najtańsze źródło na górze). ✕ ukrywa ogłoszenie. Położenie z portali bywa przybliżone – takie ogłoszenia mają dopisek przy uwagach i ocenę najwyżej 60–80.</p>
<h2>Zniknęły z ogłoszeń (30 dni)</h2><ul class="list" id="wGone"></ul>
</div>

<div id="view-map" class="view" hidden>
<h2>Mapa</h2>
<div class="bar"><label><input type="checkbox" id="mDev" checked> inwestycje</label><label><input type="checkbox" id="mWt" checked> rynek wtórny</label>
 <label class="rng">Ogłoszenia od <input type="range" id="mMin" min="0" max="100" step="5" value="0"> <b id="mMinV">0</b> pkt</label>
 <label><input type="checkbox" id="mTram"> przystanki tramwajowe</label><label><input type="checkbox" id="mFav"> tylko moja lista</label></div>
<div class="legend"><span><span class="dot" style="background:#1f7a4d"></span>ocena 75+</span><span><span class="dot" style="background:#3c7d6e"></span>60–74</span><span><span class="dot" style="background:#8a6a1f"></span>45–59</span><span><span class="dot" style="background:#77776f"></span>poniżej 45</span>
<span>■ inwestycja – liczba = ocena najlepszego mieszkania w limicie (szary „–” = brak w limicie)</span><span>● ogłoszenie z rynku wtórnego</span><span style="color:#7a3fb3">★ planowana PKM Południe</span><span style="color:#2f5d8a">◆ SKM/PKM</span><span>– – przebiegi PKM Południe i nowego tramwaju (orientacyjnie)</span></div>
<div id="map"></div>
</div>

<div id="view-fav" class="view" hidden>
<h2>Moja lista</h2>
<p class="mut">Gwiazdka ☆ przy każdej ofercie lub inwestycji dodaje ją tutaj. Lista i notatki <span class="gdzieZapis">zapisują się w tej przeglądarce</span>. „Zmiana” = różnica ceny od dodania.</p>
<div class="bar" id="bkBar"><button id="bkSave" type="button">Zapisz kopię listy</button><button id="bkLoad" type="button">Wczytaj kopię…</button><input type="file" id="bkFile" accept=".json,application/json" hidden><span class="mut" id="bkInfo"></span></div>
<h2>Inwestycje</h2>
<div class="tablebox"><table><thead><tr><th></th><th>Inwestycja</th><th class="n">Dostępne</th><th class="n">W kryteriach</th><th class="n">Najlepsza ocena</th><th class="n">Najtańsze</th><th class="n">Od zł/m²</th><th>Oddanie</th><th>Notatka</th></tr></thead><tbody id="tb-favinv"></tbody></table></div>
<h2>Mieszkania</h2>
<div class="bar"><label class="mut">Sortuj: <select id="fSort" class="sortsel"><option value="added:1">kolejność dodania</option><option value="score:-1">ocena</option><option value="price:1">cena</option><option value="kosztT:1">koszt całkowity</option><option value="chg:1">zmiana ceny od dodania</option><option value="dist:1">dojazd</option></select></label></div>
<div class="oflist" id="tb-fav"></div>
</div>

<div id="health" class="mut" style="margin-top:28px"></div>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO" crossorigin="anonymous"></script>
<script>
const D=__DATA__;
const $=id=>document.getElementById(id);
const fmt=x=>x==null||isNaN(x)?'–':Math.round(x).toLocaleString('pl-PL'), pct=x=>(x>0?'+':'')+(x*100).toFixed(1)+'%';
const day=s=>new Date(s+'T00:00:00'), ago=(s,n)=>s&&(day(D.today)-day(s))/864e5<=n;
const addOk=(x,v)=>!v||(v==='n'?(isNew(x)||isCheaper(x)):(ago(x.first_seen,+v)&&x.first_seen!==D.wtFirst&&!(x.kind==='p'&&x.first_seen<=(INVFIRST[x.investment]||''))));
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const uu=s=>/^https?:\/\//i.test(String(s??''))?esc(s):'#';   // link z ogłoszenia: tylko http(s), z escapowaniem
const LS={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const scColor=s=>s==null?'#888':s>=75?'#1f7a4d':s>=60?'#3c7d6e':s>=45?'#8a6a1f':'#77776f';
const scBadge=x=>x.score==null?'<span class="mut">–</span>':`<span class="wsc" style="background:${scColor(x.score)}" title="${x.parts?Object.entries(x.parts).map(([k,v])=>k+': '+v).join(', '):''}">${x.score}</span>`;

// ---------- kredyt
const KC=D.kredyt||{};let K=Object.assign({wk:KC.wklad_wlasny||200000,pr:KC.oprocentowanie_proc||5.35,la:KC.lata||25},LS.get('kredyt',{}));
$('kWk').value=K.wk;$('kPr').value=K.pr;$('kLa').value=K.la;
function rata(total){if(!total)return null;const kw=Math.max(0,total-K.wk),i=K.pr/100/12,n=K.la*12;return kw<=0?0:kw*i/(1-Math.pow(1+i,-n))}
const kosztTip=k=>k?`cena ${fmt(k.cena)}${k.pcc?' + PCC '+fmt(k.pcc):''}${k.prowizja?' + prowizja '+fmt(k.prowizja):''}${k.wykonczenie?' + wykończenie '+fmt(k.wykonczenie):''}${k.remont?' + remont (🔨) '+fmt(k.remont):''} = ${fmt(k.total)} zł`:'';

// ---------- dane
const atp=x=>(x.atuty||[]).reduce((a,b)=>a+(b.p||0),0);
// atuty (zielone): siłownia, duży taras, niski czynsz, parking…; w podpowiedzi rozbicie punktów
const atutyHtml=x=>{const a=x.atuty||[];if(!a.length)return '';const pk=a.filter(b=>b.p);const tt=pk.length?'atuty +'+atp(x)+': '+pk.map(b=>b.t.replace(/^\S+ /,'')+' +'+b.p).join(', '):'';return a.map(b=>`<span class="chip at"${tt?` title="${esc(tt)}"`:''}>${esc(b.t)}</span>`).join(' ')};
const P=D.flats.filter(r=>r.active).map(r=>{const h=r.history;const first=h.length?h[0][1]:null;let last=null;
 for(let i=h.length-1;i>0;i--){if(h[i][1]!==h[i-1][1]){last={d:h[i][0],p:h[i][1],prev:h[i-1][1]};break}}
 return Object.assign(r,{id:'p:'+r.key,kind:'p',atuty:r.atuty||[],atp:atp(r),ppm:r.price?r.price/r.size:null,netto:r.price?r.price/1.23:null,ppmn:r.price?r.price/1.23/r.size:null,
  chg:first&&r.price?r.price/first-1:null,last,lastchg:last?last.d:'',title:r.investment+' – '+r.name,url:r.dev_url||'',area:r.size,
  dist:Math.min(r.tram?r.tram[0]:1e9,r.kolej?r.kolej[0]:1e9)})});
const W=(D.wt||[]).map(x=>Object.assign(x,{id:'w:'+x.key,kind:'w',url:x.sources[0].url,ppm:x.price/x.area,dist:Math.min(x.tram?x.tram[0]:1e9,x.kolej?x.kolej[0]:1e9,x.budowa?x.budowa[0]:1e9),notes:x.notes||[],atuty:x.atuty||[],atp:atp(x)}));
const adr=x=>x.kind==='p'?[x.investment+(x.name?' – '+x.name:''),x.district].filter(Boolean).join(', '):([x.street,x.district].filter(Boolean).join(', ')||'(adres nieznany)');
const tlink=x=>x.kind==='p'?`<a href="${uu(x.url)}" target="_blank"><b>${esc(adr(x))}</b></a>`:`<a href="${uu(x.url)}" target="_blank"><b>${esc(adr(x))}</b></a> <span class="mut">– ${esc((x.title||'').slice(0,70))}</span>`;
// miniatury zdjęć z portalu (ładowane bezpośrednio z portalu, bez wysyłania adresu raportu)
// Otodom (olxcdn): mała wersja zdjęcia przez ;s=…, żeby na telefonie nie ładować 1200 px
const fotki=x=>x.photos&&x.photos.length?`<div class="fot">${x.photos.slice(0,3).map(u=>`<a href="${uu(x.url||(x.sources&&x.sources[0].url))}" target="_blank"><img src="${uu(/olxcdn\.com\/.*\/image$/.test(u)?u+';s=276x200':u)}" loading="lazy" referrerpolicy="no-referrer" alt="" onerror="this.parentNode.remove()"></a>`).join('')}</div>`:'';
const recalc=()=>{P.concat(W).forEach(x=>{x.rata=x.koszt?rata(x.koszt.total):null;x.kosztT=x.koszt?x.koszt.total:null})};recalc();
const isInw=r=>r.typ==='inwestycyjny';
const devRows=P.filter(r=>!isInw(r)), inwRows=P.filter(isInw), wtAct=W.filter(x=>x.active);
const GD=(D.mediany||{})._gdansk;
// pierwszy dzień śledzenia inwestycji – lokale z tego dnia to nie „nowości na rynku”
const INVFIRST={};D.flats.forEach(r=>{if(!INVFIRST[r.investment]||r.first_seen<INVFIRST[r.investment])INVFIRST[r.investment]=r.first_seen});
// „w ofercie od”: deweloperuch – pierwsza cena w historii (serwis śledzi od ~02.2025); Otodom – data pierwszego wystawienia;
// pozostałe – dzień, w którym aplikacja zobaczyła ofertę (jeśli to nie pierwszy dzień śledzenia)
const DEWMIN=P.filter(r=>r.source==='deweloperuch'&&r.history.length).reduce((m,r)=>r.history[0][0]<m?r.history[0][0]:m,'9999');
P.forEach(r=>{if(r.source==='deweloperuch'&&r.history.length){const d=r.history[0][0].slice(0,10);if(d>DEWMIN.slice(0,10))r.listed=d;else r.listedPre=d}
 else if(r.first_seen>(INVFIRST[r.investment]||''))r.listed=r.first_seen;else r.listedPre=INVFIRST[r.investment]});
W.forEach(x=>{if(!x.listed){if(x.first_seen>D.wtFirst)x.listed=x.first_seen;else x.listedPre=D.wtFirst}});
P.concat(W).forEach(x=>x.since=x.listed||x.listedPre);
const fmtD=s=>s?s.slice(8,10)+'.'+s.slice(5,7)+'.'+s.slice(0,4):'';
// ---------- ceny transakcyjne (RCN): budynek oferty, sprzedaż zniknętych
const RCNDO=D.rcnDo||'', RI=D.rcnInw||{};
const rcnOf=x=>x?(x.kind==='p'||(!x.sources&&x.investment)?RI[x.investment]:x.rcn):null;
const mr=s=>s?s.slice(5,7)+'.'+s.slice(0,4):'';
const tys=v=>v==null?'–':v>=1e6?(v/1e6).toLocaleString('pl-PL',{maximumFractionDigits:2})+' mln':Math.round(v/1000)+' tys.';
const rcnTr=t=>`${mr(t.d)}: ${t.pow.toLocaleString('pl-PL',{maximumFractionDigits:1})} m², p. ${t.p??'?'}, ${tys(t.cena)} zł (${fmt(t.ppm)} zł/m²${t.dod?' za sam lokal':''})${t.ryn==='pierwotny'?' od dewelopera':''}`;
function rcnBox(x){const r=rcnOf(x);if(!r)return'';const dev=x.kind==='p'||!x.sources;
 if(!r.n_all)return dev?'':`<div class="src">RCN: brak transakcji w ${dev?'najbliższym budynku':'budynku'} (dane do ${mr(RCNDO)})</div>`;
 const head=`${dev?'Transakcje w najbliższym budynku':'Transakcje w budynku'}${r.przybl&&!dev?' (przybl.)':''}: ${r.n} w 5 lat${r.n_all>r.n?` (+${r.n_all-r.n} starszych)`:''}, ostatnia ${rcnTr(r.last)}`;
 const rows=r.lista.map(t=>`<tr class="${t.to?'to':''}"><td>${fmtD(t.d)}</td><td class="n">${t.pow.toFixed(2)}</td><td class="n">${t.p??'?'}</td><td class="n">${t.izb??''}</td><td class="n">${fmt(t.cena)}</td><td class="n">${fmt(t.ppm)}</td><td>${t.ryn==='pierwotny'?'od dewelopera':t.ryn==='wtorny'?'wtórny':''}${t.dod?' · w tym '+fmt(t.dod)+' zł poza lokalem (garaż, miejsce, komórka…)':''}${t.n>1?' · jeden akt na '+t.n+' lokale':''}${t.to?' · <b>metraż i piętro jak w ofercie</b>':''}</td></tr>`).join('');
 return `<details class="rcn"><summary>${esc(head)}</summary><div class="src">${esc(r.adres||'')}${r.przybl?` – <b>${dev?'najbliższy budynek z transakcjami, nie budynek inwestycji':'budynek przybliżony'}</b>${r.odl!=null?' ('+r.odl+' m od punktu oferty)':''}`:''} · akty notarialne z Rejestru Cen Nieruchomości; <b>dane do ${mr(RCNDO)}</b> (rejestr jest opóźniony) · sprawdzone ${fmtD(r.pobrano)}</div><table class="mini"><tr><th>Akt</th><th>m²</th><th>p.</th><th>izby</th><th>Cena zł</th><th>zł/m²</th><th></th></tr>${rows}</table></details>`}
const soldTxt=x=>{const s=x&&x.rcn&&x.rcn.sprzedane;return s?`<span class="sold" title="Akt ${fmtD(s.d)}: ${s.pow} m², p. ${s.p??'?'}, ${fmt(s.cena)} zł${s.dod?' (w tym '+fmt(s.dod)+' zł poza lokalem: garaż, miejsce, komórka…)':''}, ${fmt(s.ppm)} zł/m² za lokal. RCN, dane do ${mr(RCNDO)}.${s.pewne?'':' Kilka podobnych lokali w budynku – dopasowanie niepewne.'}">sprzedane za ${tys(s.cena)} (akt ${s.d.slice(0,7)})${s.pewne?'':'?'}</span>`:''};
const ileDni=s=>{const n=Math.round((day(D.today)-day(s))/864e5);return n<=0?'dziś':n===1?'wczoraj':n<60?n+' dni':Math.round(n/30.4)+' mies.'};
const sinceCell=x=>x.listed?`<td class="n" title="w ofercie od ${fmtD(x.listed)}">${fmtD(x.listed)}<span class="net">${ileDni(x.listed)}</span></td>`
 :`<td class="n mut" title="dokładna data nieznana – oferta była już ${fmtD(x.listedPre)}, przy pierwszym pobraniu">≤ ${fmtD(x.listedPre)}</td>`;

// ---------- KARTA OFERTY – jeden szablon dla każdego miejsca w raporcie
// oferta(x,'K') – wiersz kompaktowy (nowości, zmiany cen, mapa); oferta(x,'P') – karta (listy ofert, Moja lista);
// „Szczegóły” rozwija w tej samej karcie poziom R (rozbicie oceny i kosztu, pełny Claude, źródła, historia, notatka).
const ONLINE=typeof window!=='undefined'&&!!window.__LS;   // wersja z logowaniem: stan wspólny w Supabase
const PMAX={cena:35,strefa:10,dojazd:30,wielkosc:15,wiek:10,dodatki:10,atuty:10,okolica:6,wnetrze:10};
const PNAZ={cena:'cena',strefa:'strefa',dojazd:'dojazd',wielkosc:'wielkość',wiek:'wiek budynku',dodatki:'dodatki',atuty:'atuty',okolica:'okolica',wnetrze:'wnętrze (Wasza ocena)'};
const STREFA_T={A:'strefa A – Dolny Taras (budżet 800 tys.)',B:'strefa B – do ok. 11 min pieszo do tramwaju/SKM (budżet 720 tys.)',C:'strefa C – peryferia / tylko planowana PKM (budżet 650 tys.)'};
const ofStrefa=x=>x.strefa?`<span class="z ${x.strefa}" title="${STREFA_T[x.strefa]}">${x.strefa}</span>`:'';
const ofUrl=x=>x.url||(x.sources&&x.sources[0]&&x.sources[0].url)||'';
const ofAdr=x=>x.kind==='p'?esc(x.investment+(x.name?' – '+x.name:'')):esc(x.street||(x.title||'').slice(0,60)||'(adres nieznany)');
const ofTytul=x=>x.kind==='p'?(isInw(x)?'apartament inwestycyjny':'od dewelopera')+(x.developer?' · '+esc(x.developer):''):esc(x.title||'');
// przystanki: [ikona, nazwa, metry pieszo, trasa policzona?, klasa koloru]; PKM zawsze z dopiskiem „plan.”
function ofStops(x){const s=[];
 if(x.tram&&x.tram[0]<2000)s.push(['🚋',x.tram[1],x.tram,'ok']);
 if(x.kolej&&x.kolej[0]<2000)s.push(['🚆',String(x.kolej[1]).replace('Gdańsk ','SKM '),x.kolej,'ok']);
 if(x.budowa&&x.budowa[0]<1600)s.push(['🚧','tramwaj w budowie',x.budowa,'']);
 if(x.pkm&&x.pkm[0]<1600)s.push(['🚆',String(x.pkm[1]).replace(' (planowana)','')+' (plan.)',x.pkm,'pl']);
 return s.sort((a,b)=>(a[3]==='pl')-(b[3]==='pl')||a[2][0]-b[2][0]).map(([i,n,t,c])=>({i,n,t,c:c==='ok'&&t[0]>1200?'':c}))}
const ofStop=s=>`<span class="${s.c}">${s.i} ${walkTxt(s.t)}</span> ${esc(s.n)}`;
const ofDj1=x=>{const s=ofStops(x),t=s.find(o=>o.c!=='pl')||s[0];return t?`<span class="dj">${ofStop(t)}</span>`:'<span class="dj mut">daleko od tramwaju/SKM</span>'};
const ofDj=x=>{const s=ofStops(x).slice(0,2);return `<span class="dj">${s.length?s.map(ofStop).join(' · '):'<span class="mut">daleko od tramwaju/SKM</span>'}${x.zycie?' · '+zycieTxt(x.zycie):''}</span>`};
const ofRok=x=>x.kind==='p'?(((D.info||{})[x.investment]||{}).oddanie?'oddanie '+((D.info||{})[x.investment].oddanie).slice(0,7):'nowe'):(x.year?x.year+' r.':'rok ?');
const ofFakty=(x,krotko)=>{const a=x.area||x.size;return `<span class="facts"><b>${a?a.toLocaleString('pl-PL',{maximumFractionDigits:1}):'?'} m²</b> · ${x.rooms??'?'} pok. · piętro ${x.floor??'?'}${x.floors?'/'+x.floors:''}${krotko?'':' · '+ofRok(x)+(x.rent?` · czynsz ${fmt(x.rent)} zł`:'')}</span>`};
const vsDz=x=>{if(!x.ratio)return '';const p=Math.round((x.ratio-1)*100);return `<span class="${p<=-5?'down':p>=15?'up':''}" title="zł/m² (z wykończeniem, bez parkingu) na tle mediany ofert z budynków od 2000 r. w dzielnicy">${p>0?'+':''}${p}% vs dzielnica</span>`};
// uwagi (czerwone) i atuty (zielone) – ten sam zestaw dla dewelopera i rynku wtórnego
function ofUwagi(x){const u=[];
 (x.kind==='p'?(x.snotes||[]).filter(n=>!n.startsWith('apartament')):(x.notes||[])).forEach(n=>u.push(['uw',n]));
 if(x.status==='reserved')u.push(['uw','rezerwacja']);
 if(x.kind==='p'&&x.chg!=null&&x.chg>=0.05)u.push(['uw','podwyżka '+pct(x.chg)+' od 1. ceny']);
 if(x.kind==='p'&&x.chg!=null&&x.chg<=-0.02)u.push(['dn','obniżka '+pct(x.chg)+' od 1. ceny']);
 if(x.drop&&x.drop.now<x.drop.prev)u.push(['dn','obniżka '+pct(x.drop.now/x.drop.prev-1)]);
 const s=x.listed||x.listedPre;if(x.kind==='p'&&s&&(day(D.today)-day(s))/864e5>180)u.push(['mu','długo w ofercie – negocjuj']);
 if(x.pinned)u.push(['mu','dodane ręcznie']);
 if(x.in_limit===false)u.push(['mu','poza kryteriami']);
 return u}
function ofAtuty(x){const a=(x.atuty||[]).map(b=>['at',b.t,b.p]);if(x.gym&&!a.some(b=>/siłownia/.test(b[1])))a.push(['at','🏋 siłownia',0]);return a}
const ofChip=([k,t,p])=>`<span class="c ${k}"${p?` title="+${p} pkt w ocenie"`:''}>${k==='uw'?'⚠ ':''}${esc(t)}</span>`;
// najpierw najważniejsza uwaga (czerwona), potem atuty, potem reszta uwag
function ofChips(x,max){const u=ofUwagi(x),a=ofAtuty(x),i0=u.findIndex(c=>c[0]==='uw');let all=(i0>=0?[u[i0]]:[]).concat(a,u.filter((c,i)=>i!==i0));
 if(!all.length)return '';let more='';if(max&&all.length>max){more=`<span class="c mu">+${all.length-max}</span>`;all=all.slice(0,max)}
 return `<div class="chips">${all.map(ofChip).join('')}${more}</div>`}
const VD=v=>/warte/.test(v||'')?'w':/odpu|odrzu/.test(v||'')?'o':'';
const ofClaude=(x,dl)=>x.review?`<div class="cl"><span class="vd ${VD(x.review.verdict)}">Claude: ${esc(x.review.verdict||'ocena')}</span> <span class="tx">${esc(dl?x.review.text:(x.review.text||'').slice(0,140)+((x.review.text||'').length>140?'…':''))}</span></div>`:'';
const ofSince=x=>x.listed?`w ofercie od ${fmtD(x.listed)} (${ileDni(x.listed)})`:x.listedPre?`w ofercie od ≤ ${fmtD(x.listedPre)}`:'';
const ofFoto=(x,i,ph)=>{const p=x.photos||[],u=p[i];if(!u)return i===0?`<div class="ph">${x.kind==='p'?'🏗 '+esc(x.investment||''):'brak zdjęć'}</div>`:(ph?'<div class="ph"></div>':'');
 const src=/olxcdn\.com\/.*\/image$/.test(u)?u+(i===0?';s=552x400':';s=276x200'):u;
 return `<a class="ph" href="${uu(ofUrl(x))}" target="_blank" rel="noopener"><img src="${uu(src)}" loading="lazy" referrerpolicy="no-referrer" alt="" onerror="this.remove()"></a>`};
const ofCena=x=>isInw(x)?`${fmt(x.netto)} zł netto`:`${fmt(x.price)} zł`;
// akcje zawsze w tej samej kolejności: ☆ lista · 👎 · 😍 wnętrze (rynek wtórny) · ✓ przejrzane (nowe/taniej) · ✕ ukryj (wtórny)
const ofAkcje=x=>`<div class="act">${`<button class="ib ${FAV[x.id]?'on':''}" data-fav="${esc(x.id)}" title="${FAV[x.id]?'Na Mojej liście – kliknij, żeby usunąć':'Dodaj do Mojej listy'}">${FAV[x.id]?'★':'☆'}</button>`}${disBtn(x.id,x)}${wnBtn(x)}${isNew(x)||isCheaper(x)?`<button class="ib" data-seen="${esc(x.id)}" title="Oznacz jako przejrzane">✓</button>`:''}${x.kind==='w'&&x.key?`<button class="ib" data-hide="${esc(x.key)}" title="Ukryj ogłoszenie">✕</button>`:''}</div>`;
const ofKlasy=x=>[isNew(x)||isCheaper(x)?'isnew':'',disOf(x)?'disl':'',x.in_limit===false||x.active===false?'over':''].join(' ');
const ofDis=x=>{const d=disOf(x);return d&&d.why?`<div class="whyd">👎 ${esc(d.why)}</div>`:''};
const OPEN={};
const ofMore=x=>`<button class="more" data-open="${esc(x.id)}">${OPEN[x.id]?'Zwiń szczegóły ▴':'Szczegóły ▾'}</button>`;
const ofR=(x,o)=>`<div class="r" data-r="${esc(x.id)}"${OPEN[x.id]?'':' hidden'}>${OPEN[x.id]?ofSzczegoly(x,o):''}</div>`;
// o – dodatki z miejsca wywołania: {fav:wpis z Mojej listy, extra:html pod nagłówkiem}
function oferta(x,lvl,o){o=o||{};const id=esc(x.id),cls=ofKlasy(x);
 if(lvl==='K')return `<div class="of k ${cls}" data-of="${id}" data-lvl="K">${ofFoto(x,0)}<div class="c4">${scBadge(x)}</div>
  <div class="c1"><span class="scm">${scBadge(x)}</span> ${newBadge(x)} <a class="adr" href="${uu(ofUrl(x))}" target="_blank" rel="noopener">${ofAdr(x)}</a>, <span class="sub">${esc(x.district||'')}</span> ${ofStrefa(x)}${o.extra||''}</div>
  <div class="c2"><span class="pr">${tys(x.kind==='p'&&isInw(x)?x.netto:x.price)}</span> <span class="kc" title="${kosztTip(x.koszt)}">koszt ${x.koszt?tys(x.koszt.total):'?'}</span> · ${ofFakty(x,1)}</div>
  <div class="c3">${ofDj1(x)}</div><div class="c3" style="min-width:0">${ofChips(x,1)}</div>
  <div class="actk">${ofAkcje(x)}${ofMore(x)}</div>${ofR(x,o)}</div>`;
 const nofot=!(x.photos&&x.photos.length);
 return `<article class="of p ${cls}${nofot?' nofot':''}" data-of="${id}" data-lvl="P">
  <div class="phs">${ofFoto(x,0)}${nofot?'':ofFoto(x,1,1)+ofFoto(x,2,1)}</div>
  <div class="main">
   <div class="hd">${scBadge(x)}${newBadge(x)}<a class="adr" href="${uu(ofUrl(x))}" target="_blank" rel="noopener">${ofAdr(x)}</a><span class="sub">${esc(x.district||'')}</span>${ofStrefa(x)}</div>
   <div class="sub">${ofTytul(x)}${o.extra||''}</div>
   <div>${ofFakty(x)}</div>
   <div>${ofDj(x)}</div>
   ${ofChips(x)}${ofDis(x)}
   ${ofClaude(x)}
   ${rcnBox(x)}${x.active===false?`<div class="sub"><b>zniknęło z oferty</b>${x.gone_date?' '+fmtD(x.gone_date):''} ${soldTxt(x)}</div>`:''}
   ${o.fav?`<textarea class="note" data-note="${id}" rows="2" placeholder="Wasza notatka – np. obejrzane, zadzwonić…">${esc(o.fav.note||'')}</textarea>`:''}
   ${ofMore(x)}
  </div>
  <div class="side">
   <div class="pr">${ofCena(x)}</div>
   ${isInw(x)?`<div class="kc">brutto ${fmt(x.price)} zł</div>`:''}
   <div class="kc">${fmt(isInw(x)?x.ppmn:x.ppm)} zł/m²</div>${x.ratio?`<div class="kc">${vsDz(x)}</div>`:''}
   <div class="kc" title="${kosztTip(x.koszt)}">koszt całkowity <b>${x.koszt?tys(x.koszt.total):'?'}</b></div>
   <div class="kc">rata <b>${x.rata!=null?fmt(x.rata)+' zł':'–'}</b></div>
   ${o.fav?`<div class="kc">dodane ${fmtD(o.fav.added)}${o.chg!=null&&Math.abs(o.chg)>=1e-4?` · <span class="${o.chg<0?'down':'up'}">${pct(o.chg)}</span>`:''}</div>`:''}
   <div class="kc">${ofSince(x)}</div>
   ${ofAkcje(x)}
  </div>${ofR(x,o)}</article>`}
// poziom R – szczegóły (rysowane dopiero po rozwinięciu)
function ofSzczegoly(x,o){const p=x.parts||{},f=o&&o.fav?null:FAV[x.id];
 const bars=Object.keys(PMAX).filter(k=>k in p).map(k=>{const v=p[k],m=PMAX[k];return `<span>${PNAZ[k]}</span><span class="pbar"><i class="${v<0?'neg':''}" style="width:${Math.min(100,Math.abs(v)/m*100)}%"></i></span><span class="sub">${v>0?'+':''}${v} / ${m}</span>`}).join('');
 const src=x.kind==='w'?(x.sources||[]).map(s=>`<a href="${uu(s.url)}" target="_blank" rel="noopener">${esc(s.source)}</a>${s.seller?' · '+esc(String(s.seller).slice(0,30)):''} · ${fmt(s.price)} zł`).join('<br>')
  :`<a href="${uu(x.url)}" target="_blank" rel="noopener">strona lokalu</a>${x.dev_url?` · <a href="${uu(x.dev_url)}" target="_blank" rel="noopener">strona inwestycji</a>`:''}${x.history_url?` · <a href="${uu(x.history_url)}" target="_blank" rel="noopener">historia ceny (deweloperuch)</a>`:''}`;
 const hist=x.history&&x.history.length>1?`${spark(x.history)} <span class="sub">${x.history.map(h=>fmtD(h[0])+': '+fmt(h[1])).slice(-4).join(' → ')}</span>`:'<span class="sub">bez zmian ceny</span>';
 return `<div><h4>Dlaczego ${x.score??'–'} pkt</h4>${bars?`<div class="bars">${bars}</div>`:'<span class="sub">brak rozbicia</span>'}
  <h4 style="margin-top:12px">Koszt całkowity</h4><div class="kc">${x.koszt?kosztTip(x.koszt):'?'} → rata ${x.rata!=null?fmt(x.rata)+' zł':'–'} <span class="mut">(wkład ${fmt(K.wk)} zł, ${K.pr}%, ${K.la} lat)</span></div>
  <h4 style="margin-top:12px">Dojazd i okolica</h4><div class="src">${dojazd(x)}</div></div>
 <div>${x.review?`<h4>Claude – ${esc(x.review.verdict||'')} <span class="mut" style="text-transform:none">(${fmtD(x.review.date)})</span></h4><p class="cl" style="margin:0 0 10px">${esc(x.review.text)}</p>`:''}
  <h4>Historia ceny</h4><div style="margin-bottom:10px">${hist}</div>
  <h4>Źródła</h4><div class="kc" style="margin-bottom:10px">${src}<br>${ofSince(x)}</div>
  ${o&&o.fav?'':'<h4>Nasza notatka</h4>'}${o&&o.fav?'':f?`<textarea class="note" data-note="${esc(x.id)}" rows="2" placeholder="np. obejrzane, zadzwonić…">${esc(f.note||'')}</textarea>`:'<span class="sub">Dodaj ofertę do Mojej listy (☆), żeby zapisać notatkę.</span>'}
  <div style="margin-top:10px"><a href="#o=${encodeURIComponent(x.id)}" class="sub" data-link="${esc(x.id)}">🔗 link do tej oferty</a></div></div>`}
document.addEventListener('click',e=>{const b=e.target.closest('[data-open]');if(!b)return;e.preventDefault();const id=b.dataset.open,x=ofFind(id);if(!x)return;
 OPEN[id]=!OPEN[id];document.querySelectorAll('[data-of]').forEach(c=>{if(c.dataset.of!==id)return;const r=c.querySelector(':scope>.r');
  if(r){r.hidden=!OPEN[id];if(OPEN[id]&&!r.innerHTML)r.innerHTML=ofSzczegoly(x,{fav:c.closest('#tb-fav')?FAV[id]:null})}c.querySelectorAll('[data-open]').forEach(m=>m.textContent=OPEN[id]?'Zwiń szczegóły ▴':'Szczegóły ▾')})});
document.addEventListener('click',e=>{const a=e.target.closest('[data-link]');if(!a)return;e.preventDefault();const u=location.href.split('#')[0]+'#o='+encodeURIComponent(a.dataset.link);
 history.replaceState(null,'',u);if(navigator.clipboard)navigator.clipboard.writeText(u).then(()=>{a.textContent='🔗 skopiowano link'},()=>{})});
document.addEventListener('input',e=>{const t=e.target.closest('textarea[data-note]');if(!t||!FAV[t.dataset.note])return;FAV[t.dataset.note].note=t.value;LS.set('fav',FAV)});
const FAVX={};   // oferty z Mojej listy, których nie ma już w aktywnych (zniknięte lokale deweloperów)
const ofFind=id=>ALL().find(y=>y.id===id)||FAVX[id]||null;
// lista kart ze stronicowaniem: najpierw 40, potem „pokaż kolejne”
const PAGE={};
function ofList(el,arr,lvl,key,o){const n=PAGE[key]||40;el.innerHTML=arr.length?arr.slice(0,n).map(x=>oferta(x,lvl,o&&o(x))).join('')+(arr.length>n?`<div class="pager"><button data-page="${key}">Pokaż kolejne (${Math.min(40,arr.length-n)} z ${arr.length-n})</button></div>`:''):'<p class="mut">Nic nie pasuje do filtrów.</p>'}
document.addEventListener('click',e=>{const b=e.target.closest('[data-page]');if(!b)return;const k=b.dataset.page;PAGE[k]=(PAGE[k]||40)+40;({best:renderBest,dev:renderDev,inw:renderInw,wt:renderWt,fav:renderFav})[k]()});

// ---------- ulubione i ukryte
let FAV=LS.get('fav',{}), HID=LS.get('wtHidden',{});
const ALL=()=>P.concat(W);
// ---------- nowości od Twojej ostatniej wizyty: SEEN[id] = cena, którą widziałeś (zapisywane w przeglądarce)
let SEEN=LS.get('seen',null), NEWONLY=false, NEWALL=false;
const watched=()=>P.filter(r=>r.score!=null).concat(W.filter(x=>x.active));
if(!SEEN){SEEN={};const y=new Date(Date.parse(D.today+'T12:00:00Z')-864e5).toISOString().slice(0,10);
 watched().forEach(x=>{if((x.first_seen||'')<y)SEEN[x.id]=x.price});LS.set('seen',SEEN);LS.set('lastVisit',y)}
const isNew=x=>x&&x.id&&x.score!=null&&!(x.id in SEEN);
const isCheaper=x=>x&&x.id&&(x.id in SEEN)&&SEEN[x.id]&&x.price&&x.price<SEEN[x.id];
const newBadge=x=>isNew(x)?`<span class="newb" data-seen="${esc(x.id)}" title="Nowe od Twojej ostatniej wizyty – kliknij, żeby oznaczyć jako przejrzane">NOWE</span>`
 :isCheaper(x)?`<span class="newb cheap" data-seen="${esc(x.id)}" title="Taniej niż przy Twojej ostatniej wizycie (było ${fmt(SEEN[x.id])} zł) – kliknij, żeby oznaczyć jako przejrzane">TANIEJ</span>`:'';
const markSeen=ids=>{ids.forEach(id=>{const x=ALL().find(y=>y.id===id);if(x)SEEN[id]=x.price});LS.set('seen',SEEN)};
document.addEventListener('click',e=>{const b=e.target.closest('[data-seen]');if(!b)return;e.preventDefault();markSeen([b.dataset.seen]);renderAll()});
// podsumowanie ostatniego pobrania z rynku wtórnego: ile ogłoszeń, ile nowych, ile już znanych, ile odpadło i dlaczego
const rsHtml=()=>{const r=D.runStats;if(!r||!r.total)return '';const od=r.odrz.reduce((a,b)=>a+b[1],0);
 const kn=r.znane.map(z=>`<li><a href="${uu(z.url)}" target="_blank">${esc(z.adr)}</a> · ${z.area?z.area.toFixed(0)+' m² · ':''}${z.price?fmt(z.price)+' zł · ':''}<span class="mut">znane od ${fmtD(z.od)}</span></li>`).join('');
 return `<details class="rs"><summary><b>Pobranie ${fmtD(r.day)}:</b> skrypt znalazł ${r.total} ogłoszeń z rynku wtórnego → <b>${r.nowe} nowych w raporcie</b> (z nich w Twoim limicie: ${W.filter(x=>x.first_seen===r.day&&x.in_limit).length}, reszta tylko w listach), ${r.znane.length} już znanych (ponownie wystawione lub z innego portalu), ${od} odpadło na kryteriach <span class="mut">(szczegóły)</span></summary>
 <div class="mut" style="margin:4px 0 0 14px">Odpadło: ${r.odrz.map(([w,n])=>`${esc(w)} – ${n}`).join(' · ')||'nic'}</div>
 ${kn?`<div style="margin:4px 0 0 14px"><span class="mut">Już znane (liczone od pierwszego pojawienia się, więc nie są „nowe”):</span><ul>${kn}</ul></div>`:''}</details>`};
function renderNews(){const nw=watched().filter(isNew),ch=watched().filter(isCheaper),box=$('news');
 const lv=LS.get('lastVisit',null);const all=nw.concat(ch);
 if(!all.length){const rs=rsHtml();box.hidden=!NEWONLY&&!rs;box.innerHTML=(NEWONLY||rs?'<b>Nie ma nic nowego od Twojej ostatniej wizyty.</b> ':'')+rs+(NEWONLY?'<button id="nwOnly" class="on">Pokaż wszystko</button>':'');const b=$('nwOnly');if(b)b.onclick=()=>{NEWONLY=false;renderAll()};return}
 box.hidden=false;const lim=all.filter(x=>x.in_limit).sort((a,b)=>b.score-a.score);
 // ta sama karta co w pozostałych zakładkach (poziom K); przy TANIEJ – o ile spadła cena
 const li=x=>oferta(x,'K',{extra:isCheaper(x)?` <span class="down">było ${fmt(SEEN[x.id])}, ${pct(x.price/SEEN[x.id]-1)}</span>`:''});
 const DN=['niedziela','poniedziałek','wtorek','środa','czwartek','piątek','sobota'];
 const dl=d=>{const t=D.today,y=new Date(Date.parse(t+'T12:00:00Z')-864e5).toISOString().slice(0,10);return (d===t?'dziś, ':d===y?'wczoraj, ':'')+DN[new Date(d+'T12:00:00Z').getUTCDay()]+' '+fmtD(d)};
 const G={};lim.forEach(x=>{const k=isNew(x)?'n'+(x.first_seen||''):'c';(G[k]=G[k]||[]).push(x)});
 const keys=Object.keys(G).sort((a,b)=>a==='c'?1:b==='c'?-1:b.localeCompare(a));
 const PER=8;let hidden=0;
 const sec=k=>{const arr=G[k],show=NEWALL?arr:arr.slice(0,PER);hidden+=arr.length-show.length;
  return `<div class="nwday"><h4>${k==='c'?'Taniej niż przy Twojej ostatniej wizycie':k.slice(1)===D.today?'Nowe – dodane przez skrypt '+dl(k.slice(1)):'Zaległe, jeszcze nieprzejrzane – dodane '+dl(k.slice(1))} <span class="mut">(${arr.length})</span> <button class="nwDay" data-k="${k}" title="Oznacz te oferty jako przejrzane">✓ przejrzane</button></h4><div class="k-list">${show.map(li).join('')}</div>${arr.length>show.length?`<p class="mut" style="margin:4px 0">+ ${arr.length-show.length} więcej</p>`:''}</div>`};
 const body=keys.map(sec).join('');
 box.innerHTML=`<h3>Nowe od Twojej ostatniej wizyty${lv?' ('+fmtD(lv)+')':''}: ${nw.length} ofert${ch.length?`, ${ch.length} taniej`:''} <span class="mut">· w Twoim limicie: ${lim.length} · ☆ dodaje do Mojej listy</span></h3>`+
  rsHtml()+(lim.length?body+(hidden||NEWALL?`<p><a href="#" id="nwMore">${NEWALL?'zwiń':`pokaż wszystkie (jeszcze ${hidden})`}</a></p>`:''):'<p class="mut">Żadna nie mieści się w limicie.</p>')+
  `<button id="nwOnly" class="${NEWONLY?'on':''}">${NEWONLY?'Pokaż wszystko':'Pokaż tylko nowe w zakładkach'}</button><button id="nwSeen">Oznacz wszystkie jako przejrzane ✓</button><button id="nwDisAll">👎 Nie podoba mi się – wszystkie nowe</button>
  <span class="mut">Oferty zostają tu, dopóki nie klikniesz „✓ przejrzane”. Nowe są oznaczone <span class="newb">NOWE</span> / <span class="newb cheap">TANIEJ</span> i wyróżnione we wszystkich zakładkach.</span>`;
 $('nwOnly').onclick=()=>{NEWONLY=!NEWONLY;renderAll()};
 const mo=$('nwMore');if(mo)mo.onclick=e=>{e.preventDefault();NEWALL=!NEWALL;renderNews()};
 box.querySelectorAll('.nwDay').forEach(b=>b.onclick=()=>{markSeen(G[b.dataset.k].map(x=>x.id));renderAll()});
 $('nwSeen').onclick=()=>{markSeen(all.map(x=>x.id));LS.set('lastVisit',D.today);NEWONLY=false;renderAll()}
 $('nwDisAll').onclick=()=>{const why=prompt(`Oznaczyć wszystkie ${all.length} nowe oferty jako „nie podoba mi się”? Powód (opcjonalnie):`,'');if(why===null)return;
  all.forEach(x=>{if(!DIS[x.id])DIS[x.id]={date:D.today,why:why.trim()}});LS.set('dislike',DIS);markSeen(all.map(x=>x.id));LS.set('lastVisit',D.today);NEWONLY=false;renderAll()}}
// 👎 nie podoba mi się: DIS[id] = {date, why}; id oferty ('p:…'/'w:…') albo całej inwestycji ('inv:Nazwa')
let DIS=LS.get('dislike',{});
// migracja: oferta z rynku wtórnego mogła wcześniej mieć inne id (inne ogłoszenie z tej samej grupy) –
// przenosimy „przejrzane”, ulubione, ukryte i 👎 na obecne id, żeby stare oferty nie wracały jako NOWE
(()=>{let ch={};const cp=(st,name,id,al)=>{if(id in st)return;const a=al.find(k=>k in st);if(a!==undefined){st[id]=st[a];ch[name]=st}};
 W.forEach(x=>{const al=(x.keys||[]).filter(k=>k!==x.key);if(!al.length)return;
  cp(SEEN,'seen','w:'+x.key,al.map(k=>'w:'+k));cp(FAV,'fav','w:'+x.key,al.map(k=>'w:'+k));
  cp(DIS,'dislike','w:'+x.key,al.map(k=>'w:'+k));cp(HID,'wtHidden',x.key,al)});
 Object.entries(ch).forEach(([n,st])=>LS.set(n,st))})();
// 😍/😐/🔨 ocena wnętrza (wspólna dla pary): WN[id]={v:'ladne'|'moze'|'remont', date}. Tylko rynek wtórny.
// 😍 = premia w ocenie; 🔨 = koszt generalnego remontu doliczony do kosztu całkowitego (rata, punkty za kwotę, budżet strefy).
let WN=LS.get('wnetrze',{});
const WNC=Object.assign({remont_zl_m2:2500,ladne_pkt:8,kwota_pelne:650000},D.wnetrze||{});
const WNI={ladne:'😍',moze:'😐',remont:'🔨'},WNT={ladne:'ładne',moze:'może być',remont:'do remontu'},WNO=[null,'ladne','moze','remont'];
const wnBtn=x=>{if(!x||x.kind!=='w')return '';const w=WN[x.id];
 return `<button class="ib wn ${w?'on':''}" data-wn="${esc(x.id)}" title="${w?'Wnętrze: '+WNT[w.v]+(w.v==='remont'?' (+'+fmt(WNC.remont_zl_m2)+' zł/m² do kosztu)':w.v==='ladne'?' (+'+WNC.ladne_pkt+' pkt)':'')+' – kliknij, żeby zmienić':'Oceń wnętrze (klikaj): 😍 ładne → 😐 może być → 🔨 do remontu → bez oceny'}">${w?WNI[w.v]:'😍'}</button>`};
function applyWn(){W.forEach(x=>{if(x.score0===undefined){x.score0=x.score;x.koszt0=x.koszt;x.parts0=x.parts}
 x.score=x.score0;x.koszt=x.koszt0;x.parts=x.parts0;const w=WN[x.id];if(!w||x.score==null)return;
 if(w.v==='ladne'){x.score=Math.min(100,x.score+WNC.ladne_pkt);x.parts=Object.assign({},x.parts0,{wnetrze:WNC.ladne_pkt})}
 if(w.v==='remont'&&x.koszt0&&x.area){const r=Math.round(x.area*WNC.remont_zl_m2),t0=x.koszt0.total,t1=t0+r,lim=x.cena_max||800000,KP=WNC.kwota_pelne;
  const kw=t=>t<=KP?20:lim>KP?Math.max(0,20*(lim-t)/(lim-KP)):0;const d=Math.round(kw(t0)-kw(t1));
  let sc=x.score-d;if(t1>lim*1.05)sc=Math.min(sc,35);else if(t1>lim)sc=Math.min(sc,50);
  x.score=Math.max(0,sc);x.koszt=Object.assign({},x.koszt0,{remont:r,total:t1});x.parts=Object.assign({},x.parts0,{wnetrze:x.score-x.score0})}})}
applyWn();recalc();
document.addEventListener('click',e=>{const b=e.target.closest('[data-wn]');if(!b)return;const id=b.dataset.wn,cur=WN[id]?WN[id].v:null;
 const nx=WNO[(WNO.indexOf(cur)+1)%WNO.length];if(nx)WN[id]={v:nx,date:D.today};else delete WN[id];
 LS.set('wnetrze',WN);applyWn();recalc();renderAll()});
const disOf=x=>x&&(DIS[x.id]||(x.investment&&DIS['inv:'+x.investment])||(x.name&&x.available!=null&&DIS['inv:'+x.name])||(x.same_as&&DIS[x.same_as.id]))||null;
const disBtn=(id,x)=>{const d=DIS[id],inh=!d&&disOf(x);return `<button class="ib dis ${d||inh?'on':''}" data-dis="${esc(id)}" title="${d?'Nie podoba mi się'+(d.why?': '+esc(d.why):'')+' – kliknij, żeby cofnąć':inh?'Nie podoba mi się cała inwestycja'+(inh.why?': '+esc(inh.why):''):'Nie podoba mi się – przesuń na koniec listy'}">👎</button>${(d||inh)&&(d||inh).why?`<div class="why">${esc((d||inh).why)}</div>`:''}`};
const favBtn=x=>newBadge(x)+`<button class="ib ${FAV[x.id]?'on':''}" data-fav="${x.id}" title="Moja lista">${FAV[x.id]?'★':'☆'}</button>`+(x.id?disBtn(x.id,x):'')+wnBtn(x);
document.addEventListener('click',e=>{const b=e.target.closest('[data-dis]');if(!b)return;const id=b.dataset.dis;
 if(DIS[id])delete DIS[id];else{const why=prompt('Co Ci się nie podoba? (opcjonalnie – np. „sypialnia”, „ciemne”, „za mały balkon”)','');if(why===null)return;DIS[id]={date:D.today,why:why.trim()};if(!id.startsWith('inv:'))markSeen([id])}
 LS.set('dislike',DIS);renderAll()});
// wiersze z 👎 – wyszarzone (po każdym renderowaniu tabel)
const markDis=()=>document.querySelectorAll('tbody tr').forEach(tr=>{const b=tr.querySelector('.ib.dis.on');tr.classList.toggle('disl',!!b);tr.classList.toggle('isnew',!!tr.querySelector('.newb'))});
let _mdT=null;new MutationObserver(()=>{clearTimeout(_mdT);_mdT=setTimeout(markDis,0)}).observe(document.body,{childList:true,subtree:true});
document.addEventListener('click',e=>{const b=e.target.closest('[data-fav]');if(!b)return;const id=b.dataset.fav,x=ALL().find(y=>y.id===id);
 if(FAV[id])delete FAV[id];else FAV[id]={added:D.today,price:x?x.price:null,note:''};LS.set('fav',FAV);renderAll()});
// inwestycje: ulubione (favInv) i notatki (invNote) – osobno, żeby notatka została po zdjęciu gwiazdki
let FAVI=LS.get('favInv',{}), INOTE=LS.get('invNote',{});
const favInvBtn=n=>`<button class="ib ${FAVI[n]?'on':''}" data-favinv="${esc(n)}" title="Moja lista">${FAVI[n]?'★':'☆'}</button>`;
const invNoteBox=n=>`<textarea class="note" data-invnote="${esc(n)}" rows="2" placeholder="np. dzwoniłem, promocja do…">${esc(INOTE[n]||'')}</textarea>`;
document.addEventListener('click',e=>{const b=e.target.closest('[data-favinv]');if(!b)return;const n=b.dataset.favinv;
 if(FAVI[n])delete FAVI[n];else FAVI[n]={added:D.today};LS.set('favInv',FAVI);renderAll()});
document.addEventListener('input',e=>{const t=e.target.closest('textarea[data-invnote]');if(!t)return;const n=t.dataset.invnote;
 if(t.value)INOTE[n]=t.value;else delete INOTE[n];LS.set('invNote',INOTE);
 document.querySelectorAll('textarea[data-invnote]').forEach(o=>{if(o!==t&&o.dataset.invnote===n)o.value=t.value})});

// ---------- nagłówek
const C=D.crit,CI=D.critInw||C,WC=D.wtCfg||{};
$('meta').textContent=`Stan na ${D.today}${D.lastRun?' · ostatnie pobranie '+D.lastRun.replace('T',' '):''} · ${devRows.length} mieszkań od deweloperów, ${inwRows.length} apartamentów inwestycyjnych, ${wtAct.length} ogłoszeń z rynku wtórnego (śledzone, także ponad limitem).`;
$('critText').innerHTML=`<b>Mieszkania:</b> od ${C.metraz_min} m², od ${C.pietro_min}. piętra, do ${fmt(C.limit_zl_m2)} zł/m² i ${fmt(C.cena_max)} zł; śledzone też do ${fmt(C.obserwuj_do_zl_m2)} zł/m² i ${fmt(C.obserwuj_do_ceny)} zł (wyszarzone). `+
 `<b>Apartamenty inwestycyjne:</b> od ${CI.metraz_min} m², do ${fmt(CI.limit_zl_m2)} zł/m² i ${fmt(CI.cena_max)} zł ${CI.limit_netto?'netto':'brutto'}. `+
 (WC.cena_max?`<b>Rynek wtórny:</b> do ${fmt(WC.cena_max)} zł i ${fmt(WC.limit_zl_m2)} zł/m², od ${WC.metraz_min} m², od ${WC.pietro_min}. piętra, budynki od ${WC.rok_min} r., min. 2 pokoje. `:'')+
 `<b>Mediany transakcji</b> w dzielnicach: deweloperuch.pl (RCN), II kw. 2026; Gdańsk ${fmt(GD)} zł/m².`;

// ---------- panel „od wczoraj”
// „Od wczoraj”: tylko to, czego nie ma w nowościach (zmiany cen, obniżki, nowe oceny Claude, zniknięcia) – zwinięte
function renderToday(){const y=new Date(Date.parse(D.today+'T12:00:00Z')-864e5).toISOString().slice(0,10),since=d=>d&&d>=y;
 const sec=(t,arr)=>arr.length?`<h4 style="margin:10px 0 4px">${t} <span class="mut">(${arr.length})</span></h4><div class="k-list">${arr.slice(0,10).join('')}</div>${arr.length>10?`<p class="mut">i ${arr.length-10} więcej…</p>`:''}`:'';
 const zm=(a,b,d)=>` <span class="${b<a?'down':'up'}">${fmt(a)} → ${fmt(b)} (${pct(b/a-1)})</span>`;
 const pChg=P.filter(r=>r.last&&since(r.last.d)).map(r=>oferta(r,'K',{extra:zm(r.last.prev,r.last.p)}));
 const wDrop=W.filter(x=>x.active&&x.drop&&since(x.drop.date)&&x.drop.now<x.drop.prev).map(x=>oferta(x,'K',{extra:zm(x.drop.prev,x.drop.now)}));
 const rev=W.filter(x=>x.active&&x.review&&since(x.review.date)&&!isNew(x)).sort((a,b)=>(b.score??0)-(a.score??0)).map(x=>oferta(x,'K',{extra:` <span class="sub">Claude: ${esc(x.review.verdict||'')}</span>`}));
 const gone=D.flats.filter(r=>!r.active&&since(r.gone_date)).map(r=>`<li>${esc(r.investment)} – ${esc(r.name)} · ${fmt(r.price)} zł</li>`).concat(W.filter(x=>!x.active&&since(x.gone_date)).map(x=>`<li><a href="${uu(x.url)}" target="_blank" rel="noopener">${esc(x.street||x.title)}</a>${x.district?', '+esc(x.district):''} · ${fmt(x.price)} zł</li>`));
 const n=pChg.length+wDrop.length+rev.length+gone.length;
 $('today').innerHTML=`<details class="today card"><summary>Inne zmiany od wczoraj <span class="mut">(${n}: zmiany cen, obniżki, oceny Claude, zniknięte)</span></summary>`+
  (n?sec('Zmiany cen – deweloperzy',pChg)+sec('Obniżki – rynek wtórny',wDrop)+sec('Nowe oceny Claude (starsze oferty)',rev)+(gone.length?`<h4 style="margin:10px 0 4px">Zniknęły z oferty <span class="mut">(${gone.length})</span></h4><ul>${gone.slice(0,15).join('')}</ul>`:''):'<p class="mut">Nic się nie zmieniło.</p>')+'</details>'}

// ---------- KPI
const kpi=(t,v,s)=>`<div class="kpi"><span class="mut">${t}</span><b>${v}</b>${s?`<small>${s}</small>`:''}</div>`;
const median=a=>{const b=a.filter(x=>x!=null).sort((x,y)=>x-y);return b.length?b[Math.floor(b.length/2)]:null};
const best=a=>a.slice().sort((x,y)=>(y.score??-1)-(x.score??-1))[0];
function kpis(){
 const pl=devRows.filter(r=>r.in_limit), il=inwRows.filter(r=>r.in_limit), wl=wtAct.filter(x=>x.in_limit);
 const all=pl.concat(wl), b=best(all), cheapR=all.filter(x=>x.rata!=null).sort((x,y)=>x.rata-y.rata)[0];
 $('kpi-best').innerHTML=kpi('Ofert w limicie (oba rynki)',all.length,`od deweloperów ${pl.length} · wtórny ${wl.length}`)+
  kpi('Z oceną 70+',all.filter(x=>x.score>=70).length,'warte uwagi wg oceny')+
  kpi('Najwyższa ocena',b?b.score:'–',b?esc(b.title).slice(0,60):'')+
  kpi('Najniższa rata',cheapR?fmt(cheapR.rata)+' zł':'–',cheapR?esc(cheapR.title).slice(0,60)+` · wkład ${fmt(K.wk)} zł`:'');
 const ch7=devRows.filter(r=>r.last&&ago(r.last.d,7)), cp=pl.slice().sort((a,b)=>a.price-b.price)[0];
 $('kpi-dev').innerHTML=kpi('Mieszkań w limicie',`${pl.length} z ${devRows.length}`,`w ${new Set(pl.map(r=>r.investment)).size} inwestycjach; reszta śledzona (wyszarzona)`)+
  kpi('Najtańsze w limicie',cp?fmt(cp.price)+' zł':'–',cp?`${esc(cp.investment)}, ${cp.size.toFixed(0)} m², ${cp.rooms??'?'} pok.`:'')+
  kpi('Mediana zł/m² (w limicie)',fmt(median(pl.map(r=>r.ppm))),`transakcje w Gdańsku: ${fmt(GD)} zł/m²`)+
  kpi('Zmiany cen (7 dni)',`${ch7.filter(r=>r.last.p<r.last.prev).length} ↓ · ${ch7.filter(r=>r.last.p>r.last.prev).length} ↑`,'obniżki · podwyżki');
 const ci=il.slice().sort((a,b)=>a.netto-b.netto)[0];
 $('kpi-inw').innerHTML=kpi('Apartamentów w limicie',`${il.length} z ${inwRows.length}`,'limit liczony od ceny netto')+
  kpi('Najtańszy (netto)',ci?fmt(ci.netto)+' zł':'–',ci?`${esc(ci.investment)}, ${ci.size.toFixed(0)} m²`:'')+
  kpi('Mediana netto zł/m²',fmt(median(il.map(r=>r.ppmn))),'w limicie');
 const n7=wtAct.filter(x=>ago(x.first_seen,7)&&x.first_seen!==D.wtFirst&&x.in_limit), d7=wtAct.filter(x=>x.drop&&ago(x.drop.date,7)&&x.drop.now<x.drop.prev);
 $('kpi-wt').innerHTML=kpi('Ogłoszeń w limicie',`${wl.length} z ${wtAct.length}`,'aktywne, po połączeniu duplikatów')+
  kpi('Z oceną 70+',wl.filter(x=>x.score>=70).length,`60+: ${wl.filter(x=>x.score>=60).length}`)+
  kpi('Nowe w limicie (7 dni)',n7.length,`obniżki (7 dni): ${d7.length}`)+
  kpi('Mediana zł/m² ogłoszeń',fmt(median(wl.map(x=>x.ppm))),`transakcje w Gdańsku: ${fmt(GD)} zł/m²`);
 const IV=D.invs||[];
 $('kpi-invs').innerHTML=kpi('Śledzone inwestycje',IV.length,`apartamentowe: ${IV.filter(i=>i.typ==='inwestycyjny').length}`)+
  kpi('Lokali w ofercie',fmt(IV.reduce((s,i)=>s+i.available+i.reserved,0)),`w Twoich kryteriach: ${IV.reduce((s,i)=>s+(i.in_limit||0),0)}`)+
  kpi('Z siłownią',IV.filter(i=>i.gym).length,IV.filter(i=>i.gym).map(i=>i.name).join(', '));
 $('tabs').querySelector('[data-v="fav"]').textContent=`Moja lista (${Object.keys(FAV).length+Object.keys(FAVI).length})`;
 const nn=watched().filter(x=>(isNew(x)||isCheaper(x))&&x.in_limit).length;$('tabs').querySelector('[data-v="new"]').innerHTML='Nowe'+(nn?`<span class="cnt">${nn}</span>`:'')}

// ---------- wspólne
function spark(h){if(!h||h.length<2)return'';const Wd=90,H=22,ps=h.map(x=>x[1]),mn=Math.min(...ps),mx=Math.max(...ps),t0=+day(h[0][0]),t1=+day(D.today)||t0+1;
 const X=d=>((+day(d)-t0)/Math.max(1,t1-t0))*Wd,Y=p=>mx===mn?H/2:H-2-(p-mn)/(mx-mn)*(H-4);let path='';
 h.forEach((x,i)=>{path+=(i?`H${X(x[0]).toFixed(1)}V`:`M${X(x[0]).toFixed(1)},`)+Y(x[1]).toFixed(1)});path+=`H${Wd}`;
 const c=ps[ps.length-1]<ps[0]?'var(--down)':ps[ps.length-1]>ps[0]?'var(--up)':'var(--mut)';
 return `<svg class="sp" width="${Wd}" height="${H}"><path d="${path}" fill="none" stroke="${c}" stroke-width="1.6"/></svg>`}
// t = [pieszo_m, nazwa, prosto_m, czy_policzona_trasa]; minuty przy 80 m/min; „≈” = szacunek (linia prosta × 1,3)
const walkTxt=t=>{const mi=Math.max(1,Math.round(t[0]/80));return `<span title="pieszo ${Math.round(t[0])} m${t[3]?' (trasa OpenStreetMap)':' – szacunek'}, w linii prostej ${Math.round(t[2]??t[0])} m">${t[3]?'':'≈'}${mi} min</span>`};
const ZYC={'sypialnia':'#b3412e','spokojnie':'#a07a2c','żywo':'#3c7d6e','tętniąco':'#1f7a4d'};
const zycieTxt=z=>z?`<span style="color:${ZYC[z.kat]};font-weight:600" title="życie okolicy (OpenStreetMap, 1 km): indeks ${z.ind}; ${z.lokale} lokali, ${z.sklepy} sklepów${z.park?', park do 500 m':''}">okolica: ${z.kat}</span> <span class="mut">${z.lokale} lok.${z.park?' · park':''}</span>`:'';
const dojazd0=x=>([zycieTxt(x.zycie),x.tram&&x.tram[0]<2000?`tramwaj ${esc(x.tram[1])} ${walkTxt(x.tram)}`:'',x.kolej&&x.kolej[0]<2000?`kolej ${esc(x.kolej[1].replace('Gdańsk ',''))} ${walkTxt(x.kolej)}`:'',x.budowa&&x.budowa[0]<1600?`tramwaj w budowie ${esc(x.budowa[1])} ${walkTxt(x.budowa)}`:'',x.pkm&&x.pkm[0]<1600?`${esc(x.pkm[1].replace(' (planowana)',''))} ${walkTxt(x.pkm)} (plan.)`:''].filter(Boolean).join('<br>')||'<span class="mut">daleko</span>');
const STREFA={A:'strefa A – Dolny Taras',B:'strefa B – blisko tramwaju/SKM',C:'strefa C – peryferia / tylko PKM'};
const dojazd=x=>(x.strefa?`<span class="chip${x.strefa==='A'?' at':x.strefa==='C'?' warn':''}" title="budżet i premia zależą od strefy (config.json → strefy)">${STREFA[x.strefa]}</span><br>`:'')+dojazd0(x);
const sortState={};
function sorter(tbId,def,defDir,render){sortState[tbId]={k:def,d:defDir};document.querySelectorAll(`#${tbId}`).forEach(tb=>tb.closest('table').querySelectorAll('th[data-s]').forEach(th=>th.onclick=()=>{const s=sortState[tbId],k=th.dataset.s;s.d=s.k===k?-s.d:(['title','name','investment','district','lastchg','first_seen','oddanie','since'].includes(k)?1:-1);s.k=k;render()}))}
// „nie podoba mi się” zawsze na końcu listy, niezależnie od sortowania
const doSort=(a,tbId)=>{const {k,d}=sortState[tbId];if(NEWONLY&&tbId!=='tb-invs')a=a.filter(x=>isNew(x)||isCheaper(x));return a.sort((x,y)=>{const dx=disOf(x)?1:0,dy=disOf(y)?1:0;if(dx!==dy)return dx-dy;const p=x[k],q=y[k];if(p==null)return 1;if(q==null)return -1;return(typeof p==='string'?p.localeCompare(q,'pl'):p-q)*d})};
const rataCell=x=>`<td class="n" title="${kosztTip(x.koszt)}">${x.rata!=null?fmt(x.rata):'–'}</td>`;

// ---------- wszystkie oferty
function renderBest(){const ry=$('bRyn').value,pk=$('bPok').value,inw=$('bInw').checked;
 const lim=$('bLim').checked,dj=+$('bDj').value||0,q=$('bQ').value;
 let v=P.filter(r=>(inw||!isInw(r))).concat(W.filter(x=>x.active&&!HID[x.key]));
 v=v.filter(x=>(!lim||x.in_limit)&&(!dj||Math.min(x.dist,x.pkm?x.pkm[0]:1e9)<=dj)&&qHit(x,(x.title||'')+' '+(x.street||'')+' '+(x.district||'')+' '+(x.investment||''),q));
 const bm=+$('bMin').value;$('bMinV').textContent=bm;
 const ad=$('bAdd').value;v=v.filter(x=>addOk(x,ad)&&(x.score??0)>=bm&&(!ry||x.kind===ry)&&(!pk||(pk==='2'?x.rooms===2:(x.rooms||0)>=3)));
 v=doSort(v,'tb-best');$('bCount').textContent=v.length+' ofert';ofList($('tb-best'),v,'P','best')}

// ---------- deweloperzy / apartamenty
// wyszukiwanie bez wielkości liter i polskich znaków: „kolodzieja” znajdzie „Kołodzieja”
const nq=t=>String(t||'').toLowerCase().replace(/ł/g,'l').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
// wyszukiwarka: tekst w tytule/ulicy/dzielnicy albo numer / wklejony link ogłoszenia (pasuje do każdej kopii, też po zmianie tytułu)
const qHit=(x,hay,raw)=>{raw=String(raw||'').trim();if(!raw)return true;const urls=(x.sources||[]).map(s=>s.url||'').join(' ');
 const num=(raw.match(/ogl(\d{5,})/i)||raw.match(/-(ID[0-9A-Za-z]{4,})/)||raw.match(/^(\d{6,})$/)||[])[1];
 return num?urls.includes(num):nq(hay+' '+urls).includes(nq(raw))};
function renderDev(){const q=nq($('dQ').value),inv=$('dInv').value,pk=$('dPok').value,lim=$('dLim').checked,gym=$('dGym').checked;
 let v=devRows.filter(r=>(!lim||r.in_limit)&&(!gym||r.gym)&&(!inv||r.investment===inv)&&(!pk||String(r.rooms)===pk)&&(!q||nq(r.investment+' '+r.name).includes(q)));
 v=doSort(v,'tb-dev');$('dCount').textContent=v.length+' mieszkań';ofList($('tb-dev'),v,'P','dev')}
function renderInw(){const inv=$('aInv').value,lim=$('aLim').checked;
 let v=inwRows.filter(r=>(!lim||r.in_limit)&&(!inv||r.investment===inv));v=doSort(v,'tb-inw');$('aCount').textContent=v.length+' lokali';ofList($('tb-inw'),v,'P','inw')}
function fillSel(id,vals){vals.forEach(i=>{const o=document.createElement('option');o.value=o.textContent=i;$(id).appendChild(o)})}
fillSel('dInv',[...new Set(devRows.map(r=>r.investment))].sort((a,b)=>a.localeCompare(b,'pl')));
fillSel('aInv',[...new Set(inwRows.map(r=>r.investment))].sort((a,b)=>a.localeCompare(b,'pl')));
// zmiany i zniknięte (deweloperzy + apartamenty)
(function(){const ev=[];P.forEach(r=>{const h=r.history;for(let i=1;i<h.length;i++)if(h[i][1]!==h[i-1][1]&&ago(h[i][0],30))ev.push({r,d:h[i][0],p:h[i][1],prev:h[i-1][1]})});
 ev.sort((a,b)=>b.d.localeCompare(a.d));
 $('dChanges').innerHTML=ev.slice(0,80).map(e=>`<li><span class="mut">${e.d}</span> · <a href="${uu(e.r.url)}" target="_blank">${esc(e.r.title)}</a> · ${e.r.size.toFixed(1)} m² · ${fmt(e.prev)} → <b>${fmt(e.p)} zł</b> <span class="${e.p<e.prev?'down':'up'}">${pct(e.p/e.prev-1)}</span></li>`).join('')||'<li class="mut">Brak zmian.</li>';
 const g=D.flats.filter(r=>!r.active&&r.gone_date&&ago(r.gone_date,90)).sort((a,b)=>b.gone_date.localeCompare(a.gone_date));
 $('dGone').innerHTML=g.map(r=>`<li><span class="mut">${r.gone_date}</span> · ${esc(r.investment)} – ${esc(r.name)} · ${r.size.toFixed(1)} m² · ostatnio ${fmt(r.price)} zł</li>`).join('')||'<li class="mut">Nic.</li>'})();

// ---------- inwestycje
const chg30={};P.forEach(r=>{const h=r.history;for(let i=1;i<h.length;i++)if(h[i][1]!==h[i-1][1]&&ago(h[i][0],30))chg30[r.investment]=(chg30[r.investment]||0)+1});
const IVL=(D.invs||[]).map(v=>Object.assign(v,{soldpct:v.total?1-(v.available+v.reserved)/v.total:null,chg30:chg30[v.name]||0,
 best:(best(P.filter(r=>r.investment===v.name&&r.in_limit))||{}).score??null,oddanie:((D.info||{})[v.name]||{}).oddanie||''}));
function renderInvs(){IVL.forEach(i=>i.fav=FAVI[i.name]?1:0);const ty=$('iTyp').value;LS.set('invTyp',ty);
 const v=doSort(IVL.filter(i=>!ty||(ty==='i')===(i.typ==='inwestycyjny')),'tb-invs');$('iCount').textContent=v.length+' inwestycji';
 $('tb-invs').innerHTML=v.map(i=>{const host=i.dev_url?new URL(i.dev_url).hostname.replace(/^www\./,''):'';
  const sold=i.soldpct==null?'<span class="mut">?</span>':`<span class="prog"><i style="width:${Math.max(0,Math.min(100,i.soldpct*100)).toFixed(0)}%"></i></span>${Math.round(i.soldpct*100)}%`;
  return `<tr><td>${favInvBtn(i.name)}${disBtn('inv:'+i.name,i)}</td><td class="inv"><a href="#" data-inv="${esc(i.name)}" data-typ="${i.typ}">${esc(i.name)}</a>${i.typ==='inwestycyjny'?' <span class="chip inw">inwestycyjny</span>':''}<div class="am">${i.gym?'<span class="chip gym">siłownia</span> ':''}<span class="mut">${esc(i.amenities||'bez szczególnych udogodnień')}</span></div></td>
  <td class="n"><b>${i.available}</b> / ${i.total??'?'}</td><td>${sold}</td><td class="n">${i.reserved||'–'}</td><td class="n">${i.in_limit||'–'}</td><td class="n">${i.best!=null?scBadge({score:i.best}):'–'}</td>
  <td class="n">${i.min_price?fmt(i.min_price)+' zł':'–'}</td><td class="n">${fmt(i.min_ppm)}${i.min_ppm_net?`<span class="net">netto ${fmt(i.min_ppm_net)}</span>`:''}</td><td>${(i.oddanie||'').slice(0,7)}</td>
  <td class="n">${i.chg30||'–'}</td><td>${i.dev_url?`<a href="${uu(i.dev_url)}" target="_blank">${host}</a>`:'–'}</td><td>${invNoteBox(i.name)}</td></tr>`}).join('');
 document.querySelectorAll('#tb-invs a[data-inv]').forEach(a=>a.onclick=e=>{e.preventDefault();const inw=a.dataset.typ==='inwestycyjny';
  if(inw){$('aInv').value=a.dataset.inv;$('aLim').checked=false;renderInw();show('inw')}else{$('dInv').value=a.dataset.inv;$('dLim').checked=false;renderDev();show('dev')}})}

// ---------- rynek wtórny
fillSel('wDist',[...new Set(wtAct.map(v=>v.district).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'pl')));
function renderWt(){const q=$('wQ').value,dd=$('wDist').value,mn=+$('wMin').value,_w=($('wMinV').textContent=mn),dj=+$('wDj').value||0,lim=$('wLim').checked,ad=$('wAdd').value,hid=$('wHid').checked,gym=$('wGym').checked,tar=$('wTar').checked;
 let v=wtAct.filter(x=>x.score>=mn&&(!gym||x.atuty.some(a=>a.t.includes('siłownia na'))) &&(!tar||x.atuty.some(a=>a.p&&a.t.startsWith('☀')))&&(!lim||x.in_limit)&&addOk(x,ad)&&(!dd||x.district===dd)&&(!dj||x.dist<=dj)&&(!hid||!HID[x.key])&&qHit(x,(x.title||'')+' '+(x.street||'')+' '+(x.district||''),q));
 v=doSort(v,'tb-wt');$('wCount').textContent=v.length+' ogłoszeń';
 ofList($('tb-wt'),v,'P','wt')}
document.addEventListener('click',e=>{const b=e.target.closest('[data-hide]');if(!b)return;e.preventDefault();HID[b.dataset.hide]=1;LS.set('wtHidden',HID);renderWt();renderBest()});
$('wGone').innerHTML=W.filter(x=>!x.active&&x.gone_date&&ago(x.gone_date,30)).sort((a,b)=>b.gone_date.localeCompare(a.gone_date)).slice(0,40).map(x=>`<li><span class="mut">${x.gone_date}</span> · <a href="${uu(x.url)}" target="_blank">${esc(x.title)}</a> · ${x.area.toFixed(1)} m², ostatnio ${fmt(x.price)} zł${soldTxt(x)?' · '+soldTxt(x):''}</li>`).join('')||'<li class="mut">Nic.</li>';

// ---------- moja lista
// ---------- kopia zapasowa Mojej listy (plik JSON) – na wypadek wyczyszczenia danych przeglądarki
const BK_KEYS=['fav','favInv','invNote','wtHidden','kredyt','dislike'];
function bkInfo(){const d=LS.get('lastBackup',null),n=Object.keys(FAV).length+Object.keys(FAVI).length+Object.keys(INOTE).length;
 const old=n&&(!d||(day(D.today)-day(d))/864e5>14);
 $('bkInfo').innerHTML=ONLINE?'Lista jest zapisana na serwerze – kopia w pliku jest tylko dodatkowym zabezpieczeniem.':d?`ostatnia kopia: ${fmtD(d)}`+(old?' – <b class="up">zrób nową</b>':''):(n?'<b class="up">brak kopii – zapisz ją</b>':'');}
$('bkSave').onclick=()=>{const o={wersja:1,zapisano:new Date().toISOString()};BK_KEYS.forEach(k=>{const v=LS.get(k,null);if(v!=null)o[k]=v});
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(o,null,1)],{type:'application/json'}));
 a.download=`moja-lista-${D.today}.json`;document.body.appendChild(a);a.click();a.remove();LS.set('lastBackup',D.today);bkInfo()};
$('bkLoad').onclick=()=>$('bkFile').click();
$('bkFile').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;let o;
 try{o=JSON.parse(await f.text())}catch(err){alert('To nie jest plik kopii listy.');return}
 if(!o||(!o.fav&&!o.favInv&&!o.invNote)){alert('W pliku nie ma Mojej listy.');return}
 // scalanie: nic z obecnej listy nie ginie, z kopii dochodzi to, czego brakuje (notatki: pusta lokalna -> z kopii)
 const merge=(cur,inc,isNote)=>{inc=inc||{};Object.keys(inc).forEach(k=>{if(isNote){if(!cur[k])cur[k]=inc[k]}else if(!cur[k])cur[k]=inc[k];else if(!cur[k].note&&inc[k].note)cur[k].note=inc[k].note});return cur};
 const before=Object.keys(FAV).length+Object.keys(FAVI).length;
 FAV=merge(FAV,o.fav);FAVI=merge(FAVI,o.favInv);INOTE=merge(INOTE,o.invNote,true);HID=Object.assign(HID,o.wtHidden||{});DIS=merge(DIS,o.dislike);
 LS.set('dislike',DIS);LS.set('fav',FAV);LS.set('favInv',FAVI);LS.set('invNote',INOTE);LS.set('wtHidden',HID);
 alert(`Wczytano kopię z ${(o.zapisano||'').slice(0,10)}. Dodano pozycji: ${Object.keys(FAV).length+Object.keys(FAVI).length-before}.`);renderAll();renderFav()};
function renderFav(){bkInfo();const fi=Object.entries(FAVI).sort((a,b)=>a[1].added.localeCompare(b[1].added));
 $('tb-favinv').innerHTML=fi.length?fi.map(([n,f])=>{const i=IVL.find(v=>v.name===n);
  if(!i)return `<tr><td>${favInvBtn(n)}</td><td>${esc(n)} <span class="mut">· już nie śledzona</span></td><td colspan="6"></td><td>${invNoteBox(n)}</td></tr>`;
  return `<tr><td>${favInvBtn(n)}</td><td class="inv"><a href="#" data-inv="${esc(n)}" data-typ="${i.typ}">${esc(n)}</a><div class="src">dodane ${f.added}${i.dev_url?` · <a href="${uu(i.dev_url)}" target="_blank">strona dewelopera</a>`:''}</div></td>
  <td class="n">${i.available}</td><td class="n">${i.in_limit||'–'}</td><td class="n">${i.best!=null?scBadge({score:i.best}):'–'}</td><td class="n">${i.min_price?fmt(i.min_price)+' zł':'–'}</td><td class="n">${fmt(i.min_ppm)}</td><td>${(i.oddanie||'').slice(0,7)}</td><td>${invNoteBox(n)}</td></tr>`}).join('')
  :'<tr><td colspan="9" class="mut">Pusto – kliknij ☆ przy inwestycji w zakładce Inwestycje.</td></tr>';
 document.querySelectorAll('#tb-favinv a[data-inv]').forEach(a=>a.onclick=e=>{e.preventDefault();if(a.dataset.typ==='inwestycyjny'){$('aInv').value=a.dataset.inv;$('aLim').checked=false;renderInw();show('inw')}else{$('dInv').value=a.dataset.inv;$('dLim').checked=false;renderDev();show('dev')}});
 const items=Object.entries(FAV).map(([id,f])=>({f,x:ALL().find(y=>y.id===id)||D.flats.map(r=>Object.assign({},r,{id:'p:'+r.key,title:r.investment+' – '+r.name,area:r.size,kind:'p',gone:true})).find(y=>y.id===id)||null,id}));
 items.forEach(it=>{const x=it.x;if(x&&!ALL().includes(x))FAVX[it.id]=x;it.chg=x&&it.f.price&&x.price?x.price/it.f.price-1:null;
  it.s={score:x&&x.score,price:x&&x.price,kosztT:x&&x.koszt?x.koszt.total:null,chg:it.chg,dist:x&&x.dist,added:it.f.added}});
 {const {k,d}=sortState['tb-fav'];items.sort((A,B)=>{if(!A.x)return 1;if(!B.x)return -1;const p=A.s[k],q=B.s[k];if(p==null)return 1;if(q==null)return -1;return(typeof p==='string'?p.localeCompare(q,'pl'):p-q)*d})}
 const el=$('tb-fav'),n=PAGE.fav||40;
 el.innerHTML=items.length?items.slice(0,n).map(({f,x,id,chg})=>x?oferta(x,'P',{fav:f,chg})
   :`<div class="of p nofot over"><div class="phs"><div class="ph">?</div></div><div class="main"><span class="mut">oferta już niedostępna (${esc(id)})</span></div><div class="side"><div class="act"><button class="ib on" data-fav="${esc(id)}" title="Usuń z Mojej listy">★</button></div></div></div>`).join('')
   +(items.length>n?`<div class="pager"><button data-page="fav">Pokaż kolejne (${items.length-n})</button></div>`:'')
  :'<p class="mut">Pusto – kliknij ☆ przy ofercie.</p>'}

// ---------- mapa
let MAP=null,LAY=null;
function renderMap(){if(typeof L==='undefined'){$('map').innerHTML='<p class="mut" style="padding:12px">Mapa wymaga internetu (biblioteka Leaflet i podkład OpenStreetMap).</p>';return}
 if(!MAP){MAP=L.map('map').setView([54.355,18.60],12);// kafelki OSM blokują strony otwierane z pliku (brak nagłówka Referer), CARTO wymaga klucza -> podkład Esri
 L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Tiles © Esri — Esri, HERE, Garmin, © OpenStreetMap contributors'}).addTo(MAP)}
 if(LAY)LAY.remove();LAY=L.layerGroup().addTo(MAP);const mn=+$('mMin').value,fo=$('mFav').checked;$('mMinV').textContent=mn;
 const S=D.stops||[];
 if($('mTram').checked)S.filter(s=>s.typ==='tramwaj').forEach(s=>L.circleMarker([s.lat,s.lon],{radius:3,color:'#777',weight:1,fillOpacity:.6}).bindTooltip(s.nazwa).addTo(LAY));
 S.filter(s=>s.typ==='kolej').forEach(s=>L.marker([s.lat,s.lon],{icon:L.divIcon({className:'',html:'<span style="color:#2f5d8a;font-size:16px">◆</span>',iconSize:[14,14],iconAnchor:[7,9]})}).bindTooltip(s.nazwa).addTo(LAY));
 const pk=S.filter(s=>s.typ==='pkm_planowana');pk.forEach(s=>L.marker([s.lat,s.lon],{icon:L.divIcon({className:'',html:'<span style="color:#7a3fb3;font-size:20px">★</span>',iconSize:[18,18],iconAnchor:[9,11]})}).bindTooltip(s.nazwa).addTo(LAY));
 L.polyline([[54.3549,18.6455]].concat(pk.map(s=>[s.lat,s.lon])),{color:'#7a3fb3',dashArray:'6 6',weight:3}).bindTooltip('PKM Południe (przebieg orientacyjny)').addTo(LAY);
 L.polyline([[54.3592,18.5890],[54.3612,18.5985],[54.3644,18.6114],[54.3700,18.6085],[54.3756,18.6140],[54.3750,18.6161],[54.3810,18.6050]],{color:'#2f5d8a',dashArray:'6 6',weight:3}).bindTooltip('Nowy tramwaj Gdańsk Południe–Wrzeszcz (przebieg orientacyjny)').addTo(LAY);
 const pop=x=>oferta(x,'K');   // ta sama karta co w zakładkach
 if($('mDev').checked){const INFO=D.info||{};const all={};P.filter(r=>r.active).forEach(r=>{(all[r.investment]=all[r.investment]||[]).push(r)});
  // wszystkie śledzone inwestycje (filtr oceny dotyczy tylko rynku wtórnego); bez mieszkań w limicie – szary znacznik
  Object.entries(all).forEach(([n,a])=>{const inf=INFO[n]||{};const lat=inf.lat||a[0].lat,lon=inf.lon||a[0].lon;if(!lat)return;
   if(fo&&!FAVI[n]&&!a.some(r=>FAV[r.id]))return;
   const lim=a.filter(r=>r.in_limit),b=best(lim),c=(lim.length?lim:a).slice().sort((x,y)=>x.price-y.price)[0],inw=a[0].typ==='inwestycyjny';
   const lab=b?b.score:'–',col=b?scColor(b.score):'#8a8a85';
   L.marker([lat,lon],{icon:L.divIcon({className:'',html:`<div style="background:${col};color:#fff;font-weight:700;font-size:11px;padding:1px 4px;border-radius:3px;border:1px solid #fff;white-space:nowrap">${lab}${inw?' inw.':''}</div>`,iconSize:[26,16],iconAnchor:[13,8]})})
   .bindTooltip(n).bindPopup(`<b>${esc(n)}</b>${inw?' (apartamenty inwestycyjne)':''}<br>${lim.length} z ${a.length} mieszkań w limicie · najtańsze ${fmt(c.price)} zł (${c.size.toFixed(1)} m²)`+
    (b?`<br>najlepsze: <a href="${uu(b.url)}" target="_blank">${esc(b.name)}</a> (ocena ${b.score}, ${b.size.toFixed(1)} m², ${fmt(b.price)} zł)`:'<br><span style="color:#b3412e">brak mieszkań w Twoim limicie</span>')+
    `<br>${dojazd(b||a[0])}`).addTo(LAY)})}
 if($('mWt').checked)wtAct.filter(x=>x.in_limit&&x.lat&&x.score>=mn&&!HID[x.key]&&(!fo||FAV[x.id])).forEach(x=>L.circleMarker([x.lat,x.lon],{radius:7,color:'#fff',weight:1,fillColor:scColor(x.score),fillOpacity:.9}).bindPopup(pop(x),{maxWidth:360,minWidth:260}).addTo(LAY));
 setTimeout(()=>MAP.invalidateSize(),50)}

// ---------- zakładki
const TABS=[['new','Nowe'],['best','Wszystkie oferty'],['wt','Rynek wtórny'],['dev','Od deweloperów'],['invs','Inwestycje'],['inw','Apartamenty inwestycyjne'],['map','Mapa'],['fav','Moja lista']];
$('tabs').innerHTML=TABS.map(([k,t])=>`<button data-v="${k}">${t}</button>`).join('');
function show(v){TABS.forEach(([k])=>{$('view-'+k).hidden=k!==v;$('tabs').querySelector(`[data-v="${k}"]`).classList.toggle('on',k===v)});LS.set('tab',v);if(v==='map')renderMap();if(v==='fav')renderFav();
 $('linked').hidden=true;history.replaceState(null,'','#'+v);const t=$('tabs');if(t.getBoundingClientRect().top<0||scrollY>t.offsetTop)scrollTo(0,t.offsetTop)}
$('tabs').querySelectorAll('button').forEach(b=>b.onclick=()=>show(b.dataset.v));
sorter('tb-invs','in_limit',-1,renderInvs);
// sortowanie list ofert: lista „Sortuj” (pamiętana w przeglądarce)
const sortSel=(sel,tb,def,key,render)=>{const s=$(sel);s.value=LS.get('sort_'+sel,def);if(!s.value)s.value=def;
 const set=()=>{const [k,d]=s.value.split(':');sortState[tb]={k,d:+d}};set();s.addEventListener('input',()=>{set();LS.set('sort_'+sel,s.value);PAGE[key]=40;render()})};
sortSel('bSort','tb-best','score:-1','best',renderBest);sortSel('dSort','tb-dev','score:-1','dev',renderDev);sortSel('aSort','tb-inw','score:-1','inw',renderInw);
sortSel('wSort','tb-wt','score:-1','wt',renderWt);sortSel('fSort','tb-fav','added:1','fav',renderFav);
// suwaki „od X pkt” – pamiętane w przeglądarce, domyślnie 0 (nic nie jest ukryte)
['bMin','wMin','mMin'].forEach(id=>{$(id).value=LS.get('rng_'+id,0);$(id).addEventListener('input',()=>LS.set('rng_'+id,+$(id).value))});
// zmiana filtra – lista od początku (pierwsze 40)
['bRyn','bPok','bInw','bMin','bAdd','bLim','bDj','bQ'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.best=40;renderBest()}));
['dQ','dInv','dPok','dLim','dGym'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.dev=40;renderDev()}));
['aInv','aLim'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.inw=40;renderInw()}));
$('iTyp').value=LS.get('invTyp','m');$('iTyp').addEventListener('input',renderInvs);
['wQ','wDist','wMin','wDj','wLim','wAdd','wHid','wGym','wTar'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.wt=40;renderWt()}));
['mDev','mWt','mMin','mTram','mFav'].forEach(id=>$(id).addEventListener('input',renderMap));
['kWk','kPr','kLa'].forEach(id=>$(id).addEventListener('input',()=>{K={wk:+$('kWk').value||0,pr:+$('kPr').value||0,la:+$('kLa').value||25};LS.set('kredyt',K);recalc();renderAll()}));
function renderRataInfo(){
 $('rataInfo').innerHTML=`<b>Kolumna „Rata”</b> = miesięczna rata kredytu: wkład własny <b>${fmt(K.wk)} zł</b>, oprocentowanie <b>${K.pr}%</b>, <b>${K.la} lat</b>, raty równe. `+
  `Kwota kredytu = koszt całkowity − wkład, gdzie koszt całkowity to cena`+
  ` + na rynku wtórnym PCC ${KC.pcc_wtorny_proc??2}% i prowizja biura ${KC.prowizja_biura_proc??2}% (gdy sprzedaje biuro)`+
  ` + wykończenie ${fmt(KC.wykonczenie_zl_m2??1600)} zł/m² przy stanie deweloperskim (wszystkie mieszkania od deweloperów). Apartamenty inwestycyjne: od ceny netto. `+
  `Rozbicie kosztu i raty: „Szczegóły” przy ofercie.`;
}
function renderAll(){renderNews();renderRataInfo();kpis();renderToday();renderBest();renderDev();renderInw();renderInvs();renderWt();if(!$('view-fav').hidden)renderFav();if(!$('view-map').hidden)renderMap();markDis()}
renderAll();
// start: link do oferty (#o=…) → karta nad zakładkami; #zakładka → ta zakładka; są nieprzejrzane nowości → „Nowe”
function showLinked(id){const x=ofFind(id);if(!x)return false;OPEN[x.id]=true;const el=$('linked');
 el.innerHTML=`<div class="bar" style="justify-content:space-between;margin-bottom:6px"><b>Oferta z linku</b><button class="ib" id="linkedX" title="Zamknij">✕</button></div><div class="oflist">${oferta(x,'P')}</div>`;
 el.hidden=false;$('linkedX').onclick=()=>{el.hidden=true;history.replaceState(null,'','#'+LS.get('tab','best'))};return true}
{const hs=decodeURIComponent((location.hash||'').slice(1)),nn=watched().some(x=>(isNew(x)||isCheaper(x))&&x.in_limit);
 const t0=TABS.some(t=>t[0]===hs)?hs:nn?'new':LS.get('tab','best');show(TABS.some(t=>t[0]===t0)?t0:'best');
 if(hs.startsWith('o=')&&showLinked(hs.slice(2)))history.replaceState(null,'','#o='+encodeURIComponent(hs.slice(2)))}
// ---------- stan źródeł
// kropka w nagłówku: czy wszystkie źródła odpowiedziały (szczegóły w stopce)
$('meta').insertAdjacentHTML('beforeend',` · <a href="#health" class="srcdot ${D.errors.length?'bad':'ok'}" onclick="document.getElementById('health').scrollIntoView();return false">● ${D.errors.length?'problemy ze źródłami: '+D.errors.length:'źródła OK'}</a>`);
// teksty zależne od wersji: lokalny plik (localStorage) albo strona z logowaniem (wspólne w Supabase)
if(ONLINE){document.querySelectorAll('.gdzieZapis').forEach(e=>e.textContent='są wspólne dla Was obojga (zapisywane na serwerze)')}
$('health').innerHTML=`<b>Stan źródeł:</b> ostatnie pobranie ${esc(D.lastRun||'?')}. `+(D.errors.length?`<span class="err">Problemy (${D.errors.length}):</span><ul>${D.errors.map(e=>`<li class="err">${esc(e)}</li>`).join('')}</ul>`:'wszystkie źródła odpowiedziały poprawnie.')+
 ` Dane: deweloperuch.pl, strony deweloperów, dane.gov.pl, Otodom, trojmiasto.pl, OpenStreetMap; mediany transakcji: RCN przez deweloperuch.pl; ceny transakcyjne przy ofertach: Rejestr Cen Nieruchomości (geoportal.gov.pl), akty do ${mr(RCNDO)||'?'}.`;
</script></body></html>"""


def write(rows, crit, today, errors, path, investments=None, crit_inw=None, wt=None, wt_cfg=None, extra=None):
    """rows: mieszkania od deweloperów (r["watch"] z monitor.annotate); wt: widok rynku wtórnego; extra: kredyt, mediany, stops, info, lastRun."""
    flats = [{k: v for k, v in dict(r, history=[[d, p] for d, p in r["history"]]).items() if k != "crit"}
             for r in rows if r.get("watch")]
    first_run = min((r["first_seen"] for r in rows), default=today)
    data = dict(today=today, crit=crit, critInw=crit_inw or crit, errors=errors, flats=flats, firstRun=first_run,
                invs=investments or [], wt=wt or [], wtCfg=wt_cfg or {},
                wtFirst=min((v["first_seen"] for v in (wt or [])), default=today))
    data.update(extra or {})
    global LAST_DATA
    LAST_DATA = data
    html = TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


LAST_DATA = None   # dane ostatniego raportu – wersja online wysyła je do Supabase (web/raport.json)

# ---------------------------------------------------------------- wersja online (GitHub Pages + Supabase)
LOGIN = r"""
<div id="lgBox" class="card" style="max-width:400px;margin:12vh auto 0;display:none">
 <h1>Mieszkania Gdańsk</h1>
 <p class="mut" id="lgMsg" style="margin:6px 0 14px">Wpisz swój e-mail. Wyślemy kod do logowania.</p>
 <form id="lgForm" class="lgf"><input id="lgEmail" type="email" required autocomplete="email" placeholder="adres e-mail"><button>Wyślij kod</button></form>
 <form id="lgCode" class="lgf" hidden><input id="lgTok" inputmode="numeric" required autocomplete="one-time-code" placeholder="kod z maila"><button>Zaloguj</button></form>
</div>
<div id="lgLoad" class="mut" style="text-align:center;margin-top:20vh">Wczytywanie…</div>
<div id="saveErr"></div>
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js" integrity="sha384-GFr3yTh5lJznCbZfpTtXnwboFsxqtTQoeTZCRHhE0579KrRmlCzen5AA8ohaB5ug" crossorigin="anonymous"></script>
<script>
(async()=>{
const sb=supabase.createClient(__SUPA_URL__,__SUPA_KEY__);
const $$=id=>document.getElementById(id);
const view=id=>{['lgBox','lgLoad'].forEach(x=>$$(x).style.display=x===id?'':'none')};
// klucze wspólne (lista pary) i prywatne (co kto przejrzał); reszta (zakładka, suwaki) zostaje w przeglądarce
const SH=new Set(['fav','favInv','invNote','dislike','wtHidden','wnetrze']), ME=new Set(['seen','lastVisit','kredyt','lastBackup']);
const clone=v=>v==null?v:JSON.parse(JSON.stringify(v));
async function boot(session){
 view('lgLoad');
 const uid=session.user.id;
 const [r1,r2]=await Promise.all([sb.storage.from('mieszkania').download('web/raport.json'),sb.from('mieszkania_stan').select('scope,key,value')]);
 if(r1.error||r2.error){view('lgBox');$$('lgForm').hidden=true;$$('lgCode').hidden=true;
  $$('lgMsg').innerHTML='To konto nie ma dostępu do raportu albo danych jeszcze nie ma.<br><a href="#" id="lgOut">Wyloguj</a>';
  $$('lgOut').onclick=async e=>{e.preventDefault();await sb.auth.signOut();location.reload()};return}
 window.__D=JSON.parse(await r1.data.text());
 const S={},BASE={};r2.data.forEach(r=>{const k=(r.scope==='wspolne'?'w:':'u:')+r.key;S[k]=r.value;BASE[k]=clone(r.value)});
 const pend={};let timer=null;
 const err=t=>{const e=$$('saveErr');e.textContent=t;e.style.display=t?'block':'none'};
 // zapis wspólnych map z 3-stronnym scalaniem: zmiany drugiej osoby zapisane w międzyczasie nie giną
 async function flush(){clearTimeout(timer);timer=null;const ks=Object.keys(pend);ks.forEach(k=>delete pend[k]);
  for(const k of ks){const scope=k[0]==='w'?'wspolne':uid,key=k.slice(2);let val=S[k];
   if(k[0]==='w'&&val&&typeof val==='object'&&!Array.isArray(val)){
    const base=BASE[k]||{};const cur=await sb.from('mieszkania_stan').select('value').eq('scope',scope).eq('key',key).maybeSingle();
    const srv=(cur.data&&cur.data.value)||{};const out=Object.assign({},srv);
    Object.keys(val).forEach(i=>{if(JSON.stringify(val[i])!==JSON.stringify(base[i]))out[i]=val[i]});
    Object.keys(base).forEach(i=>{if(!(i in val))delete out[i]});
    val=out;S[k]=out}
   const {error}=await sb.from('mieszkania_stan').upsert({scope,key,value:val,updated_at:new Date().toISOString()});
   if(error){err('Nie zapisano zmian ('+error.message+'). Sprawdź internet i odśwież stronę.');pend[k]=1}else{BASE[k]=clone(val);err('')}}}
 window.__LS={get(k,d){const sk=SH.has(k)?'w:'+k:ME.has(k)?'u:'+k:null;if(sk)return clone(S[sk])??d;try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},
  set(k,v){const sk=SH.has(k)?'w:'+k:ME.has(k)?'u:'+k:null;if(!sk){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}return}
   S[sk]=clone(v);pend[sk]=1;clearTimeout(timer);timer=setTimeout(flush,600)}};
 document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden'&&Object.keys(pend).length)flush()});
 view(null);document.body.classList.remove('locked');
 const s=document.createElement('script');s.textContent=$$('app-main').textContent;document.body.appendChild(s);
 const h=$$('health');if(h){const a=document.createElement('div');a.style.marginTop='8px';
  a.innerHTML='Zalogowano: '+session.user.email.replace(/[<>&]/g,'')+' · <a href="#" id="lgOut2">Wyloguj</a>';h.appendChild(a);
  $$('lgOut2').onclick=async e=>{e.preventDefault();await flush();await sb.auth.signOut();location.reload()}}
}
let email='';
$$('lgForm').onsubmit=async e=>{e.preventDefault();email=$$('lgEmail').value.trim();$$('lgMsg').textContent='Wysyłanie…';
 const {error}=await sb.auth.signInWithOtp({email,options:{shouldCreateUser:false}});
 if(error){$$('lgMsg').textContent='Nie udało się wysłać kodu. Ten adres musi być wcześniej dodany do raportu. ('+error.message+')';return}
 $$('lgMsg').textContent='Wysłaliśmy kod na '+email+'. Wpisz go poniżej (link z maila pomiń).';$$('lgCode').hidden=false;$$('lgTok').focus()};
$$('lgCode').onsubmit=async e=>{e.preventDefault();
 const {data,error}=await sb.auth.verifyOtp({email,token:$$('lgTok').value.trim(),type:'email'});
 if(error){$$('lgMsg').textContent='Kod się nie zgadza albo wygasł. Spróbuj jeszcze raz.';return}
 boot(data.session)};
const {data:{session}}=await sb.auth.getSession();
if(session)boot(session);else view('lgBox');
})();
</script>"""

LOGIN_CSS = ("body.locked .wrap{display:none}.lgf{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}"
             ".lgf[hidden]{display:none}.lgf input{flex:1;min-width:180px;padding:9px;border:1px solid var(--line);"
             "border-radius:8px;background:var(--card);color:var(--ink);font:inherit}.lgf button{padding:9px 14px;border:0;"
             "border-radius:8px;background:var(--acc);color:#fff;font:inherit;cursor:pointer}#saveErr{display:none;position:fixed;"
             "left:12px;right:12px;bottom:12px;padding:10px 14px;border-radius:8px;background:#b3412e;color:#fff;z-index:9999}")


def write_web(path, supa_url, supa_key):
    """Strona bez danych: po zalogowaniu (kod z maila, Supabase) pobiera web/raport.json i trzyma stan w tabeli."""
    html = TEMPLATE
    for old, new in [("<script>\nconst D=__DATA__;", '<script type="text/plain" id="app-main">\nconst D=window.__D;'),
                     ("const LS={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},"
                      "set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};", "const LS=window.__LS;"),
                     ('</style></head><body><div class="wrap">',
                      LOGIN_CSS + '</style></head><body class="locked">'
                      + LOGIN.replace("__SUPA_URL__", json.dumps(supa_url)).replace("__SUPA_KEY__", json.dumps(supa_key))
                      + '<div class="wrap">')]:
        assert old in html, old[:50]
        html = html.replace(old, new, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
