"""Generuje statyczny raport HTML (dane/raport.html): panel zmian, najlepsze oferty, mieszkania od deweloperów,
apartamenty inwestycyjne, inwestycje, rynek wtórny, mapa i własna lista ulubionych."""
import json
import os

TEMPLATE = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mieszkania Gdańsk</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='7' fill='%23141414'/><path d='M8 15.5 16 9l8 6.5V24a1 1 0 0 1-1 1h-4.5v-5.5h-5V25H9a1 1 0 0 1-1-1z' fill='%23fff'/></svg>">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" integrity="sha384-c6Rcwz4e4CITMbu/NBmnNS8yN2sC3cUElMEMfP3vqqKFp7GOYaaBBCqmaWBjmkjb" crossorigin="anonymous">
<style>
/* wygląd: kierunek D „Lekki” (docs/UI-RECENZJA-2026-12.md, sekcja 9) – biel, zdjęcie, cena, kilka linii tekstu */
:root{--bg:#fff;--bg2:#f5f5f5;--card:#fff;--ink:#141414;--ink2:#474747;--mut:#6e6e6e;--line:#eaeaea;--acc:#141414;--down:#0b7a4b;--up:#bf3a2b;--chip:#f5f5f5;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--bg:#121212;--bg2:#1d1d1d;--card:#121212;--ink:#f1f1f1;--ink2:#c9c9c9;--mut:#9b9b9b;--line:#2a2a2a;--acc:#f1f1f1;--down:#45c486;--up:#f07a6c;--chip:#1d1d1d;--warn:#d7b16a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI Variable Text","Segoe UI",Roboto,"Helvetica Neue",sans-serif;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
.i{width:18px;height:18px;flex:none;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;vertical-align:-4px}
.wrap{max-width:1320px;margin:0 auto;padding:18px 24px 48px}
h1{font-size:17px;font-weight:650;margin:0;letter-spacing:-.01em}h2{font-size:24px;font-weight:650;letter-spacing:-.02em;margin:28px 0 14px;line-height:1.2}h3{font-size:15px;font-weight:650;margin:0 0 6px}.mut{color:var(--mut)}
#meta{font-size:13px;margin-top:2px}
details.crit{margin:4px 0 0;font-size:13.5px}details.crit summary{cursor:pointer;color:var(--ink2)}details.crit div{margin-top:8px;max-width:900px}
.card{background:var(--bg2);border-radius:12px;padding:14px 16px}
.today{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin:16px 0}
.today ul{margin:4px 0 0;padding-left:18px}.today li{margin:2px 0}
.kpis{display:flex;gap:32px;flex-wrap:wrap;margin:4px 0 20px}.kpi{min-width:150px;max-width:300px;font-size:13px}
.kpi b{display:block;font-size:20px;font-weight:650;letter-spacing:-.01em;margin:1px 0}.kpi small{display:block;color:var(--mut);font-size:12.5px}
.bar{display:flex;gap:10px 14px;flex-wrap:wrap;align-items:center;font-size:14px;color:var(--ink2)}
.bar input[type=search],.bar select,.bar input[type=number],.kred input{font:inherit;font-size:14px;height:36px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}
.bar input[type=search]{min-width:280px;flex:1 1 280px}.bar input[type=number],.kred input{width:105px}
.bar label{display:inline-flex;align-items:center;gap:6px}
.bar button{font:inherit;font-size:14px;font-weight:500;height:36px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}.bar button:hover{background:var(--bg2)}
input[type=checkbox]{accent-color:var(--ink);width:16px;height:16px}
.rng{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}.rng input[type=range]{width:140px;accent-color:var(--ink)}.rng b{min-width:1.6em;text-align:right;color:var(--ink)}
.tablebox{overflow-x:auto;margin-top:12px;border-top:1px solid var(--line)}
table{border-collapse:collapse;width:100%;min-width:960px;font-size:14px}th,td{padding:10px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap;vertical-align:top}
th{position:sticky;top:0;background:var(--bg);cursor:pointer;user-select:none;font-weight:600;font-size:13px;color:var(--mut)}th:hover{color:var(--ink)}
td.n,th.n{text-align:right}tr:last-child td{border-bottom:none}
a{color:inherit;text-decoration:none}a:hover{text-decoration:underline;text-underline-offset:2px}
.down{color:var(--down);font-weight:600}.up{color:var(--up)}.chip{color:var(--ink2);font-size:13px;white-space:nowrap}
.chip.inw,.chip.gym{font-weight:600;color:var(--ink)}.chip.warn{color:var(--up)}.chip.at{color:var(--down)}
.over{opacity:.5}.list li{margin:3px 0}.err{color:var(--up)}
svg.sp{vertical-align:middle}
/* nagłówek i zakładki */
.tabs{display:flex;gap:24px;margin:10px -24px 0;padding:0 24px;position:sticky;top:0;z-index:500;background:var(--bg);border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none}
.tabs button{font:inherit;font-size:14.5px;padding:13px 0 11px;border:0;border-bottom:2px solid transparent;background:none;color:var(--mut);cursor:pointer;white-space:nowrap;flex:none}
.tabs button:hover{color:var(--ink)}.tabs button.on{color:var(--ink);border-bottom-color:var(--ink);font-weight:600}
.tabs .cnt{margin-left:5px;font-weight:600;color:var(--up)}
.prog{display:inline-block;width:80px;height:4px;border-radius:2px;background:var(--line);vertical-align:middle;overflow:hidden;margin-right:6px}.prog i{display:block;height:100%;background:var(--ink)}
.wsc{font-weight:650}.wsc.hi{color:var(--down)}.wsc.lo{color:var(--mut)}
.src{font-size:13px;color:var(--mut)}details.rcn{margin-top:6px;font-size:13.5px}details.rcn summary{cursor:pointer;color:var(--ink2)}table.mini{min-width:0;width:auto;margin-top:6px;font-size:12.5px}table.mini th,table.mini td{padding:3px 8px;position:static;cursor:default}table.mini tr.to td{background:var(--bg2)}.sold{font-size:13px;color:var(--down);white-space:nowrap}.rev{white-space:normal;font-size:13px;max-width:380px;margin-top:3px}
.net{display:block;font-size:12px;color:var(--mut)}td.tt{white-space:normal;min-width:230px;max-width:340px}td.wr{white-space:normal;min-width:140px}
.am{white-space:normal;font-size:13px;margin-top:3px;max-width:420px}td.inv{min-width:300px;white-space:normal}
a.hist{font-size:12px;color:var(--mut);margin-left:4px}
.ib{cursor:pointer;border:none;background:none;font:inherit;color:var(--mut);padding:2px;display:inline-flex;align-items:center;border-radius:6px}.ib:hover{color:var(--ink)}.ib.on{color:var(--ink)}.ib.on .i{fill:currentColor}
.ib.dis.on{color:var(--up)}tr.disl>td{opacity:.45}tr.disl>td:first-child{opacity:1}
.fot{display:flex;gap:4px;margin:4px 0 2px}.fot img{width:92px;height:66px;object-fit:cover;border-radius:6px;background:var(--bg2)} .why{font-size:12px;color:var(--up);max-width:110px;white-space:normal;line-height:1.2}
.newb{display:inline-block;font-size:11.5px;font-weight:600;color:var(--bg);background:var(--ink);border-radius:5px;padding:2px 6px;margin-right:4px;cursor:pointer;vertical-align:1px}
.newb.cheap{background:var(--down);color:#fff}
/* Nowe */
.news{margin:22px 0 10px}.news[hidden]{display:none}
.news h3{font-size:24px;font-weight:650;letter-spacing:-.02em;margin:0 0 4px;line-height:1.2}.news h3 .mut{font-size:14px;font-weight:400;letter-spacing:0}
.news ul{margin:4px 0 8px;padding-left:18px}.news li{margin:2px 0}
.btn,.news .nwfoot button,.news h4 button,.news>button,.pager button{font:inherit;font-size:14px;font-weight:500;height:36px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer;display:inline-flex;align-items:center;gap:7px;white-space:nowrap;text-decoration:none!important}
.btn:hover,.news .nwfoot button:hover,.news h4 button:hover,.news>button:hover,.pager button:hover{background:var(--bg2)}
.btn.on,.news .nwfoot button.on,.news>button.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}.btn.on .i{fill:currentColor}
.news .nwfoot{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:24px}
.news details.rs{margin:2px 0 8px;font-size:13.5px;color:var(--ink2)}.news details.rs summary{cursor:pointer}.news details.rs ul{margin:2px 0}
.news h4{display:flex;align-items:center;gap:8px;margin:26px 0 12px;font-size:14px;font-weight:600;color:var(--ink2)}.news h4 .mut{font-weight:400}
.news h4 button{height:28px;font-size:13px;padding:0 10px;margin-left:auto}
#map{height:640px;border-radius:12px}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;margin:8px 0;color:var(--ink2)}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px;vertical-align:middle}
textarea.note{width:100%;min-width:220px;font:inherit;font-size:14px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);padding:8px 10px}
.kred{display:flex;gap:10px 16px;flex-wrap:wrap;align-items:center;font-size:14px}
.pager{text-align:center;margin:16px 0;grid-column:1/-1}
.sortsel{font:inherit;font-size:14px;height:36px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}
#linked{margin:10px 0}#linked[hidden]{display:none}
.srcdot{font-weight:500}.srcdot.ok{color:var(--mut)}.srcdot.bad{color:var(--up)}
details.today{margin:28px 0 10px}details.today>summary{cursor:pointer;font-weight:600}
/* ---------- karta oferty: zdjęcie + 4 linie (P – siatka kart, K – wiersz z miniaturą: zmiany cen, mapa); szczegóły w panelu #det */
.oflist{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:30px 20px;margin-top:16px}
.oflist>p{grid-column:1/-1}
.of{color:var(--ink);min-width:0;cursor:pointer}
.of .ph{position:relative;aspect-ratio:4/3;border-radius:12px;overflow:hidden;background:var(--bg2)}
.of .ph img{width:100%;height:100%;object-fit:cover;display:block}
.of .ph .none{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;color:var(--mut);font-size:13px;text-align:center;padding:8px}
.of .ph .none .i{width:28px;height:28px;stroke-width:1.3}
/* bez zdjęcia (lokale deweloperów): wąski pasek z nazwą inwestycji zamiast pustego pola */
.of.p .ph.nofot,.of.k .ph.nofot{aspect-ratio:auto;height:44px}
.of .ph.nofot .none{flex-direction:row;justify-content:flex-start;padding:0 44px 0 12px;gap:8px;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.of .ph.nofot .none .i{width:18px;height:18px;flex:none}
.bdg{position:absolute;left:10px;top:10px;font-size:12px;font-weight:600;line-height:1;padding:6px 8px;border-radius:6px;background:var(--ink);color:var(--bg)}
.bdg.cheap{background:var(--down);color:#fff}.bdg.gone{background:var(--bg);color:var(--ink)}
.of .fav{position:absolute;right:6px;top:6px;width:38px;height:38px;display:grid;place-items:center;color:#fff;background:none;border:0;cursor:pointer;filter:drop-shadow(0 1px 2px rgba(0,0,0,.5))}
.of .fav .i{width:22px;height:22px;stroke-width:1.8}.of .fav.on .i{fill:#fff}
.of.sel .ph{outline:2px solid var(--ink);outline-offset:3px}
.of:focus{outline:none}.of:focus-visible .ph{outline:2px solid var(--ink);outline-offset:3px}
button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.of .tx{padding:10px 2px 0;min-width:0}
.of .l1{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.of .pr{font-size:17px;font-weight:650;letter-spacing:-.01em;white-space:nowrap}.of .pr small{font-size:13px;font-weight:400;color:var(--mut);margin-left:6px;letter-spacing:0}
.sc{font-size:14px;font-weight:650;white-space:nowrap}.sc small{font-weight:400;color:var(--mut);font-size:12px}.sc.hi{color:var(--down)}.sc.lo{color:var(--mut)}
.of .ad{margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.of .ad span{color:var(--mut)}
.of .fa{font-size:14px;color:var(--mut);margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.of .sig{font-size:13.5px;margin-top:4px;color:var(--ink2)}.of .sig.warn{color:var(--up)}.of .sig.good{color:var(--down)}.of .sig.mu{color:var(--mut)}
.of.disl{opacity:.5}.of.over .pr,.of.over .ad{color:var(--mut)}.of.over .ph img{opacity:.7}
.of .ph.nofot .fav{color:var(--ink2);filter:none}.of .ph.nofot .fav.on .i{fill:currentColor}
/* K */
.k-list{display:grid;gap:2px}
.of.k{display:grid;grid-template-columns:96px 1fr;gap:14px;align-items:center;padding:8px 0}
.of.k .ph{aspect-ratio:4/3;border-radius:8px}.of.k .tx{padding:0}.of.k .pr{font-size:15.5px}
.leaflet-popup-content .of.k{min-width:250px;grid-template-columns:72px 1fr;gap:10px;padding:0}
.leaflet-popup-content .of.k .fa{white-space:normal}
/* panel szczegółów: na komputerze z prawej, na telefonie pełny ekran */
#det{position:fixed;top:0;right:0;bottom:0;width:460px;max-width:100%;background:var(--bg);border-left:1px solid var(--line);box-shadow:0 0 40px rgba(0,0,0,.12);overflow-y:auto;z-index:2000;padding-bottom:40px}
#det[hidden]{display:none}
@media (min-width:1100px){body.det-open .wrap{margin-right:460px}}
.dbar{display:flex;justify-content:space-between;align-items:center;padding:10px 12px;position:sticky;top:0;background:var(--bg);z-index:2}
.icb{width:38px;height:38px;border-radius:8px;display:grid;place-items:center;color:var(--ink2);background:none;border:0;cursor:pointer}.icb:hover{background:var(--bg2)}.icb.ok{color:var(--down)}
.gal{display:grid;grid-template-columns:2fr 1fr;grid-template-rows:1fr 1fr;gap:4px;height:250px;padding:0 16px}
.gal a{overflow:hidden;background:var(--bg2);display:block}.gal img{width:100%;height:100%;object-fit:cover;display:block}
.gal a:first-child{grid-row:1/3;border-radius:12px 0 0 12px}.gal a:nth-child(2){border-radius:0 12px 0 0}.gal a:nth-child(3){border-radius:0 0 12px 0}
.gal.n2{grid-template-columns:1fr 1fr;grid-template-rows:1fr}.gal.n2 a:first-child{grid-row:auto}.gal.n2 a:nth-child(2){border-radius:0 12px 12px 0}
.gal.n1{grid-template-columns:1fr;grid-template-rows:1fr}.gal.n1 a:first-child{grid-row:auto;border-radius:12px}
.dh{padding:18px 20px 0}.dh .l1{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.dh .pr{font-size:26px;font-weight:650;letter-spacing:-.02em}.dh .sc{font-size:16px}
.dh .ad{font-size:17px;margin-top:4px}.dh .ad span{color:var(--mut)}.dh .fa{font-size:14.5px;color:var(--mut);margin-top:2px}.dh .tt{font-size:13.5px;color:var(--mut);margin-top:6px}
.acts{display:flex;gap:8px;padding:16px 20px 4px;flex-wrap:wrap}
.acts .why{display:none}
.sec{padding:20px 20px 0;margin-top:20px;border-top:1px solid var(--line);font-size:14.5px}
.sec h3{margin:0 0 12px;font-size:15px;font-weight:650}.sec h3 span{font-weight:400;color:var(--mut);font-size:14px;margin-left:6px}
.nums{display:grid;grid-template-columns:1fr 1fr;gap:14px 16px}
.nums div{font-size:13px;color:var(--mut)}.nums b{display:block;font-size:17px;font-weight:600;color:var(--ink);letter-spacing:-.01em}.nums b.down{color:var(--down)}.nums b.up{color:var(--up)}
.sec .note2{margin:12px 0 0;font-size:13.5px;color:var(--mut)}
.bars{display:grid;grid-template-columns:120px 1fr 52px;gap:8px 12px;align-items:center;font-size:14px}
.pbar{height:4px;border-radius:2px;background:var(--line);overflow:hidden}.pbar i{display:block;height:100%;background:var(--ink)}.pbar i.neg{background:var(--up)}
.bars .v{text-align:right;color:var(--ink2)}
.li{display:flex;gap:10px;align-items:flex-start;padding:3px 0}.li .i{color:var(--mut);margin-top:1px;vertical-align:0}.li .m{color:var(--mut)}
.li.warn,.li.warn .i{color:var(--up)}.li.good,.li.good .i{color:var(--down)}
.sec p{margin:0;line-height:1.6;color:var(--ink2)}.vd{font-weight:600;color:var(--ink)}.vd.w{color:var(--down)}.vd.o{color:var(--up)}
.sec .srcs{line-height:1.9;color:var(--ink2)}.sec .srcs a{text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:2px}
.dj .ok{color:var(--down);font-weight:600}.dj .pl{color:var(--warn);font-weight:600}
/* filtry, cofanie, powód „nie dla nas”, przechodzenie między ofertami */
.fbtn,.tel{display:none!important}
.chipx{font:inherit;font-size:14px;height:36px;padding:0 12px;border-radius:999px;border:1px solid var(--ink)!important;background:var(--ink)!important;color:var(--bg)!important;cursor:pointer}
.lnk{font:inherit;font-size:13.5px;padding:4px 0;border:0;background:none;color:var(--ink);cursor:pointer;text-decoration:underline;text-decoration-color:var(--mut);text-underline-offset:3px;text-align:left}
.bar .lnk{height:auto;border:0;padding:4px 0;font-weight:400}.bar .lnk:hover{background:none}
#toast{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);display:flex;align-items:center;gap:14px;max-width:calc(100vw - 32px);padding:8px 8px 8px 16px;border-radius:8px;background:var(--ink);color:var(--bg);font-size:14px;z-index:3000}
#toast[hidden]{display:none}#toast button{font:inherit;font-weight:600;height:36px;padding:0 12px;border:0;border-radius:6px;background:none;color:inherit;cursor:pointer;text-decoration:underline;text-underline-offset:3px;white-space:nowrap}
#powod{width:420px;max-width:calc(100vw - 32px);border:1px solid var(--line);border-radius:12px;padding:20px;background:var(--bg);color:var(--ink)}#powod::backdrop{background:rgba(0,0,0,.45)}
#powod h3{font-size:17px;margin:0 0 12px}#powod .pchips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
#powod input{width:100%;font:inherit;font-size:16px;height:40px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}
#powod .pend{display:flex;justify-content:flex-end;gap:8px;margin-top:16px}
.dnav{display:flex;align-items:center;font-size:13.5px;color:var(--ink2)}.dnav[hidden]{display:none}.icb:disabled{opacity:.3;cursor:default}.icb .nx{transform:scaleX(-1)}
.gal .none{display:grid;place-items:center;height:100%;font-size:12.5px;color:var(--mut);text-align:center;padding:6px}
.gal.n4{grid-template-rows:1fr 1fr 1fr}.gal.n4 a:first-child{grid-row:1/4}.gal.n4 a:nth-child(3){border-radius:0}.gal.n4 a:nth-child(4){border-radius:0 0 12px 0}
.srcdot.bad{color:var(--warn)}
@media (max-width:760px){
 .fbtn{display:inline-flex!important;align-items:center}.tel{display:inline-flex!important}.dsk,.kpis{display:none!important}
 .flt:not(.open)>*:not(input[type=search]):not(.fbtn):not(.keep):not(.chipx){display:none}
 .bar input,.bar select,.sortsel{font-size:16px!important}
 .of .fav{width:44px;height:44px;right:3px;top:3px}
 #map{height:68vh}
 .tablebox{overflow:visible}.tablebox table,.tablebox tbody{display:block;min-width:0}.tablebox thead{display:none}
 .tablebox tr{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px 12px;padding:16px 0;border-bottom:1px solid var(--line)}
 .tablebox td{display:block;padding:0;border:0;text-align:left!important;white-space:normal;min-width:0!important;overflow-wrap:anywhere}
 .tablebox td[data-l]::before{content:attr(data-l);display:block;font-size:12px;color:var(--mut)}
 .tablebox td.inv,.tablebox td.cala,.tablebox td[colspan]{grid-column:1/-1}.tablebox tr{position:relative}.tablebox td.akc .why{display:none}.tablebox td.akc{position:absolute;z-index:1;right:0;top:8px;display:flex;gap:4px}.tablebox td.inv{padding-right:96px}
 .tablebox .prog{width:40px}.tablebox .ib{padding:11px}
 .wrap{padding:12px 16px 40px}
 .tabs{margin:8px -16px 0;padding:0 16px;gap:18px}
 h2,.news h3{font-size:21px}
 .bar input[type=search]{flex:1 1 100%;min-width:0}
 input[type=checkbox]{width:20px;height:20px}.rng input[type=range]{width:120px;height:28px}
 .kpis{flex-wrap:nowrap;overflow-x:auto;gap:24px}.kpi{min-width:140px}
 .oflist{grid-template-columns:1fr;gap:26px}
 .of.p .ph{aspect-ratio:3/2}
 #det{width:100%;border-left:0;box-shadow:none}
 body.det-open{overflow:hidden}
 .dbar{position:fixed;left:0;right:0;background:transparent;pointer-events:none}.dbar>*{pointer-events:auto;background:var(--bg);border-radius:999px;box-shadow:0 1px 4px rgba(0,0,0,.25)}.dbar .icb{border-radius:50%;width:42px;height:42px}
 .gal{display:flex;height:260px;padding:0;overflow-x:auto;scroll-snap-type:x mandatory;gap:2px}
 .gal a{flex:0 0 88%;border-radius:0!important;scroll-snap-align:start}.gal.n1 a{flex-basis:100%}
 .dh{padding:16px 16px 0}.dbar+.dh{padding-top:66px}.acts{padding:14px 16px 4px}.sec{padding:18px 16px 0}
 .bars{grid-template-columns:100px 1fr 48px}
}
</style></head><body><div class="wrap">
<h1>Mieszkania Gdańsk</h1>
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
<div class="bar flt" data-r="best"><input type="search" id="bQ" placeholder="Szukaj: ulica, dzielnica, inwestycja albo link/numer ogłoszenia…"><select id="bRyn"><option value="">Rynek: oba</option><option value="p">od deweloperów</option><option value="w">wtórny</option></select>
 <select id="bStr"><option value="">Strefa: każda</option><option value="A">A – Dolny Taras</option><option value="B">B – blisko tramwaju/SKM</option><option value="C">C – reszta</option></select>
 <select id="bPok"><option value="">Pokoje: wszystkie</option><option value="2">2</option><option value="3">3+</option></select>
 <select id="bAdd"><option value="">Dodane: kiedykolwiek</option><option value="n">nieprzejrzane (NOWE/TANIEJ)</option><option value="0">dzisiaj</option><option value="2">ostatnie 3 dni</option><option value="6">ostatnie 7 dni</option><option value="13">ostatnie 14 dni</option></select>
  <select id="bDj"><option value="">Dojazd: każdy</option><option value="800">do 10 min pieszo</option><option value="1200">do 15 min pieszo</option></select>
 <label><input type="checkbox" id="bLim"> tylko w limicie</label>
 <label class="rng">Pokaż oferty od <input type="range" id="bMin" min="0" max="100" step="5" value="0"> <b id="bMinV">0</b> pkt</label>
 <label><input type="checkbox" id="bInw"> pokaż apartamenty inwestycyjne</label><label title="Z każdej inwestycji tylko pierwszy lokal wg wybranego sortowania"><input type="checkbox" id="bGr" checked> po jednym lokalu z inwestycji</label>
 <button type="button" class="chipx" id="bInv" hidden></button><label class="mut keep">Sortuj: <select id="bSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option></select></label><span class="mut keep" id="bCount"></span></div><div class="oflist" id="tb-best"></div>
<details class="crit" style="margin-top:28px"><summary>Jak liczymy ocenę 0–100</summary><div class="mut">Ocena 0–100 jest liczona tak samo dla obu rynków. <b>Strefa</b>: A – Dolny Taras (Wrzeszcz, Oliwa, Przymorze, Zaspa, Żabianka, Strzyża, Śródmieście, Aniołki, Siedlce, Brzeźno) +10 pkt i budżet 800 tys.; B – do 850 m pieszo (≈11 min) do tramwaju/SKM albo budowanego tramwaju oraz cała Letnica +5 i budżet 720 tys.; C – reszta, w tym sama planowana PKM, budżet 650 tys. Koszt całkowity ponad budżet strefy – ocena najwyżej 50, ponad budżet +5% – najwyżej 35. <b>Cena</b> (35): kwota (20 – pełne do 650 tys. kosztu całkowitego, zero przy budżecie strefy) + zł/m² na tle mediany ofert z budynków od 2000 r. w dzielnicy (15). <b>Dojazd</b> (30) – prawdziwa droga piesza z OpenStreetMap (80 m ≈ 1 min; „≈” = szacunek z linii prostej × 1,3): tramwaj/SKM do 6 min (500 m) = 30, do 11 min (850 m) = 24, do 15 min (1,2 km) = 15; budowany tramwaj 26 / 20 / 12; planowana PKM Południe 18 / 14 / 9 i nie spełnia warunku dojazdu. Dalej niż 15 min od tramwaju/SKM: sama PKM – najwyżej 65, inaczej najwyżej 40, a dalej niż ok. 20 min (1,6 km) – najwyżej 25. Wielkość (15), wiek budynku (10), dodatki (10: parking, komórka, balkon; winda przyjęta jako standard). <b>Atuty</b> (−3…10, zielone): siłownia na osiedlu +4 (plenerowa +1), taras/balkon/loggia od 8 m² +3, od 15 m² +5, czynsz do 8 zł/m² lub bez czynszu +4, do 10 zł/m² +2, „niski czynsz” w opisie +1; czynsz od 17 zł/m² −3. Życie okolicy (OpenStreetMap, 1 km): sypialnia −8, spokojnie −3, żywo +3, tętniąco +6. Położenie niepewne (np. długa ulica bez numeru): najwyżej 60; werdykt „odpuść”: najwyżej 40; „warte obejrzenia”: +5.</div></details>
</div>

<div id="view-dev" class="view" hidden>
<h2>Mieszkania od deweloperów</h2>
<div class="kpis" id="kpi-dev"></div>
<div class="bar flt" data-r="dev"><input type="search" id="dQ" placeholder="Szukaj: inwestycja, lokal…"><select id="dInv"><option value="">Wszystkie inwestycje</option></select>
 <select id="dStr"><option value="">Strefa: każda</option><option value="A">A – Dolny Taras</option><option value="B">B – blisko tramwaju/SKM</option><option value="C">C – reszta</option></select>
 <select id="dPok"><option value="">Pokoje: wszystkie</option><option value="2">2</option><option value="3">3</option><option value="4">4</option></select>
 <label><input type="checkbox" id="dLim" checked> tylko w limicie</label><label><input type="checkbox" id="dGym"> tylko z siłownią</label><label title="Z każdej inwestycji tylko pierwszy lokal wg wybranego sortowania"><input type="checkbox" id="dGr" checked> po jednym lokalu z inwestycji</label><label class="mut keep">Sortuj: <select id="dSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option><option value="chg:1">zmiana od 1. ceny</option></select></label><span class="mut keep" id="dCount"></span></div>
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

<div id="view-promo" class="view" hidden>
<h2>Obniżki cen</h2>
<p class="mut">Oferty, których ostatnia zmiana ceny to obniżka o co najmniej 1%, z ostatnich 60 dni. <a href="#akcje" id="pAkc" onclick="document.getElementById('akcjeH').scrollIntoView();return false"></a></p>
<div class="bar"><select id="pRyn"><option value="">Rynek: oba</option><option value="p">od deweloperów</option><option value="w">wtórny</option></select><label><input type="checkbox" id="pLim" checked> tylko w limicie</label><label class="mut">Sortuj: <select id="pSort" class="sortsel"><option value="score:-1">ocena</option><option value="obnP:1">największa obniżka</option><option value="obnD:-1">najnowsza obniżka</option><option value="kosztT:1">koszt całkowity</option></select></label><span class="mut" id="pCount"></span></div>
<div class="oflist" id="tb-promo"></div>
<h2 id="akcjeH" style="scroll-margin-top:64px">Akcje deweloperów</h2>
<p class="mut">Wpisywane ręcznie (np. tańszy parking). Po terminie znikają same.</p>
<div id="akcje"></div>
</div>

<div id="view-invs" class="view" hidden>
<h2>Inwestycje</h2>
<div class="kpis" id="kpi-invs"></div>
<div id="zapow"></div>
<div class="bar"><select id="iTyp"><option value="m">Mieszkaniowe</option><option value="i">Apartamenty inwestycyjne</option><option value="">Wszystkie</option></select><label class="mut tel">Sortuj: <select id="iSort" class="sortsel"><option value="in_limit:-1">w kryteriach</option><option value="best:-1">najlepsza ocena</option><option value="min_price:1">najtańsze</option><option value="oddanie:1">termin oddania</option><option value="name:1">nazwa</option></select></label><span class="mut" id="iCount"></span></div>
<div class="tablebox"><table><thead><tr><th data-s="fav"></th><th data-s="name">Inwestycja i udogodnienia</th><th data-s="available" class="n">Dostępne / łącznie</th><th data-s="soldpct">Sprzedane</th><th data-s="reserved" class="n">Rezerwacje</th><th data-s="in_limit" class="n">W kryteriach</th><th data-s="best" class="n">Najlepsza ocena</th><th data-s="min_price" class="n">Najtańsze</th><th data-s="min_ppm" class="n">Od zł/m²</th><th data-s="oddanie">Oddanie</th><th data-s="chg30" class="n">Zmiany cen (30 dni)</th><th>Deweloper</th><th>Moja notatka</th></tr></thead><tbody id="tb-invs"></tbody></table></div>
<p class="mut">Ikona zakładki dodaje całą inwestycję do Mojej listy. Notatki przy inwestycjach <span class="gdzieZapis">zapisują się w tej przeglądarce</span> (te same widać w Mojej liście).</p>
<p class="mut">„Łącznie” = wszystkie lokale wystawione w inwestycji (także sprzedane), wg deweloperuch.pl, strony dewelopera lub dane.gov.pl; „?” = źródło tego nie podaje. Kliknij nazwę, żeby zobaczyć mieszkania.</p>
</div>

<div id="view-wt" class="view" hidden>
<h2>Rynek wtórny – Otodom i trojmiasto.pl</h2>
<div class="kpis" id="kpi-wt"></div>
<div class="bar flt" data-r="wt"><input type="search" id="wQ" placeholder="Szukaj: tytuł, ulica, dzielnica albo link/numer ogłoszenia…"><select id="wAdd"><option value="">Dodane: kiedykolwiek</option><option value="n">nieprzejrzane (NOWE/TANIEJ)</option><option value="0">dzisiaj</option><option value="2">ostatnie 3 dni</option><option value="6">ostatnie 7 dni</option><option value="13">ostatnie 14 dni</option></select><select id="wDist"><option value="">Wszystkie dzielnice</option></select>
 <label class="rng">Pokaż oferty od <input type="range" id="wMin" min="0" max="100" step="5" value="0"> <b id="wMinV">0</b> pkt</label>
 <select id="wStr"><option value="">Strefa: każda</option><option value="A">A – Dolny Taras</option><option value="B">B – blisko tramwaju/SKM</option><option value="C">C – reszta</option></select>
 <select id="wDj"><option value="">Dojazd: każdy</option><option value="800">do 10 min pieszo</option><option value="1200">do 15 min pieszo</option></select>
 <label><input type="checkbox" id="wLim"> tylko w limicie</label><label><input type="checkbox" id="wGym"> z siłownią</label><label><input type="checkbox" id="wTar"> z dużym tarasem/balkonem</label><label><input type="checkbox" id="wHid" checked> ukryj odrzucone</label><label title="Partery bez Waszej decyzji (Parter OK / nie), od najlepszej oceny"><input type="checkbox" id="wPar"> parter do sprawdzenia</label><label class="mut keep">Sortuj: <select id="wSort" class="sortsel"><option value="score:-1">ocena</option><option value="price:1">cena – od najniższej</option><option value="kosztT:1">koszt całkowity</option><option value="ppm:1">zł/m²</option><option value="dist:1">dojazd</option><option value="area:-1">metraż – od największego</option><option value="atp:-1">atuty</option><option value="since:-1">najnowsze</option><option value="year:-1">rok budowy</option></select></label><span class="mut keep" id="wCount"></span></div>
<div class="oflist" id="tb-wt"></div>
<p class="mut">Duplikaty z różnych portali są połączone (najtańsze źródło na górze). „Ukryj” w szczegółach oferty chowa ogłoszenie. Położenie z portali bywa przybliżone – takie ogłoszenia mają dopisek przy uwagach i ocenę najwyżej 60–80.</p>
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
<p class="mut">Ikona zakładki na zdjęciu oferty (albo „Na listę” w szczegółach) i przy inwestycji dodaje ją tutaj. Lista i notatki <span class="gdzieZapis">zapisują się w tej przeglądarce</span>. Zmiany cen liczymy od dnia dodania do listy.</p>
<div class="bar" id="bkBar"><button id="bkSave" type="button">Zapisz kopię listy</button><button id="bkLoad" type="button">Wczytaj kopię…</button><input type="file" id="bkFile" accept=".json,application/json" hidden><span class="mut" id="bkInfo"></span></div>
<h2 id="favChgT">Zmiany cen</h2>
<div class="k-list" id="tb-favchg"></div>
<h2>Inwestycje</h2>
<div class="tablebox"><table><thead><tr><th></th><th>Inwestycja</th><th class="n">Dostępne</th><th class="n">W kryteriach</th><th class="n">Najlepsza ocena</th><th class="n">Najtańsze</th><th class="n">Od zł/m²</th><th>Oddanie</th><th>Notatka</th></tr></thead><tbody id="tb-favinv"></tbody></table></div>
<h2>Mieszkania</h2>
<div class="bar"><label class="mut">Sortuj: <select id="fSort" class="sortsel"><option value="added:1">kolejność dodania</option><option value="score:-1">ocena</option><option value="price:1">cena</option><option value="kosztT:1">koszt całkowity</option><option value="chg:1">zmiana ceny od dodania</option><option value="dist:1">dojazd</option></select></label></div>
<div class="oflist" id="tb-fav"></div>
</div>

<div id="health" class="mut" style="margin-top:28px"></div>
</div>
<aside id="det" hidden aria-label="Szczegóły oferty"></aside>
<div id="toast" role="status" hidden><span></span><button type="button">Cofnij</button></div>
<dialog id="powod" aria-labelledby="powodT"><form method="dialog"><h3 id="powodT"></h3><div class="pchips"></div><input type="text" aria-label="Powód" placeholder="powód (opcjonalnie)" autocomplete="off"><div class="pend"><button class="btn" type="button" data-anuluj>Anuluj</button><button class="btn on" value="ok">Zapisz</button></div></form></dialog>
<svg xmlns="http://www.w3.org/2000/svg" style="display:none">
<symbol id="i-bookmark" viewBox="0 0 24 24"><path d="M6.5 3.5h11v17l-5.5-3.8-5.5 3.8z"/></symbol>
<symbol id="i-thumb-down" viewBox="0 0 24 24"><path d="M7.5 14V3.5M7.5 14l3.6 6.5a2.4 2.4 0 0 0 2.4-2.4V15h5a2 2 0 0 0 2-2.3l-1.2-7.4a2.2 2.2 0 0 0-2.2-1.8H7.5M7.5 14H5a1.5 1.5 0 0 1-1.5-1.5v-7.5A1.5 1.5 0 0 1 5 3.5h2.5"/></symbol>
<symbol id="i-home-heart" viewBox="0 0 24 24"><path d="M3.5 11 12 3.8l8.5 7.2v9.5h-17z"/><path d="M12 17.6s-3-1.8-3-3.8a1.5 1.5 0 0 1 3-.6 1.5 1.5 0 0 1 3 .6c0 2-3 3.8-3 3.8z"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24"><path d="m4.5 12.5 4.8 4.8L19.5 7"/></symbol>
<symbol id="i-x" viewBox="0 0 24 24"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/></symbol>
<symbol id="i-chev" viewBox="0 0 24 24"><path d="m14.5 6-6 6 6 6"/></symbol>
<symbol id="i-link" viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3A4 4 0 0 0 13 5.3l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></symbol>
<symbol id="i-alert" viewBox="0 0 24 24"><path d="M12 3.5 21.5 20h-19z"/><path d="M12 10v4.5M12 17.2v.01"/></symbol>
<symbol id="i-dot" viewBox="0 0 24 24"><circle cx="12" cy="12" r="1.8"/></symbol>
<symbol id="i-tram" viewBox="0 0 24 24"><rect x="5" y="5.5" width="14" height="11.5" rx="3"/><path d="M5 11h14M9.5 2.5h5M12 2.5v3M9 21l1.4-4M15 21l-1.4-4"/><path d="M9 14h.01M15 14h.01"/></symbol>
<symbol id="i-train" viewBox="0 0 24 24"><rect x="6" y="3" width="12" height="14" rx="4"/><path d="M6 10h12M8.5 21l2-4M15.5 21l-2-4"/><path d="M9.5 13.5h.01M14.5 13.5h.01"/></symbol>
<symbol id="i-building" viewBox="0 0 24 24"><path d="M4 20.5V8l6-4v16.5M10 20.5V10l10 3v7.5M2.5 20.5h19M7 11v.01M7 14v.01M7 17v.01M14 15.5v.01M17 15.5v.01M14 18v.01M17 18v.01"/></symbol>
<symbol id="i-shop" viewBox="0 0 24 24"><path d="M4 9.5 5.5 4h13L20 9.5M4.5 9.5v11h15v-11M4 9.5h16M9.5 20.5v-6h5v6"/></symbol>
</svg>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO" crossorigin="anonymous"></script>
<script>
const D=__DATA__;
const $=id=>document.getElementById(id);
// mniejsza zmiana ceny to zwykle korekta metrażu o 0,01 m² (Sky Point 2.01.2027: −162 zł), nie obniżka
const PROG=D.progObn||0.005, spadek=(prev,now)=>!!prev&&!!now&&now<=prev*(1-PROG), zmiana=(prev,now)=>spadek(prev,now)||(!!prev&&now>=prev*(1+PROG));
const fmt=x=>x==null||isNaN(x)?'–':Math.round(x).toLocaleString('pl-PL'), pct=x=>(x>0?'+':'')+(x*100).toFixed(1)+'%';
const day=s=>new Date(s+'T00:00:00'), ago=(s,n)=>s&&(day(D.today)-day(s))/864e5<=n;
const addOk=(x,v)=>!v||(v==='n'?(isNew(x)||isCheaper(x)):(ago(x.first_seen,+v)&&x.first_seen!==D.wtFirst&&!(x.kind==='p'&&x.first_seen<=(INVFIRST[x.investment]||''))));
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const uu=s=>/^https?:\/\//i.test(String(s??''))?esc(s):'#';   // link z ogłoszenia: tylko http(s), z escapowaniem
const LS={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const scColor=s=>s==null?'#888':s>=75?'#1f7a4d':s>=60?'#3c7d6e':s>=45?'#8a6a1f':'#77776f';
const scBadge=x=>x.score==null?'<span class="mut">–</span>':`<span class="wsc ${x.score>=75?'hi':x.score<45?'lo':''}" title="${x.parts?Object.entries(x.parts).map(([k,v])=>k+': '+v).join(', '):''}">${x.score}</span>`;

// ---------- kredyt
const KC=D.kredyt||{};let K=Object.assign({wk:KC.wklad_wlasny||200000,pr:KC.oprocentowanie_proc||5.35,la:KC.lata||25},LS.get('kredyt',{}));
$('kWk').value=K.wk;$('kPr').value=K.pr;$('kLa').value=K.la;
function rata(total){if(!total)return null;const kw=Math.max(0,total-K.wk),i=K.pr/100/12,n=K.la*12;return kw<=0?0:kw*i/(1-Math.pow(1+i,-n))}
const kosztTip=k=>k?`cena ${fmt(k.cena)}${k.pcc?' + PCC '+fmt(k.pcc):''}${k.prowizja?' + prowizja '+fmt(k.prowizja):''}${k.wykonczenie?' + wykończenie '+fmt(k.wykonczenie):''}${k.obowiazkowe?' + obowiązkowe dopłaty u dewelopera (np. miejsce postojowe, komórka) '+fmt(k.obowiazkowe):''}${k.remont?' + remont (🔨) '+fmt(k.remont):''} = ${fmt(k.total)} zł`:'';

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
// kwota w tej samej postaci co cena na karcie: apartamenty inwestycyjne netto, reszta brutto
const kw=(x,v)=>v==null?v:isInw(x)?v/1.23:v, kwJ=x=>isInw(x)?'zł netto':'zł';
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
const STREFA_T={A:'strefa A – Dolny Taras (budżet 800 tys.)',B:'strefa B – do ok. 11 min pieszo do tramwaju/SKM albo Letnica (budżet 720 tys.)',C:'strefa C – peryferia / tylko planowana PKM (budżet 650 tys.)'};
const ofStrefa=x=>x.strefa?`<span class="z ${x.strefa}" title="${STREFA_T[x.strefa]}">${x.strefa}</span>`:'';
const ofUrl=x=>x.url||(x.sources&&x.sources[0]&&x.sources[0].url)||'';
const ofAdr=x=>x.kind==='p'?esc(x.investment+(x.name?' – '+x.name:'')):esc(x.street||(x.title||'').slice(0,60)||'(adres nieznany)');
const ofTytul=x=>x.kind==='p'?(isInw(x)?'apartament inwestycyjny':'od dewelopera')+(x.developer?' · '+esc(x.developer):''):esc(x.title||'');
// przystanki: [ikona, nazwa, metry pieszo, trasa policzona?, klasa koloru]; PKM zawsze z dopiskiem „plan.”
function ofStops(x){const s=[];
 if(x.tram&&x.tram[0]<2000)s.push({i:'tram',k:'tramwaj',n:x.tram[1],t:x.tram,c:'ok'});
 if(x.kolej&&x.kolej[0]<2000)s.push({i:'train',k:'SKM',n:String(x.kolej[1]).replace('Gdańsk ',''),t:x.kolej,c:'ok'});
 if(x.budowa&&x.budowa[0]<1600)s.push({i:'tram',k:'tramwaj w budowie',n:'',t:x.budowa,c:''});
 if(x.pkm&&x.pkm[0]<1600)s.push({i:'train',k:'PKM',n:String(x.pkm[1]).replace(' (planowana)','').replace(/^PKM /,''),t:x.pkm,c:'pl'});
 return s.sort((a,b)=>(a.c==='pl')-(b.c==='pl')||a.t[0]-b.t[0]).map(o=>Object.assign(o,{c:o.c==='ok'&&o.t[0]>1200?'':o.c}))}
const ofStop=s=>`<span class="${s.c}">${I(s.i)} ${walkTxt(s.t)}</span> ${esc(s.k+(s.n?' '+s.n:''))}`;
const ofDj1=x=>{const s=ofStops(x),t=s.find(o=>o.c!=='pl')||s[0];return t?`<span class="dj">${ofStop(t)}</span>`:'<span class="dj mut">daleko od tramwaju/SKM</span>'};
const ofDj=x=>{const s=ofStops(x).slice(0,2);return `<span class="dj">${s.length?s.map(ofStop).join(' · '):'<span class="mut">daleko od tramwaju/SKM</span>'}${x.zycie?' · '+zycieTxt(x.zycie):''}</span>`};
const ofRok=x=>x.kind==='p'?(((D.info||{})[x.investment]||{}).oddanie?'oddanie '+((D.info||{})[x.investment].oddanie).slice(0,7):'nowe'):(x.year?x.year+' r.':'rok ?');
const ofFakty=(x,krotko)=>{const a=x.area||x.size;return `<span class="facts"><b>${a?a.toLocaleString('pl-PL',{maximumFractionDigits:1}):'?'} m²</b> · ${x.rooms??'?'} pok. · piętro ${x.floor??'?'}${x.floors?'/'+x.floors:''}${krotko?'':' · '+ofRok(x)+(x.rent?` · czynsz ${fmt(x.rent)} zł`:'')}</span>`};
const vsDz=x=>{if(!x.ratio)return '';const p=Math.round((x.ratio-1)*100);return `<span class="${p<=-5?'down':p>=15?'up':''}" title="zł/m² (z wykończeniem, bez parkingu) na tle mediany ofert z budynków od 2000 r. w dzielnicy">${p>0?'+':''}${p}% vs dzielnica</span>`};
// uwagi (czerwone) i atuty (zielone) – ten sam zestaw dla dewelopera i rynku wtórnego
// na karcie jedna uwaga: najpierw to, co wyklucza (budżet strefy, podejrzana cena), potem cesja/rezerwacja, potem reszta
const LAGODNE=/^(możliwa prowizja|położenie|długa ulica|brak położenia|oddanie )/i;   // drobne uwagi: szare, nie zasłaniają werdyktu
const uwWaga=t=>/budżet|podejrzan/i.test(t)?0:/cesj|rezerwac|spółdziel/i.test(t)?1:2;
function ofUwagi(x){const u=[],pa=paOf(x);
 if(pa)u.push(['mu',pa.v==='ok'?'parter OK (Wasza decyzja)':'parter – nie (Wasza decyzja)']);
 (x.kind==='p'?(x.snotes||[]).filter(n=>!n.startsWith('apartament')):(x.notes||[]).filter(n=>!(pa&&/^parter /.test(n)))).slice().sort((a,b)=>uwWaga(a)-uwWaga(b)).forEach(n=>u.push([LAGODNE.test(plain(n))?'lg':'uw',n]));
 if(x.status==='reserved')u.push(['uw','rezerwacja']);
 if(x.kind==='p'&&x.chg!=null&&x.chg>=0.05)u.push(['uw','podwyżka '+pct(x.chg)+' od 1. ceny']);
 if(x.kind==='p'&&x.chg!=null&&x.chg<=-0.02)u.push(['dn','obniżka '+pct(x.chg)+' od 1. ceny']);
 if(x.drop&&spadek(x.drop.prev,x.drop.now))u.push(['dn','obniżka '+pct(x.drop.now/x.drop.prev-1)]);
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
// ---------- KARTA OFERTY (wygląd D): zdjęcie + cena + 3 linie; wszystko inne w panelu szczegółów (#det)
// oferta(x,'P') – karta w siatce (listy ofert, Nowe, Moja lista); oferta(x,'K') – wiersz z miniaturą (zmiany cen, mapa).
// Kliknięcie karty otwiera panel: na komputerze z prawej, na telefonie na pełnym ekranie; link #o=<id> też go otwiera.
const I=n=>`<svg class="i" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const plain=t=>String(t??'').replace(/^[^\p{L}\p{N}]+/u,'');   // atuty z Pythona zaczynają się od emoji – zdejmujemy przy rysowaniu
const cap=s=>s?s.charAt(0).toUpperCase()+s.slice(1):'';
const ofImg=(x,i)=>{const u=(x.photos||[])[i];if(!u)return '';const src=/olxcdn\.com\/.*\/image$/.test(u)?u+';s=552x400':u;
 return `<img src="${uu(src)}" loading="lazy" referrerpolicy="no-referrer" alt="" onerror="brakFoto(this)">`};
function brakFoto(i){const d=document.createElement('div');d.className='none';d.textContent='zdjęcie niedostępne';i.replaceWith(d)}
// adres na karcie: bez ulicy najpierw dzielnica, potem tytuł ogłoszenia (inaczej długi tytuł zasłania dzielnicę)
const adrHtml=x=>x.kind==='w'&&!x.street&&x.district?`${esc(x.district)}<span> · ${esc((x.title||'').slice(0,60))}</span>`:`${ofAdr(x)}${x.district?`<span>, ${esc(x.district)}</span>`:''}`;
const ofCena=x=>isInw(x)?`${fmt(x.netto)} zł netto`:`${fmt(x.price)} zł`;
const ofBadge=x=>isNew(x)?'<span class="bdg">Nowe</span>':isCheaper(x)?`<span class="bdg cheap">${tys(kw(x,SEEN[x.id]-x.price))} taniej</span>`:x.active===false?'<span class="bdg gone">Zniknęło</span>':'';
const favIc=x=>`<button class="fav ${FAV[x.id]?'on':''}" data-fav="${esc(x.id)}" title="${FAV[x.id]?'Na Mojej liście – kliknij, żeby usunąć':'Dodaj do Mojej listy'}" aria-label="Moja lista">${I('bookmark')}</button>`;
const scTxt=x=>x.score==null?'':`<span class="sc ${x.score>=75?'hi':x.score<45?'lo':''}" title="ocena ${x.score} na 100 pkt">${x.score}<small> pkt</small></span>`;
const pietroTxt=x=>x.floor==null?'piętro ?':x.floor===0?'parter':x.floor+'. piętro';
const djTxt=x=>{const s=ofStops(x),t=s.find(o=>o.c!=='pl')||s[0];if(!t)return 'daleko od tramwaju i SKM';
 return `${t.k} ${t.t[3]?'':'≈'}${Math.max(1,Math.round(t.t[0]/80))} min pieszo${t.c==='pl'?' (planowana)':''}`};
const ofKlasy=x=>[disOf(x)?'disl':'',x.in_limit===false||x.active===false?'over':'',DET===x.id?'sel':''].join(' ');
// sygnał: 👎 z powodem → zniknęło → „warte obejrzenia” (zielone) i pod nim poważna uwaga albo „odpuść” (czerwone); drobna uwaga (szara) tylko, gdy nie ma nic innego
function ofSig(x){const d=disOf(x),uw=ofUwagi(x),u=uw.find(c=>c[0]==='uw'),l=uw.find(c=>c[0]==='lg'),w=x.review&&VD(x.review.verdict)==='w';
 return d?`<div class="sig mu">Nie dla nas${d.why?': '+esc(d.why):''}</div>`
  :x.active===false?`<div class="sig mu">Zniknęło z oferty${x.gone_date?' '+fmtD(x.gone_date):''} ${soldTxt(x)}</div>`
  :(w?'<div class="sig good">Claude: warte obejrzenia</div>':'')+(u?`<div class="sig warn">${esc(cap(plain(u[1])))}</div>`:x.review&&VD(x.review.verdict)==='o'?'<div class="sig warn">Claude: odpuść</div>':!w&&l?`<div class="sig mu">${esc(cap(plain(l[1])))}</div>`:'')}
const zmKw=v=>(v>0?'+':'−')+fmt(Math.abs(v))+' zł';
// zmiany ceny oferty z Mojej listy od dnia dodania (drobne, poniżej progu PROG, pomijamy): kroki z historii, a gdy cena jest inna bez wpisu w historii
// (np. najtańsze jest teraz ogłoszenie z drugiego portalu) – sama różnica. null = cena taka jak przy dodaniu, bez zmian po drodze
function favZmiany(x,f){const kr=(x.history||[]).filter((h,i,a)=>i&&h[1]!==a[i-1][1]&&h[0]>f.added).map(h=>({d:h[0],p:h[1]}));
 const od=f.price||(kr.length?(x.history||[]).filter(h=>h[0]<kr[0].d).pop()[1]:null);
 return !od||!x.price||(!zmiana(od,x.price)&&!kr.some((k,i)=>zmiana(i?kr[i-1].p:od,k.p)))?null:{od,kr,d:kr.length?kr[kr.length-1].d:''}}
const favZmHtml=(x,f,z)=>{const r=kw(x,x.price-z.od),kl=r<0?'down':r>0?'up':'mut';
 return `${r?`<s>${fmt(kw(x,z.od))}</s> → `:''}<b>${fmt(kw(x,x.price))} ${kwJ(x)}</b> <span class="${kl}">${r?`${zmKw(r)} (${pct(x.price/z.od-1)})`:'jak w dniu dodania, ale po drodze się zmieniała'}</span><br><span class="mut">na liście od ${fmtD(f.added)}${
  z.kr.length?` · ${z.kr.length>1?'zmiany':'zmiana'}: ${z.kr.slice(-4).map(k=>`${fmtD(k.d)} na ${fmt(kw(x,k.p))} zł`).join(', ')}`:''}</span>${r<0?min30Html(x):''}`};
// promocja u dewelopera: najniższa cena z 30 dni przed obniżką (podaje ją sam deweloper) – cena „przed” bywa katalogowa
const min30Html=x=>!x.min30?'':`<br><span class="${x.min30<x.price?'up':'mut'}">najniższa cena z 30 dni przed obniżką: ${fmt(kw(x,x.min30))} ${kwJ(x)}${x.min30<x.price?` – teraz o ${fmt(kw(x,x.price-x.min30))} zł drożej`:''}</span>`;
// o – dodatki z miejsca wywołania: {fav:wpis z Mojej listy, chg:zmiana od dodania, extra:html (np. zmiana ceny)}
function oferta(x,lvl,o){o=o||{};const id=esc(x.id),a=x.area||x.size,pr=isInw(x)?x.netto:x.price;
 const fakty=`${a?a.toLocaleString('pl-PL',{maximumFractionDigits:1}):'?'} m²${x.rooms==null?'':` · ${x.rooms} pok.`} · ${pietroTxt(x)}`;
 const adrL=adrHtml(x);
 const meta=(o.extra?`<div class="sig">${o.extra}</div>`:'')+(o.fav?`<div class="sig mu">dodane ${fmtD(o.fav.added)}${o.chg!=null&&Math.abs(o.chg)>=PROG?` · <span class="${o.chg<0?'down':'up'}">${zmKw(kw(x,x.price-o.fav.price))} (${pct(o.chg)})</span>`:''}${o.fav.note?' · jest notatka':''}</div>`:'');
 const at=`data-of="${id}" data-open="${id}" tabindex="0" role="button" aria-label="${esc(plain(ofAdr(x)))} – szczegóły"`;
 const img=ofImg(x,0),none=`<div class="none">${I('building')}<span>${x.kind==='p'?esc(x.investment||'inwestycja'):'brak zdjęć'}</span></div>`;
 if(lvl==='K')return `<div class="of k ${ofKlasy(x)}" ${at}><div class="ph${img?'':' nofot'}">${img||none}</div><div class="tx">
  <div class="l1"><span class="pr">${tys(pr)} zł</span>${scTxt(x)}</div><div class="ad">${adrL}</div><div class="fa">${fakty} · ${djTxt(x)}</div>${meta}${ofSig(x)}</div></div>`;
 return `<article class="of p ${ofKlasy(x)}" ${at}><div class="ph${img?'':' nofot'}">${img||none}${ofBadge(x)}${favIc(x)}</div>
  <div class="tx"><div class="l1"><span class="pr">${tys(pr)} zł${isInw(x)?' netto':''}<small>koszt ${x.koszt?tys(x.koszt.total):'?'}</small></span>${scTxt(x)}</div>
  <div class="ad">${adrL}</div><div class="fa">${fakty}</div><div class="fa">${x.strefa?'Strefa '+x.strefa+' · ':''}${djTxt(x)}</div>${meta}${ofSig(x)}</div></article>`}
// ---------- panel szczegółów
const detAkcje=x=>{const f=FAV[x.id],d=DIS[x.id]||disOf(x),w=WN[x.id];return `<div class="acts">
 <button class="btn ${f?'on':''}" data-fav="${esc(x.id)}">${I('bookmark')}${f?'Na liście':'Na listę'}</button>
 <button class="btn ${d?'on':''}" data-dis="${esc(x.id)}" title="${d&&d.why?esc('Powód: '+d.why):'Nie podoba mi się – przesuń na koniec listy'}">${I('thumb-down')}Nie dla nas</button>
 ${x.kind==='w'?`<button class="btn ${w?'on':''}" data-wn="${esc(x.id)}" title="Klikaj: ładne (+${WNC.ladne_pkt} pkt) → może być → do remontu (+${fmt(WNC.remont_zl_m2)} zł/m² do kosztu) → bez oceny">${I('home-heart')}${w?'Wnętrze: '+WNT[w.v]:'Wnętrze'}</button>`:''}
 ${x.kind==='w'&&x.floor===0?(pa=>`<button class="btn ${pa&&pa.v==='ok'?'on':''}" data-pa="${esc(x.id)}" data-pv="ok" title="Parter z prywatnością (wysoki, osłonięty) – bez kary${x.parter_kara?' (+'+x.parter_kara+' pkt)':''}, wraca do limitu. Wspólne dla Was.">${I('check')}Parter OK</button><button class="btn ${pa&&pa.v==='nie'?'on':''}" data-pa="${esc(x.id)}" data-pv="nie" title="Parter widoczny z chodnika – ukryj ofertę. Wspólne dla Was.">${I('x')}Parter nie</button>`)(paOf(x)):''}
 ${isNew(x)||isCheaper(x)?`<button class="btn" data-seen="${esc(x.id)}">${I('check')}Przejrzane</button>`:''}
 ${x.kind==='w'&&x.key?`<button class="btn" data-hide="${esc(x.key)}" title="Ukryj ogłoszenie">${I('x')}Ukryj</button>`:''}
 ${ofUrl(x)?`<a class="btn" href="${uu(ofUrl(x))}" target="_blank" rel="noopener">Ogłoszenie ↗</a>`:''}</div>`};
// dlaczego ocena różni się od sumy składników (limity i kary liczy Python: budzet_cap, dojazd, położenie, werdykt)
function ocenaTxt(x){if(x.score==null)return '';const s=Math.round(Object.values(x.parts0||x.parts||{}).reduce((a,b)=>a+b,0)),b=x.score0??x.score,d=b-s;
 const v=x.review?VD(x.review.verdict):'',c=v==='w'?b-5:b,uw=ofUwagi(x).map(u=>u[1]),st=x.strefa?' '+x.strefa:'';let o='';
 if(d>=2)o=v==='w'?'Resztę dodaje werdykt Claude „warte obejrzenia”.':'';
 else if(d<=-2&&b<100){const lim=c===35&&uw.some(n=>/^ponad budżet/i.test(n))?`Koszt przekracza budżet strefy${st} o ponad 5%, dlatego ocena to najwyżej 35`:c===50&&uw.some(n=>/^na granicy budżetu/i.test(n))?`Koszt przekracza budżet strefy${st}, dlatego ocena to najwyżej 50`:'';
  o=lim?lim+(v==='w'?' (+5 za werdykt „warte obejrzenia”).':'.'):b===40&&v==='o'?'Werdykt Claude to „odpuść”, dlatego ocena to najwyżej 40.':'Ocenę obniżają uwagi poniżej (dojazd, niepewne położenie, stan albo werdykt).'}
 const w=x.score-b;if(w)o+=` Po Waszych decyzjach (wnętrze, parter): ${x.score} pkt.`;
 return o?`<p class="note2">${o.startsWith(' ')?'':`Składniki dają razem ${s} pkt. `}${o.trim()}</p>`:''}
function ofDet(x){const p=x.parts||{},k=x.koszt,f=FAV[x.id],a=x.area||x.size,ph=(x.photos||[]).slice(0,4),r=x.ratio?Math.round((x.ratio-1)*100):null;
 const gal=ph.length?`<div class="gal n${ph.length}">${ph.map((u,i)=>`<a href="${uu(ofUrl(x))}" target="_blank" rel="noopener">${ofImg(x,i)}</a>`).join('')}</div>`:'';
 const fakty=[`${a?a.toLocaleString('pl-PL',{maximumFractionDigits:1}):'?'} m²`,x.rooms==null?'liczba pokoi nieznana':`${x.rooms} pok.`,pietroTxt(x)+(x.floors?' z '+x.floors:''),ofRok(x),x.rent?`czynsz ${fmt(x.rent)} zł`:''].filter(Boolean).join(' · ');
 const bars=Object.keys(PMAX).filter(n=>n in p).map(n=>{const v=p[n],m=PMAX[n];return `<span>${cap(PNAZ[n])}</span><span class="pbar"><i class="${v<0?'neg':''}" style="width:${Math.min(100,Math.abs(v)/m*100)}%"></i></span><span class="v">${v}/${m}</span>`}).join('');
 const st=ofStops(x).slice(0,3).map(s=>`<div class="li">${I(s.i)}<span class="dj"><span class="${s.c}">${walkTxt(s.t)}</span> pieszo · ${esc(s.k+(s.n?' '+s.n:''))}${s.c==='pl'?' <span class="m">(planowana)</span>':''}</span></div>`).join('');
 const z=x.zycie?`<div class="li">${I('shop')}<span>${zycieTxt(x.zycie)}</span></div>`:'';
 const uw=ofUwagi(x).map(([c,t])=>`<div class="li ${c==='uw'?'warn':c==='dn'?'good':''}">${I(c==='uw'?'alert':c==='dn'?'check':'dot')}<span class="${c==='lg'?'m':''}">${esc(cap(plain(t)))}</span></div>`).join('');
 const pl=ofAtuty(x).map(([,t,pk])=>`<div class="li">${I('check')}<span>${esc(cap(plain(t)))}${pk?` <span class="m">+${pk} pkt</span>`:''}</span></div>`).join('');
 const src=x.kind==='w'?(x.sources||[]).map(s=>`${s.active===false?`<span class="mut">${esc(s.source)} (zdjęte)</span>`:`<a href="${uu(s.url)}" target="_blank" rel="noopener">${esc(s.source)}</a>`} · ${fmt(s.price)} zł${s.seller?' · '+esc(String(s.seller).slice(0,30)):''}`).join('<br>')
  :`<a href="${uu(x.url)}" target="_blank" rel="noopener">strona lokalu</a>${x.dev_url?` · <a href="${uu(x.dev_url)}" target="_blank" rel="noopener">strona inwestycji</a>`:''}${x.history_url?` · <a href="${uu(x.history_url)}" target="_blank" rel="noopener">historia ceny (deweloperuch)</a>`:''}`;
 const hist=x.history&&x.history.length>1?`${spark(x.history)} <span class="mut">${x.history.map(h=>fmtD(h[0])+': '+fmt(h[1])).slice(-4).join(' → ')}${isInw(x)?' (brutto)':''}</span>`:'<span class="mut">Bez zmian ceny.</span>';
 const ix=DETL.indexOf(x.id),nav=ix>=0&&DETL.length>1?`<div class="dnav"><button class="icb" data-krok="-1" ${ix?'':'disabled'} title="Poprzednia (←)" aria-label="Poprzednia oferta">${I('chev')}</button><span>${ix+1} z ${DETL.length}</span><button class="icb" data-krok="1" ${ix<DETL.length-1?'':'disabled'} title="Następna (→)" aria-label="Następna oferta"><svg class="i nx" aria-hidden="true"><use href="#i-chev"/></svg></button></div>`:'';
 return `<div class="dbar"><button class="icb" data-close title="Zamknij (Esc)" aria-label="Zamknij">${I('x')}</button>${nav}
  <a class="icb" href="#o=${encodeURIComponent(x.id)}" data-link="${esc(x.id)}" title="Skopiuj link do tej oferty">${I('link')}</a></div>${gal}
 <div class="dh"><div class="l1"><span class="pr">${ofCena(x)}</span>${scTxt(x)}</div>
  <div class="ad">${adrHtml(x)}${x.strefa?`<span title="${STREFA_T[x.strefa]}"> · strefa ${x.strefa}</span>`:''}</div>
  <div class="fa">${fakty}</div><div class="tt">${ofTytul(x)}</div></div>
 ${detAkcje(x)}
 <div class="sec"><h3>Pieniądze</h3><div class="nums"><div>Koszt całkowity<b>${k?fmt(k.total)+' zł':'?'}</b></div><div>Rata miesięcznie<b>${x.rata!=null?fmt(x.rata)+' zł':'–'}</b></div>
  <div>Cena za m²<b>${fmt(isInw(x)?x.ppmn:x.ppm)} zł</b></div><div>Na tle dzielnicy<b class="${r!=null&&r<=-5?'down':r!=null&&r>=15?'up':''}">${r==null?'–':(r>0?'+':'')+r+'%'}</b></div></div>
  <p class="note2">${k?cap(kosztTip(k))+'.':''}${isInw(x)?` Brutto ${fmt(x.price)} zł.`:''} Rata: wkład ${fmt(K.wk)} zł, ${K.pr.toLocaleString('pl-PL')}%, ${K.la} lat.</p></div>
 <div class="sec"><h3>Ocena <span>${x.score??'–'} na 100 pkt</span></h3>${bars?`<div class="bars">${bars}</div>`:'<span class="mut">Brak rozbicia.</span>'}${bars?ocenaTxt(x):''}</div>
 <div class="sec"><h3>Dojazd i okolica</h3>${st||'<p>Daleko od tramwaju i SKM.</p>'}${z}</div>
 ${uw||pl?`<div class="sec"><h3>Uwagi i plusy</h3>${uw}${pl}</div>`:''}
 ${x.review?`<div class="sec"><h3>Ocena Claude <span>${fmtD(x.review.date)}</span></h3><p><span class="vd ${VD(x.review.verdict)}">${esc(cap(x.review.verdict||'ocena'))}.</span> ${esc(x.review.text||'')}</p></div>`:''}
 <div class="sec"><h3>Historia ceny</h3><div>${hist}${min30Html(x)}</div><div class="src" style="margin-top:6px">${ofSince(x)}</div>${rcnBox(x)}
  ${x.active===false?`<p style="margin-top:6px"><b>Zniknęło z oferty</b>${x.gone_date?' '+fmtD(x.gone_date):''} ${soldTxt(x)}</p>`:''}</div>
 <div class="sec"><h3>Źródła</h3><div class="srcs">${src}</div></div>
 <div class="sec"><h3>Nasza notatka</h3>${f?`<textarea class="note" data-note="${esc(x.id)}" rows="3" placeholder="np. obejrzane, zadzwonić w poniedziałek…">${esc(f.note||'')}</textarea>`:'<p class="mut">Dodaj ofertę do Mojej listy („Na listę”), żeby zapisać notatkę.</p>'}</div>`}
// DETL – oferty z listy, z której otwarto szczegóły (‹ 3 z 7 ›). Otwarcie dodaje wpis w historii, więc „wstecz” w telefonie zamyka szczegóły.
let DET=null,DETL=[];try{history.scrollRestoration='manual'}catch(e){}   // inaczej „wstecz” przewija listę do miejsca sprzed otwarcia
function openDet(id,keep,bezWpisu){const byl=DET;const x=ofFind(id),el=$('det');if(!x){if(keep)closeDet();return false}DET=x.id;const sc=keep?el.scrollTop:0;
 el.innerHTML=ofDet(x);el.hidden=false;el.scrollTop=sc;document.body.classList.add('det-open');if(!keep&&typeof MAP!=='undefined'&&MAP)setTimeout(()=>MAP.invalidateSize(),0);
 document.querySelectorAll('.of[data-of]').forEach(c=>c.classList.toggle('sel',c.dataset.of===x.id));
 if(!keep){const u='#o='+encodeURIComponent(x.id);if(byl||bezWpisu)history.replaceState(history.state,'',u);else history.pushState({det:1},'',u);const b=el.querySelector('[data-close]');if(b)b.focus({preventScroll:true})}return true}
function closeDet(){if(!DET)return;const id=DET;DET=null;$('det').hidden=true;document.body.classList.remove('det-open');if(MAP)setTimeout(()=>MAP.invalidateSize(),0);
 document.querySelectorAll('.of.sel').forEach(c=>c.classList.remove('sel'));
 if(history.state&&history.state.det&&location.hash.startsWith('#o='))history.back();else history.replaceState(null,'','#'+LS.get('tab','best'));
 const c=document.querySelector(`.of[data-of="${CSS.escape(id)}"]`);if(c){c.focus({preventScroll:true});c.scrollIntoView({block:'nearest'})}}
// przejście do innej zakładki przy otwartych szczegółach: najpierw je zamknij (cofnij wpis), potem przełącz
function przejdz(v){if(DET&&history.state&&history.state.det)addEventListener('popstate',()=>setTimeout(()=>show(v),0),{once:true});else{closeDet();show(v);return}closeDet()}
document.addEventListener('click',e=>{if(e.target.closest('[data-close]')){e.preventDefault();closeDet();return}
 if(e.target.closest('button,a,textarea,input,select,summary,label'))return;const c=e.target.closest('[data-open]');if(!c)return;e.preventDefault();otworz(c)});
function otworz(c){const l=c.closest('#news')||c.closest('#today')||c.closest('#tb-favchg')||c.closest('.oflist');DETL=l?[...new Set([...l.querySelectorAll('[data-open]')].map(k=>k.dataset.open))]:[];openDet(c.dataset.open)}
function krok(n){const id=DETL[DETL.indexOf(DET)+n];if(!DET||!DETL.includes(DET)||!id||!openDet(id))return;
 const b=$('det').querySelector(`[data-krok="${n}"]:not(:disabled)`)||$('det').querySelector('[data-krok]:not(:disabled)');if(b)b.focus({preventScroll:true});
 const c=document.querySelector(`.view:not([hidden]) .of[data-of="${CSS.escape(id)}"]`);if(c)c.scrollIntoView({block:'nearest'})}
document.addEventListener('click',e=>{const b=e.target.closest('[data-krok]');if(b)krok(+b.dataset.krok)});
document.addEventListener('keydown',e=>{if($('powod').open)return;if(e.key==='Escape'&&DET){closeDet();return}
 if(DET&&(e.key==='ArrowLeft'||e.key==='ArrowRight')&&!e.altKey&&!e.metaKey&&!e.ctrlKey&&!e.target.closest('input,textarea,select,#map')){e.preventDefault();krok(e.key==='ArrowLeft'?-1:1);return}
 if((e.key==='Enter'||e.key===' ')&&e.target.matches&&e.target.matches('[data-open]')){e.preventDefault();otworz(e.target)}});
document.addEventListener('click',e=>{const a=e.target.closest('[data-link]');if(!a)return;e.preventDefault();const u=location.href.split('#')[0]+'#o='+encodeURIComponent(a.dataset.link);
 history.replaceState(history.state,'',u);if(navigator.clipboard)navigator.clipboard.writeText(u).then(()=>{a.classList.add('ok');a.title='Skopiowano link'},()=>{})});
document.addEventListener('input',e=>{const t=e.target.closest('textarea[data-note]');if(!t||!FAV[t.dataset.note])return;FAV[t.dataset.note].note=t.value;LS.set('fav',FAV)});
const FAVX={};   // oferty z Mojej listy, których nie ma już w aktywnych (zniknięte lokale deweloperów)
const ofFind=id=>ALL().find(y=>y.id===id)||FAVX[id]||null;
// lista kart ze stronicowaniem: najpierw 40, potem „pokaż kolejne”
const PAGE={};
function ofList(el,arr,lvl,key,o){const n=PAGE[key]||40;el.innerHTML=arr.length?arr.slice(0,n).map(x=>oferta(x,lvl,o&&o(x))).join('')+(arr.length>n?`<div class="pager"><button data-page="${key}">Pokaż kolejne (${Math.min(40,arr.length-n)} z ${arr.length-n})</button></div>`:''):'<p class="mut">Nic nie pasuje do filtrów.</p>'}
document.addEventListener('click',e=>{const b=e.target.closest('[data-page]');if(!b)return;const k=b.dataset.page;PAGE[k]=(PAGE[k]||40)+40;({best:renderBest,dev:renderDev,inw:renderInw,wt:renderWt,fav:renderFav})[k]()});

// ---------- ulubione i ukryte
let FAV=LS.get('fav',{}), HID=LS.get('wtHidden',{});
// Parter (wspólne dla pary): PA[id]={v:'ok'|'nie', date}. „ok” zdejmuje karę za parter i wraca do limitu, „nie” ukrywa ofertę.
let PA=LS.get('parter',{});
const paOf=x=>x&&x.kind==='w'&&x.floor===0?PA[x.id]||null:null;
const ukryte=x=>!!(HID[x.key]||(paOf(x)&&paOf(x).v==='nie'));
const paDoSprawdzenia=x=>x.kind==='w'&&x.floor===0&&!paOf(x);
const ALL=()=>P.concat(W);
// ---------- nowości od Twojej ostatniej wizyty: SEEN[id] = cena, którą widziałeś (zapisywane w przeglądarce)
let SEEN=LS.get('seen',null), NEWONLY=false, NEWALL=false;
const watched=()=>P.filter(r=>r.score!=null).concat(W.filter(x=>x.active&&!(paOf(x)&&paOf(x).v==='nie')));
if(!SEEN){SEEN={};const y=new Date(Date.parse(D.today+'T12:00:00Z')-864e5).toISOString().slice(0,10);
 watched().forEach(x=>{if((x.first_seen||'')<y)SEEN[x.id]=x.price});LS.set('seen',SEEN);LS.set('lastVisit',y)}
const isNew=x=>x&&x.id&&x.score!=null&&!(x.id in SEEN);
const isCheaper=x=>x&&x.id&&(x.id in SEEN)&&SEEN[x.id]&&spadek(SEEN[x.id],x.price);
const newBadge=x=>isNew(x)?`<span class="newb" data-seen="${esc(x.id)}" title="Nowe od Twojej ostatniej wizyty – kliknij, żeby oznaczyć jako przejrzane">NOWE</span>`
 :isCheaper(x)?`<span class="newb cheap" data-seen="${esc(x.id)}" title="Taniej niż przy Twojej ostatniej wizycie (było ${fmt(kw(x,SEEN[x.id]))} ${kwJ(x)}) – kliknij, żeby oznaczyć jako przejrzane">TANIEJ</span>`:'';
// zmień i pozwól cofnąć: zapamiętuje poprzednie wartości tylko tych wpisów, które zmieniła funkcja f
const STAN={seen:()=>SEEN,dislike:()=>DIS,wtHidden:()=>HID,parter:()=>PA,fav:()=>FAV,favInv:()=>FAVI,wnetrze:()=>WN};let _toT=null;
function zCofnij(txt,f){const kop=o=>JSON.parse(JSON.stringify(o)),przed={};Object.keys(STAN).forEach(n=>przed[n]=kop(STAN[n]()));const lv=LS.get('lastVisit',null);
 f();const zm=[];Object.keys(STAN).forEach(n=>{const po=STAN[n](),pr=przed[n];new Set([...Object.keys(po),...Object.keys(pr)]).forEach(k=>{if(JSON.stringify(po[k])!==JSON.stringify(pr[k]))zm.push([n,k,pr[k]])})});
 const t=$('toast'),zam=()=>{clearTimeout(_toT);t.hidden=true};if(!zm.length)return;t.firstElementChild.textContent=txt;t.hidden=false;clearTimeout(_toT);_toT=setTimeout(zam,8000);
 t.querySelector('button').onclick=()=>{zam();zm.forEach(([n,k,v])=>{if(v===undefined)delete STAN[n]()[k];else STAN[n]()[k]=v});new Set(zm.map(z=>z[0])).forEach(n=>LS.set(n,STAN[n]()));
  if(LS.get('lastVisit',null)!==lv)LS.set('lastVisit',lv);applyWn();recalc();renderAll()}}
// okno „dlaczego nie dla nas”: gotowe powody + własny tekst; Anuluj/Esc → null
const POWODY=['za drogo','za daleko','sypialnia','ciemne','słaby układ','brzydkie wnętrze','za mały balkon','ruchliwa ulica'];
function pytajPowod(tyt){return new Promise(ok=>{const d=$('powod'),i=d.querySelector('input'),ch=d.querySelector('.pchips'),lst=()=>i.value.split(',').map(s=>s.trim()).filter(Boolean);
 $('powodT').textContent=tyt;i.value='';const rys=()=>ch.innerHTML=POWODY.map(p=>`<button type="button" class="btn ${lst().includes(p)?'on':''}" aria-pressed="${lst().includes(p)}">${p}</button>`).join('');rys();i.oninput=rys;
 ch.onclick=e=>{const b=e.target.closest('button');if(!b)return;const p=b.textContent,l=lst();i.value=(l.includes(p)?l.filter(s=>s!==p):l.concat(p)).join(', ');rys()};
 d.querySelector('[data-anuluj]').onclick=()=>d.close('');d.returnValue='';d.onclose=()=>ok(d.returnValue==='ok'?i.value.trim():null);d.showModal()})}
const markSeen=ids=>{ids.forEach(id=>{const x=ALL().find(y=>y.id===id);if(x)SEEN[id]=x.price});LS.set('seen',SEEN)};
document.addEventListener('click',e=>{const b=e.target.closest('[data-seen]');if(!b)return;e.preventDefault();zCofnij('Oznaczono jako przejrzane',()=>markSeen([b.dataset.seen]));renderAll()});
// podsumowanie ostatniego pobrania z rynku wtórnego: ile ogłoszeń, ile nowych, ile już znanych, ile odpadło i dlaczego
const rsHtml=()=>{const r=D.runStats;if(!r||!r.total)return '';const od=r.odrz.reduce((a,b)=>a+b[1],0);
 const kn=r.znane.map(z=>`<li><a href="${uu(z.url)}" target="_blank">${esc(z.adr)}</a> · ${z.area?z.area.toFixed(0)+' m² · ':''}${z.price?fmt(z.price)+' zł · ':''}<span class="mut">znane od ${fmtD(z.od)}</span></li>`).join('');
 return `<details class="rs"><summary><b>Pobranie ${fmtD(r.day)}:</b> ogłoszenia z rynku wtórnego: ${r.total}, nowe: <b>${r.nowe}</b> (w limicie ${W.filter(x=>x.first_seen===r.day&&x.in_limit).length}), już znane: ${r.znane.length}, odpadło: ${od}</summary>
 <div class="mut" style="margin:4px 0 0 14px">Odpadło: ${r.odrz.map(([w,n])=>`${esc(w)} – ${n}`).join(' · ')||'nic'}</div>
 ${kn?`<div style="margin:4px 0 0 14px"><span class="mut">Już znane (liczone od pierwszego pojawienia się, więc nie są „nowe”):</span><ul>${kn}</ul></div>`:''}</details>`};
function renderNews(){const nw=watched().filter(isNew),ch=watched().filter(isCheaper),box=$('news');
 const lv=LS.get('lastVisit',null);const all=nw.concat(ch);
 if(!all.length){const rs=rsHtml();box.hidden=!NEWONLY&&!rs;box.innerHTML=(NEWONLY||rs?'<b>Nie ma nic nowego od Twojej ostatniej wizyty.</b> ':'')+rs+(NEWONLY?'<button id="nwOnly" class="on">Pokaż wszystko</button>':'');const b=$('nwOnly');if(b)b.onclick=()=>{NEWONLY=false;renderAll()};return}
 box.hidden=false;const lim=all.filter(x=>x.in_limit).sort((a,b)=>b.score-a.score);
 // ta sama karta co w pozostałych zakładkach; przy TANIEJ – o ile spadła cena
 const li=x=>oferta(x,'P',{extra:isCheaper(x)?` <span class="down">było ${fmt(kw(x,SEEN[x.id]))} ${kwJ(x)}, ${pct(x.price/SEEN[x.id]-1)}</span>${min30Html(x)}`:''});
 const DN=['niedziela','poniedziałek','wtorek','środa','czwartek','piątek','sobota'];
 const dl=d=>{const t=D.today,y=new Date(Date.parse(t+'T12:00:00Z')-864e5).toISOString().slice(0,10);return (d===t?'dziś, ':d===y?'wczoraj, ':'')+DN[new Date(d+'T12:00:00Z').getUTCDay()]+' '+fmtD(d)};
 const G={};lim.forEach(x=>{const k=isNew(x)?'n'+(x.first_seen||''):'c';(G[k]=G[k]||[]).push(x)});
 const keys=Object.keys(G).sort((a,b)=>a==='c'?1:b==='c'?-1:b.localeCompare(a));
 const PER=8;let hidden=0;
 const sec=k=>{const arr=G[k],show=NEWALL?arr:arr.slice(0,PER);hidden+=arr.length-show.length;
  return `<div class="nwday"><h4>${k==='c'?'Taniej niż przy Twojej ostatniej wizycie':k.slice(1)===D.today?'Nowe dziś':'Dodane '+dl(k.slice(1))+' – jeszcze nieprzejrzane'} <span class="mut">${arr.length}</span> <button class="nwDay" data-k="${k}" title="Oznacz te oferty jako przejrzane">Przejrzane</button></h4><div class="oflist">${show.map(li).join('')}</div>${arr.length>show.length?`<p class="mut" style="margin:4px 0">+ ${arr.length-show.length} więcej</p>`:''}</div>`};
 const body=keys.map(sec).join('');
 const dzis=lim.some(x=>isNew(x)&&x.first_seen===D.today),poza=all.length-lim.length;
 box.innerHTML=`<h3>${lim.length} do przejrzenia</h3><p class="mut" style="margin:0 0 6px">Oferty w limicie, jeszcze nieprzejrzane${lim.some(isCheaper)?` (nowe: ${lim.filter(isNew).length}, taniej: ${lim.filter(isCheaper).length})`:''}. `+
  `${dzis?'':'<b>Dziś nie doszło nic nowego w limicie</b> – poniżej starsze, nieprzejrzane. '}${poza?`Poza limitem: ${poza} (widać je w zakładkach). `:''}${lv?'Ostatnia wizyta '+fmtD(lv)+'.':''}</p>`+
  rsHtml()+(lim.length?body+(hidden||NEWALL?`<p><a href="#" id="nwMore">${NEWALL?'zwiń':`pokaż wszystkie (jeszcze ${hidden})`}</a></p>`:''):'<p class="mut">Żadna nie mieści się w limicie.</p>')+
  `<div class="nwfoot"><button id="nwSeen">${I('check')}Wszystkie przejrzane</button><button id="nwOnly" class="${NEWONLY?'on':''}">${NEWONLY?'Pokaż wszystko':'Tylko nowe w zakładkach'}</button><button id="nwDisAll">${I('thumb-down')}Wszystkie nowe – nie dla nas</button>
  <span class="mut">Oferty zostają tu, dopóki nie oznaczysz ich jako przejrzane.</span></div>`;
 $('nwOnly').onclick=()=>{NEWONLY=!NEWONLY;renderAll()};
 const mo=$('nwMore');if(mo)mo.onclick=e=>{e.preventDefault();NEWALL=!NEWALL;renderNews()};
 box.querySelectorAll('.nwDay').forEach(b=>b.onclick=()=>{zCofnij('Oznaczono jako przejrzane: '+G[b.dataset.k].length,()=>markSeen(G[b.dataset.k].map(x=>x.id)));renderAll()});
 $('nwSeen').onclick=()=>{zCofnij('Oznaczono jako przejrzane: '+all.length,()=>{markSeen(all.map(x=>x.id));LS.set('lastVisit',D.today)});NEWONLY=false;renderAll()}
 $('nwDisAll').onclick=async()=>{const why=await pytajPowod(`Wszystkie nowe (${all.length}) – nie dla nas?`);if(why===null)return;
  zCofnij('Nie dla nas: '+all.length,()=>{all.forEach(x=>{if(!DIS[x.id])DIS[x.id]={date:D.today,why}});LS.set('dislike',DIS);markSeen(all.map(x=>x.id));LS.set('lastVisit',D.today)});NEWONLY=false;renderAll()}}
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
function applyWn(){W.forEach(x=>{if(x.score0===undefined){x.score0=x.score;x.koszt0=x.koszt;x.parts0=x.parts;x.in_limit0=x.in_limit}
 x.score=x.score0;x.koszt=x.koszt0;x.parts=x.parts0;x.in_limit=x.in_limit0;
 const pa=paOf(x);if(pa&&pa.v==='ok'&&x.score!=null){x.score=Math.min(100,x.score+(x.parter_kara||0));if(x.in_limit_parter_ok!=null)x.in_limit=x.in_limit_parter_ok}
 const sb=x.score;const w=WN[x.id];if(!w||x.score==null)return;
 if(w.v==='ladne'){x.score=Math.min(100,x.score+WNC.ladne_pkt);x.parts=Object.assign({},x.parts0,{wnetrze:WNC.ladne_pkt})}
 if(w.v==='remont'&&x.koszt0&&x.area){const r=Math.round(x.area*WNC.remont_zl_m2),t0=x.koszt0.total,t1=t0+r,lim=x.cena_max||800000,KP=WNC.kwota_pelne;
  const kw=t=>t<=KP?20:lim>KP?Math.max(0,20*(lim-t)/(lim-KP)):0;const d=Math.round(kw(t0)-kw(t1));
  let sc=x.score-d;if(t1>lim*1.05)sc=Math.min(sc,35);else if(t1>lim)sc=Math.min(sc,50);
  x.score=Math.max(0,sc);x.koszt=Object.assign({},x.koszt0,{remont:r,total:t1});x.parts=Object.assign({},x.parts0,{wnetrze:x.score-sb})}})}
applyWn();recalc();
document.addEventListener('click',e=>{const b=e.target.closest('[data-pa]');if(!b)return;const id=b.dataset.pa,v=b.dataset.pv;
 const ust=()=>{if(PA[id]&&PA[id].v===v)delete PA[id];else PA[id]={v,date:D.today};LS.set('parter',PA)};
 zCofnij(PA[id]&&PA[id].v===v?'Zdjęto decyzję o parterze':v==='nie'?'Ukryto ofertę (parter)':'Oznaczono: parter OK',ust);
 applyWn();recalc();if(v==='nie'&&PA[id])closeDet();renderAll()});
document.addEventListener('click',e=>{const b=e.target.closest('[data-wn]');if(!b)return;const id=b.dataset.wn,cur=WN[id]?WN[id].v:null;
 const nx=WNO[(WNO.indexOf(cur)+1)%WNO.length];zCofnij('Wnętrze: '+(nx?WNT[nx]:'bez oceny'),()=>{if(nx)WN[id]={v:nx,date:D.today};else delete WN[id];LS.set('wnetrze',WN)});
 applyWn();recalc();renderAll()});
const disOf=x=>x&&(DIS[x.id]||(x.investment&&DIS['inv:'+x.investment])||(x.name&&x.available!=null&&DIS['inv:'+x.name])||(x.same_as&&DIS[x.same_as.id]))||null;
const disBtn=(id,x)=>{const d=DIS[id],inh=!d&&disOf(x);return `<button class="ib dis ${d||inh?'on':''}" data-dis="${esc(id)}" title="${d?'Nie podoba mi się'+(d.why?': '+esc(d.why):'')+' – kliknij, żeby cofnąć':inh?'Nie podoba mi się cała inwestycja'+(inh.why?': '+esc(inh.why):''):'Nie podoba mi się – przesuń na koniec listy'}">${I('thumb-down')}</button>${(d||inh)&&(d||inh).why?`<div class="why">${esc((d||inh).why)}</div>`:''}`};
const favBtn=x=>newBadge(x)+`<button class="ib ${FAV[x.id]?'on':''}" data-fav="${x.id}" title="Moja lista">${I('bookmark')}</button>`+(x.id?disBtn(x.id,x):'')+wnBtn(x);
document.addEventListener('click',async e=>{const b=e.target.closest('[data-dis]');if(!b)return;const id=b.dataset.dis;
 if(DIS[id])zCofnij('Zdjęto oznaczenie „nie dla nas”',()=>{delete DIS[id];LS.set('dislike',DIS)});else{const why=await pytajPowod('Co Wam się nie podoba?');if(why===null)return;
  zCofnij('Oznaczono: nie dla nas',()=>{DIS[id]={date:D.today,why};LS.set('dislike',DIS);if(!id.startsWith('inv:'))markSeen([id])})}
 renderAll()});
// wiersze z 👎 – wyszarzone (po każdym renderowaniu tabel)
const markDis=()=>document.querySelectorAll('tbody tr').forEach(tr=>{const b=tr.querySelector('.ib.dis.on');tr.classList.toggle('disl',!!b);tr.classList.toggle('isnew',!!tr.querySelector('.newb'))});
let _mdT=null;new MutationObserver(()=>{clearTimeout(_mdT);_mdT=setTimeout(markDis,0)}).observe(document.body,{childList:true,subtree:true});
document.addEventListener('click',e=>{const b=e.target.closest('[data-fav]');if(!b)return;const id=b.dataset.fav,x=ALL().find(y=>y.id===id);
 zCofnij(FAV[id]?'Usunięto z Mojej listy':'Dodano do Mojej listy',()=>{if(FAV[id])delete FAV[id];else FAV[id]={added:D.today,price:x?x.price:null,note:''};LS.set('fav',FAV)});renderAll()});
// inwestycje: ulubione (favInv) i notatki (invNote) – osobno, żeby notatka została po zdjęciu gwiazdki
let FAVI=LS.get('favInv',{}), INOTE=LS.get('invNote',{});
const favInvBtn=n=>`<button class="ib ${FAVI[n]?'on':''}" data-favinv="${esc(n)}" title="Moja lista">${I('bookmark')}</button>`;
const invNoteBox=n=>`<textarea class="note" data-invnote="${esc(n)}" rows="2" placeholder="np. dzwoniłem, promocja do…">${esc(INOTE[n]||'')}</textarea>`;
document.addEventListener('click',e=>{const b=e.target.closest('[data-favinv]');if(!b)return;const n=b.dataset.favinv;
 zCofnij(FAVI[n]?'Usunięto z Mojej listy':'Dodano do Mojej listy',()=>{if(FAVI[n])delete FAVI[n];else FAVI[n]={added:D.today};LS.set('favInv',FAVI)});renderAll()});
document.addEventListener('input',e=>{const t=e.target.closest('textarea[data-invnote]');if(!t)return;const n=t.dataset.invnote;
 if(t.value)INOTE[n]=t.value;else delete INOTE[n];LS.set('invNote',INOTE);
 document.querySelectorAll('textarea[data-invnote]').forEach(o=>{if(o!==t&&o.dataset.invnote===n)o.value=t.value})});

// ---------- nagłówek
const C=D.crit,CI=D.critInw||C,WC=D.wtCfg||{};
$('meta').innerHTML=`${fmtD(D.today)}${D.lastRun?', pobrano '+esc(D.lastRun.slice(11,16)):''}<span class="dsk"> · śledzone: ${devRows.length} od deweloperów, ${inwRows.length} apartamentów, ${wtAct.length} z rynku wtórnego</span>`;
$('critText').innerHTML=`<b>Mieszkania:</b> od ${C.metraz_min} m², od ${C.pietro_min}. piętra, do ${fmt(C.limit_zl_m2)} zł/m² i ${fmt(C.cena_max)} zł; śledzone też do ${fmt(C.obserwuj_do_zl_m2)} zł/m² i ${fmt(C.obserwuj_do_ceny)} zł (wyszarzone). `+
 `<b>Apartamenty inwestycyjne:</b> od ${CI.metraz_min} m², do ${fmt(CI.limit_zl_m2)} zł/m² i ${fmt(CI.cena_max)} zł ${CI.limit_netto?'netto':'brutto'}. `+
 (WC.cena_max?`<b>Rynek wtórny:</b> do ${fmt(WC.cena_max)} zł i ${fmt(WC.limit_zl_m2)} zł/m²${WC.wyjatek_zl_m2?` (Dolny Taras: do ${fmt(WC.wyjatek_zl_m2.limit_zl_m2)} zł/m² od ${WC.wyjatek_zl_m2.pietro_min}. piętra, gdy koszt całkowity do ${fmt(WC.wyjatek_zl_m2.koszt_max)} zł)`:''}, od ${WC.metraz_min} m², ${WC.pietro_min>0?'od '+WC.pietro_min+'. piętra':'parter tylko z prywatnością (zwykły parter: −'+((WC.parter||{}).kara_pkt??15)+' pkt i poza limitem, do Waszej decyzji „Parter OK / nie”)'}, budynki od ${WC.rok_min} r., min. 2 pokoje. `:'')+
 `<b>Mediany transakcji</b> w dzielnicach: deweloperuch.pl (RCN), II kw. 2026; Gdańsk ${fmt(GD)} zł/m².`;

// ---------- panel „od wczoraj”
// „Od wczoraj”: tylko to, czego nie ma w nowościach (zmiany cen, obniżki, nowe oceny Claude, zniknięcia) – zwinięte
function renderToday(){const y=new Date(Date.parse(D.today+'T12:00:00Z')-864e5).toISOString().slice(0,10),since=d=>d&&d>=y;
 const sec=(t,arr)=>arr.length?`<h4 style="margin:10px 0 4px">${t} <span class="mut">(${arr.length})</span></h4><div class="k-list">${arr.slice(0,10).join('')}</div>${arr.length>10?`<p class="mut">i ${arr.length-10} więcej…</p>`:''}`:'';
 const zm=(x,a,b)=>` <span class="${b<a?'down':'up'}">${fmt(kw(x,a))} → ${fmt(kw(x,b))} (${pct(b/a-1)})</span>${b<a?min30Html(x):''}`;
 const pChg=P.filter(r=>r.last&&since(r.last.d)&&zmiana(r.last.prev,r.last.p)).map(r=>oferta(r,'K',{extra:zm(r,r.last.prev,r.last.p)}));
 const wDrop=W.filter(x=>x.active&&x.drop&&since(x.drop.date)&&spadek(x.drop.prev,x.drop.now)).map(x=>oferta(x,'K',{extra:zm(x,x.drop.prev,x.drop.now)}));
 const rev=W.filter(x=>x.active&&x.review&&since(x.review.date)&&!isNew(x)).sort((a,b)=>(b.score??0)-(a.score??0)).map(x=>oferta(x,'K',{extra:VD(x.review.verdict)?'':` <span class="sub">Claude: ${esc(x.review.verdict||'')}</span>`}));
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
 const ch7=devRows.filter(r=>r.last&&ago(r.last.d,7)&&zmiana(r.last.prev,r.last.p)), cp=pl.slice().sort((a,b)=>a.price-b.price)[0];
 $('kpi-dev').innerHTML=kpi('Mieszkań w limicie',`${pl.length} z ${devRows.length}`,`w ${new Set(pl.map(r=>r.investment)).size} inwestycjach; reszta śledzona (wyszarzona)`)+
  kpi('Najtańsze w limicie',cp?fmt(cp.price)+' zł':'–',cp?`${esc(cp.investment)}, ${cp.size.toFixed(0)} m², ${cp.rooms??'?'} pok.`:'')+
  kpi('Mediana zł/m² (w limicie)',fmt(median(pl.map(r=>r.ppm))),`transakcje w Gdańsku: ${fmt(GD)} zł/m²`)+
  kpi('Zmiany cen (7 dni)',`${ch7.filter(r=>r.last.p<r.last.prev).length} ↓ · ${ch7.filter(r=>r.last.p>r.last.prev).length} ↑`,'obniżki · podwyżki');
 const ci=il.slice().sort((a,b)=>a.netto-b.netto)[0];
 $('kpi-inw').innerHTML=kpi('Apartamentów w limicie',`${il.length} z ${inwRows.length}`,'limit liczony od ceny netto')+
  kpi('Najtańszy (netto)',ci?fmt(ci.netto)+' zł':'–',ci?`${esc(ci.investment)}, ${ci.size.toFixed(0)} m²`:'')+
  kpi('Mediana netto zł/m²',fmt(median(il.map(r=>r.ppmn))),'w limicie');
 const n7=wtAct.filter(x=>ago(x.first_seen,7)&&x.first_seen!==D.wtFirst&&x.in_limit), d7=wtAct.filter(x=>x.drop&&ago(x.drop.date,7)&&spadek(x.drop.prev,x.drop.now));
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
const ZYC={'sypialnia':'var(--up)','spokojnie':'var(--warn)','żywo':'var(--ink2)','tętniąco':'var(--down)'};
const zycieTxt=z=>z?`<span style="color:${ZYC[z.kat]};font-weight:600" title="życie okolicy (OpenStreetMap, 1 km): indeks ${z.ind}; ${z.lokale} lokali, ${z.sklepy} sklepów${z.park?', park do 500 m':''}">okolica: ${z.kat}</span> <span class="mut">${z.lokale} lok.${z.park?' · park':''}</span>`:'';
const dojazd0=x=>([zycieTxt(x.zycie),x.tram&&x.tram[0]<2000?`tramwaj ${esc(x.tram[1])} ${walkTxt(x.tram)}`:'',x.kolej&&x.kolej[0]<2000?`kolej ${esc(x.kolej[1].replace('Gdańsk ',''))} ${walkTxt(x.kolej)}`:'',x.budowa&&x.budowa[0]<1600?`tramwaj w budowie ${esc(x.budowa[1])} ${walkTxt(x.budowa)}`:'',x.pkm&&x.pkm[0]<1600?`${esc(x.pkm[1].replace(' (planowana)',''))} ${walkTxt(x.pkm)} (plan.)`:''].filter(Boolean).join('<br>')||'<span class="mut">daleko</span>');
const STREFA={A:'strefa A – Dolny Taras',B:'strefa B – blisko tramwaju/SKM',C:'strefa C – peryferia / tylko PKM'};
const dojazd=x=>(x.strefa?`<span class="chip${x.strefa==='A'?' at':x.strefa==='C'?' warn':''}" title="budżet i premia zależą od strefy (config.json → strefy)">${STREFA[x.strefa]}</span><br>`:'')+dojazd0(x);
const sortState={};
function sorter(tbId,def,defDir,render){sortState[tbId]={k:def,d:defDir};document.querySelectorAll(`#${tbId}`).forEach(tb=>tb.closest('table').querySelectorAll('th[data-s]').forEach(th=>th.onclick=()=>{const s=sortState[tbId],k=th.dataset.s;s.d=s.k===k?-s.d:(['title','name','investment','district','lastchg','first_seen','oddanie','since'].includes(k)?1:-1);s.k=k;render()}))}
// „nie podoba mi się” zawsze na końcu listy, niezależnie od sortowania
const doSort=(a,tbId)=>{const {k,d}=sortState[tbId];if(NEWONLY&&tbId!=='tb-invs')a=a.filter(x=>isNew(x)||isCheaper(x));return a.sort((x,y)=>{const dx=disOf(x)?1:0,dy=disOf(y)?1:0;if(dx!==dy)return dx-dy;const p=x[k],q=y[k];if(p==null)return 1;if(q==null)return -1;return(typeof p==='string'?p.localeCompare(q,'pl'):p-q)*d})};
const rataCell=x=>`<td class="n" title="${kosztTip(x.koszt)}">${x.rata!=null?fmt(x.rata):'–'}</td>`;

// ---------- jedna karta na inwestycję: zostaje pierwszy lokal wg sortowania, reszta pod „i N innych lokali”
let GRB=null;   // „Wszystkie oferty”: pokazana cała ta inwestycja
function grupuj(v,wl){const n={},ile={};if(!wl)return [v,()=>undefined];v.forEach(x=>{if(x.kind==='p')ile[x.investment]=(ile[x.investment]||0)+1});
 const o=v.filter(x=>x.kind!=='p'||!n[x.investment]&&(n[x.investment]=1));
 return [o,x=>x.kind==='p'&&ile[x.investment]>1?{extra:`<button type="button" class="lnk" data-grp="${esc(x.investment)}">i ${ile[x.investment]-1} ${ile[x.investment]===2?'inny lokal':'innych lokali'} w tej inwestycji</button>`}:undefined]}
document.addEventListener('click',e=>{const b=e.target.closest('[data-grp]');if(!b)return;const n=b.dataset.grp;
 if(b.closest('#tb-dev')){$('dInv').value=n;PAGE.dev=40;renderDev()}else{GRB=n;PAGE.best=40;renderBest()}
 const f=document.querySelector('.view:not([hidden]) .flt');if(f)f.scrollIntoView({block:'center'})});
const ofert=n=>n===1?'1 oferta':(n%10>=2&&n%10<=4&&(n%100<12||n%100>14)?n+' oferty':n+' ofert');

// ---------- wszystkie oferty
function renderBest(){const ry=$('bRyn').value,pk=$('bPok').value,inw=$('bInw').checked;
 const lim=$('bLim').checked,dj=+$('bDj').value||0,q=$('bQ').value;
 let v=P.filter(r=>(inw||!isInw(r))).concat(W.filter(x=>x.active&&!ukryte(x)));
 v=v.filter(x=>(!lim||x.in_limit)&&(!dj||Math.min(x.dist,x.pkm?x.pkm[0]:1e9)<=dj)&&qHit(x,(x.title||'')+' '+(x.street||'')+' '+(x.district||'')+' '+(x.investment||''),q));
 const bm=+$('bMin').value;$('bMinV').textContent=bm;
 const ad=$('bAdd').value;v=v.filter(x=>addOk(x,ad)&&(x.score??0)>=bm&&(!ry||x.kind===ry)&&(!pk||(pk==='2'?x.rooms===2:(x.rooms||0)>=3)));
 const st=$('bStr').value;v=v.filter(x=>(!st||x.strefa===st)&&(!GRB||x.kind==='p'&&x.investment===GRB));
 $('bInv').hidden=!GRB;$('bInv').textContent=GRB?GRB+' ✕':'';
 v=doSort(v,'tb-best');const [g,o]=grupuj(v,$('bGr').checked&&!GRB);$('bCount').textContent=ofert(v.length)+(g.length<v.length?`, ${g.length} na liście`:'');ofList($('tb-best'),g,'P','best',o);filtryStan()}

// ---------- deweloperzy / apartamenty
// wyszukiwanie bez wielkości liter i polskich znaków: „kolodzieja” znajdzie „Kołodzieja”
const nq=t=>String(t||'').toLowerCase().replace(/ł/g,'l').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
// wyszukiwarka: tekst w tytule/ulicy/dzielnicy albo numer / wklejony link ogłoszenia (pasuje do każdej kopii, też po zmianie tytułu)
const qHit=(x,hay,raw)=>{raw=String(raw||'').trim();if(!raw)return true;const urls=(x.sources||[]).map(s=>s.url||'').join(' ');
 const num=(raw.match(/ogl(\d{5,})/i)||raw.match(/-(ID[0-9A-Za-z]{4,})/)||raw.match(/^(\d{6,})$/)||[])[1];
 return num?urls.includes(num):nq(hay+' '+urls).includes(nq(raw))};
function renderDev(){const st=$('dStr').value,q=nq($('dQ').value),inv=$('dInv').value,pk=$('dPok').value,lim=$('dLim').checked,gym=$('dGym').checked;
 let v=devRows.filter(r=>(!lim||r.in_limit)&&(!st||r.strefa===st)&&(!gym||r.gym)&&(!inv||r.investment===inv)&&(!pk||String(r.rooms)===pk)&&(!q||nq(r.investment+' '+r.name).includes(q)));
 v=doSort(v,'tb-dev');const [g,o]=grupuj(v,$('dGr').checked&&!inv);$('dCount').textContent=ofert(v.length)+(g.length<v.length?`, ${g.length} na liście`:'');ofList($('tb-dev'),g,'P','dev',o);filtryStan()}
function renderInw(){const inv=$('aInv').value,lim=$('aLim').checked;
 let v=inwRows.filter(r=>(!lim||r.in_limit)&&(!inv||r.investment===inv));v=doSort(v,'tb-inw');$('aCount').textContent=v.length+' lokali';ofList($('tb-inw'),v,'P','inw')}
function fillSel(id,vals){vals.forEach(i=>{const o=document.createElement('option');o.value=o.textContent=i;$(id).appendChild(o)})}
fillSel('dInv',[...new Set(devRows.map(r=>r.investment))].sort((a,b)=>a.localeCompare(b,'pl')));
fillSel('aInv',[...new Set(inwRows.map(r=>r.investment))].sort((a,b)=>a.localeCompare(b,'pl')));
// zmiany i zniknięte (deweloperzy + apartamenty)
(function(){const ev=[];P.forEach(r=>{const h=r.history;for(let i=1;i<h.length;i++)if(zmiana(h[i-1][1],h[i][1])&&ago(h[i][0],30))ev.push({r,d:h[i][0],p:h[i][1],prev:h[i-1][1]})});
 ev.sort((a,b)=>b.d.localeCompare(a.d));
 $('dChanges').innerHTML=ev.slice(0,80).map(e=>`<li><span class="mut">${e.d}</span> · <a href="${uu(e.r.url)}" target="_blank">${esc(e.r.title)}</a> · ${e.r.size.toFixed(1)} m² · ${fmt(e.prev)} → <b>${fmt(e.p)} zł</b> <span class="${e.p<e.prev?'down':'up'}">${pct(e.p/e.prev-1)}</span></li>`).join('')||'<li class="mut">Brak zmian.</li>';
 const g=D.flats.filter(r=>!r.active&&r.gone_date&&ago(r.gone_date,90)).sort((a,b)=>b.gone_date.localeCompare(a.gone_date));
 $('dGone').innerHTML=g.map(r=>`<li><span class="mut">${r.gone_date}</span> · ${esc(r.investment)} – ${esc(r.name)} · ${r.size.toFixed(1)} m² · ostatnio ${fmt(r.price)} zł</li>`).join('')||'<li class="mut">Nic.</li>'})();

// ---------- promocje: obniżki z historii cen (liczone tu) i akcje deweloperów z config.json
const OBN_DNI=60, OBN_MIN=-0.01;
// obniżka, jeśli to ostatnia zmiana ceny; wcz – najniższa cena sprzed podwyżki, która poprzedziła obniżkę
function obnizka(h){const u=(h||[]).filter((x,i)=>!i||x[1]!==h[i-1][1]),n=u.length;if(n<2)return null;
 const [d,now]=u[n-1],prev=u[n-2][1],pr=now/prev-1;if(pr>OBN_MIN||!ago(d,OBN_DNI))return null;
 const wcz=u.slice(0,-2).filter(x=>x[1]<prev).sort((a,b)=>a[1]-b[1])[0];return {d,now,prev,pr,wcz:wcz||null}}
P.concat(W).forEach(x=>{x.obn=obnizka(x.history);x.obnP=x.obn?x.obn.pr:null;x.obnD=x.obn?x.obn.d:null});
const obnHtml=x=>{const o=x.obn;return `<s>${fmt(kw(x,o.prev))}</s> → <b>${fmt(kw(x,o.now))} ${kwJ(x)}</b> <span class="down">${pct(o.pr)}</span> <span class="mut">od ${fmtD(o.d)}</span>`+
 (o.wcz?`<br><span class="up">${o.now>=o.wcz[1]?'wcześniej było taniej lub tak samo':'wcześniej cena wzrosła'}: ${fmt(kw(x,o.wcz[1]))} ${kwJ(x)} (${fmtD(o.wcz[0])})</span>`:'')+min30Html(x)};
const AKCJE=((D.promocje||{}).lista||[]).filter(a=>!a.do||a.do>=D.today).sort((a,b)=>(a.do||'9').localeCompare(b.do||'9'));
$('pAkc').textContent=AKCJE.length?`Akcje deweloperów (${AKCJE.length}) są niżej ↓`:'';
function renderPromo(){const ry=$('pRyn').value,lim=$('pLim').checked;
 let v=devRows.concat(wtAct.filter(x=>!ukryte(x))).filter(x=>x.obn&&(!ry||x.kind===ry)&&(!lim||x.in_limit));
 v=doSort(v,'tb-promo');$('pCount').textContent=ofert(v.length);ofList($('tb-promo'),v,'P','promo',x=>({extra:obnHtml(x)}));
 $('akcje').innerHTML=AKCJE.map(a=>{const i=(D.invs||[]).find(i=>i.name===a.sledzona);
  return `<div class="card" style="margin-bottom:8px"><b>${esc(a.inwestycja)}</b> <span class="mut">${a.do?'do '+fmtD(a.do):'do odwołania'}</span><div>${esc(a.opis)}</div>${a.uwaga?`<div class="mut">${esc(a.uwaga)}</div>`:''}<div><a href="${uu(a.url)}" target="_blank" rel="noopener">strona promocji</a>${i?` · <a href="#" data-akc="${esc(i.name)}" data-typ="${i.typ}">pokaż mieszkania</a>`:''}</div></div>`}).join('')||'<p class="mut">Brak trwających akcji.</p>';
 $('akcje').querySelectorAll('[data-akc]').forEach(a=>a.onclick=e=>{e.preventDefault();pokazInw(a.dataset.akc,a.dataset.typ==='inwestycyjny')})}

// ---------- inwestycje
const chg30={};P.forEach(r=>{const h=r.history;for(let i=1;i<h.length;i++)if(zmiana(h[i-1][1],h[i][1])&&ago(h[i][0],30))chg30[r.investment]=(chg30[r.investment]||0)+1});
const IVL=(D.invs||[]).map(v=>Object.assign(v,{soldpct:v.total?1-(v.available+v.reserved)/v.total:null,chg30:chg30[v.name]||0,
 best:(best(P.filter(r=>r.investment===v.name&&r.in_limit))||{}).score??null,oddanie:((D.info||{})[v.name]||{}).oddanie||''}));
const ZAP=D.zapowiedzi||[];
$('zapow').innerHTML=ZAP.length?`<div class="card" style="margin-bottom:12px"><b>Czekamy na start sprzedaży</b>${ZAP.map(z=>`<div style="margin-top:6px"><a href="${uu(z.url)}" target="_blank" rel="noopener">${esc(z.name)}</a> <span class="mut">${esc(z.opis)}</span> – ${z.status==='zmiana'?`<b class="err">strona zmieniła się ${fmtD(z.od)}, sprzedaż mogła ruszyć – sprawdź</b>`:z.status?'jeszcze nie w sprzedaży':'jeszcze nie sprawdzono'}${z.sprawdzono?` <span class="mut">(sprawdzono ${fmtD(z.sprawdzono)})</span>`:''}</div>`).join('')}</div>`:'';
function renderInvs(){IVL.forEach(i=>i.fav=FAVI[i.name]?1:0);const ty=$('iTyp').value;LS.set('invTyp',ty);
 const v=doSort(IVL.filter(i=>!ty||(ty==='i')===(i.typ==='inwestycyjny')),'tb-invs');$('iCount').textContent=v.length+' inwestycji';
 $('tb-invs').innerHTML=v.map(i=>{const host=i.dev_url?new URL(i.dev_url).hostname.replace(/^www\./,''):'';
  const sold=i.soldpct==null?'<span class="mut">?</span>':`<span class="prog"><i style="width:${Math.max(0,Math.min(100,i.soldpct*100)).toFixed(0)}%"></i></span>${Math.round(i.soldpct*100)}%`;
  return `<tr><td class="akc">${favInvBtn(i.name)}${disBtn('inv:'+i.name,i)}</td><td class="inv"><a href="#" data-inv="${esc(i.name)}" data-typ="${i.typ}">${esc(i.name)}</a>${i.typ==='inwestycyjny'?' <span class="chip inw">inwestycyjny</span>':''}<div class="am">${i.gym?'<span class="chip gym">siłownia</span> ':''}<span class="mut">${esc(i.amenities||'bez szczególnych udogodnień')}</span></div></td>
  <td class="n" data-l="Dostępne"><b>${i.available}</b> / ${i.total??'?'}</td><td data-l="Sprzedane">${sold}</td><td class="n" data-l="Rezerwacje">${i.reserved||'–'}</td><td class="n" data-l="W kryteriach">${i.in_limit||'–'}</td><td class="n" data-l="Najlepsza ocena">${i.best!=null?scBadge({score:i.best}):'–'}</td>
  <td class="n" data-l="Najtańsze">${i.min_price?fmt(i.min_price)+' zł':'–'}</td><td class="n" data-l="Od zł/m²">${fmt(i.min_ppm)}${i.min_ppm_net?`<span class="net">netto ${fmt(i.min_ppm_net)}</span>`:''}</td><td data-l="Oddanie">${(i.oddanie||'').slice(0,7)||'–'}</td>
  <td class="n" data-l="Zmiany cen">${i.chg30||'–'}</td><td class="cala" data-l="Deweloper">${i.dev_url?`<a href="${uu(i.dev_url)}" target="_blank">${host}</a>`:'–'}</td><td class="cala">${invNoteBox(i.name)}</td></tr>`}).join('');
 document.querySelectorAll('#tb-invs a[data-inv]').forEach(a=>a.onclick=e=>{e.preventDefault();const inw=a.dataset.typ==='inwestycyjny';
  pokazInw(a.dataset.inv,inw)})}
// lokale jednej inwestycji: pozostałe filtry wyczyszczone, żeby lista nie była pusta
function pokazInw(n,inw){if(inw){$('aInv').value=n;$('aLim').checked=false;PAGE.inw=40;renderInw()}else{['dQ','dStr','dPok'].forEach(i=>$(i).value='');$('dGym').checked=false;$('dInv').value=n;$('dLim').checked=false;PAGE.dev=40;renderDev()}przejdz(inw?'inw':'dev')}

// ---------- rynek wtórny
fillSel('wDist',[...new Set(wtAct.map(v=>v.district).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'pl')));
function renderWt(){const st=$('wStr').value,q=$('wQ').value,dd=$('wDist').value,mn=+$('wMin').value,_w=($('wMinV').textContent=mn),dj=+$('wDj').value||0,lim=$('wLim').checked,ad=$('wAdd').value,hid=$('wHid').checked,gym=$('wGym').checked,tar=$('wTar').checked,par=$('wPar').checked;
 let v=wtAct.filter(x=>x.score>=mn&&(!st||x.strefa===st)&&(!gym||x.atuty.some(a=>a.t.includes('siłownia na'))) &&(!tar||x.atuty.some(a=>a.p&&a.t.startsWith('☀')))&&(!lim||x.in_limit)&&addOk(x,ad)&&(!dd||x.district===dd)&&(!dj||x.dist<=dj)&&(!hid||!ukryte(x))&&(!par||paDoSprawdzenia(x))&&qHit(x,(x.title||'')+' '+(x.street||'')+' '+(x.district||''),q));
 v=doSort(v,'tb-wt');if(par)v=v.slice().sort((a,b)=>(b.score??-1)-(a.score??-1));$('wCount').textContent=ofert(v.length);
 ofList($('tb-wt'),v,'P','wt');filtryStan()}
document.addEventListener('click',e=>{const b=e.target.closest('[data-hide]');if(!b)return;e.preventDefault();zCofnij('Ukryto ogłoszenie',()=>{HID[b.dataset.hide]=1;LS.set('wtHidden',HID)});closeDet();renderWt();renderBest()});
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
 $('toast').hidden=true;const before=Object.keys(FAV).length+Object.keys(FAVI).length;
 FAV=merge(FAV,o.fav);FAVI=merge(FAVI,o.favInv);INOTE=merge(INOTE,o.invNote,true);HID=Object.assign(HID,o.wtHidden||{});DIS=merge(DIS,o.dislike);
 LS.set('dislike',DIS);LS.set('fav',FAV);LS.set('favInv',FAVI);LS.set('invNote',INOTE);LS.set('wtHidden',HID);
 alert(`Wczytano kopię z ${(o.zapisano||'').slice(0,10)}. Dodano pozycji: ${Object.keys(FAV).length+Object.keys(FAVI).length-before}.`);renderAll();renderFav()};
function renderFav(){bkInfo();const fi=Object.entries(FAVI).sort((a,b)=>a[1].added.localeCompare(b[1].added));
 $('tb-favinv').innerHTML=fi.length?fi.map(([n,f])=>{const i=IVL.find(v=>v.name===n);
  if(!i)return `<tr><td class="akc">${favInvBtn(n)}</td><td class="cala">${esc(n)} <span class="mut">· już nie śledzona</span></td><td colspan="6"></td><td class="cala">${invNoteBox(n)}</td></tr>`;
  return `<tr><td class="akc">${favInvBtn(n)}</td><td class="inv"><a href="#" data-inv="${esc(n)}" data-typ="${i.typ}">${esc(n)}</a><div class="src">dodane ${f.added}${i.dev_url?` · <a href="${uu(i.dev_url)}" target="_blank">strona dewelopera</a>`:''}</div></td>
  <td class="n" data-l="Dostępne">${i.available}</td><td class="n" data-l="W kryteriach">${i.in_limit||'–'}</td><td class="n" data-l="Najlepsza ocena">${i.best!=null?scBadge({score:i.best}):'–'}</td><td class="n" data-l="Najtańsze">${i.min_price?fmt(i.min_price)+' zł':'–'}</td><td class="n" data-l="Od zł/m²">${fmt(i.min_ppm)}</td><td data-l="Oddanie">${(i.oddanie||'').slice(0,7)||'–'}</td><td class="cala">${invNoteBox(n)}</td></tr>`}).join('')
  :'<tr><td colspan="9" class="mut">Pusto – kliknij ikonę zakładki przy inwestycji w zakładce Inwestycje.</td></tr>';
 document.querySelectorAll('#tb-favinv a[data-inv]').forEach(a=>a.onclick=e=>{e.preventDefault();pokazInw(a.dataset.inv,a.dataset.typ==='inwestycyjny')});
 const items=Object.entries(FAV).map(([id,f])=>({f,x:ALL().find(y=>y.id===id)||D.flats.map(r=>Object.assign({},r,{id:'p:'+r.key,title:r.investment+' – '+r.name,area:r.size,kind:'p',gone:true})).find(y=>y.id===id)||null,id}));
 items.forEach(it=>{const x=it.x;if(x&&!ALL().includes(x))FAVX[it.id]=x;it.chg=x&&it.f.price&&x.price?x.price/it.f.price-1:null;
  it.s={score:x&&x.score,price:x&&x.price,kosztT:x&&x.koszt?x.koszt.total:null,chg:it.chg,dist:x&&x.dist,added:it.f.added}});
 const zm=items.map(it=>({it,z:it.x&&favZmiany(it.x,it.f)})).filter(o=>o.z).sort((a,b)=>b.z.d.localeCompare(a.z.d));
 $('favChgT').innerHTML=`Zmiany cen <span class="mut">(${zm.length})</span>`;
 $('tb-favchg').innerHTML=zm.length?zm.map(({it,z})=>oferta(it.x,'K',{extra:favZmHtml(it.x,it.f,z)})).join('')
  :`<p class="mut">${items.length?'Żadna oferta z listy nie zmieniła ceny od dodania.':'Tu pojawią się zmiany cen ofert z Twojej listy.'}</p>`;
 {const {k,d}=sortState['tb-fav'];items.sort((A,B)=>{if(!A.x)return 1;if(!B.x)return -1;const p=A.s[k],q=B.s[k];if(p==null)return 1;if(q==null)return -1;return(typeof p==='string'?p.localeCompare(q,'pl'):p-q)*d})}
 const el=$('tb-fav'),n=PAGE.fav||40;
 el.innerHTML=items.length?items.slice(0,n).map(({f,x,id,chg})=>x?oferta(x,'P',{fav:f,chg})
   :`<div class="of p over"><div class="ph"><div class="none">oferta już niedostępna</div><button class="fav on" data-fav="${esc(id)}" title="Usuń z Mojej listy">${I('bookmark')}</button></div><div class="tx"><div class="fa">${esc(id)}</div></div></div>`).join('')
   +(items.length>n?`<div class="pager"><button data-page="fav">Pokaż kolejne (${items.length-n})</button></div>`:'')
  :'<p class="mut">Pusto – kliknij ikonę zakładki na zdjęciu oferty.</p>'}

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
   L.marker([lat,lon],{icon:L.divIcon({className:'',html:`<div style="background:${col};color:#fff;font-weight:700;font-size:11px;padding:1px 4px;border-radius:3px;border:1px solid #fff;white-space:nowrap;width:max-content;transform:translate(-50%,-50%)">${lab}${inw?' inw.':''}</div>`,iconSize:null})})
   .bindTooltip(n).bindPopup(`<b>${esc(n)}</b>${inw?' (apartamenty inwestycyjne)':''}<br>${lim.length} z ${a.length} mieszkań w limicie · najtańsze ${fmt(c.price)} zł (${c.size.toFixed(1)} m²)`+
    (b?`<br>najlepsze: <a href="${uu(b.url)}" target="_blank">${esc(b.name)}</a> (ocena ${b.score}, ${b.size.toFixed(1)} m², ${fmt(b.price)} zł)`:'<br><span style="color:#b3412e">brak mieszkań w Twoim limicie</span>')+
    `<br>${dojazd(b||a[0])}`).addTo(LAY)})}
 if($('mWt').checked)wtAct.filter(x=>x.in_limit&&x.lat&&x.score>=mn&&!ukryte(x)&&(!fo||FAV[x.id])).forEach(x=>L.circleMarker([x.lat,x.lon],{radius:7,color:'#fff',weight:1,fillColor:scColor(x.score),fillOpacity:.9}).bindPopup(pop(x),{maxWidth:360,minWidth:260}).addTo(LAY));
 setTimeout(()=>MAP.invalidateSize(),50)}

// ---------- pasek filtrów: na telefonie zwinięty pod „Filtry (N)”, „Wyczyść” przywraca ustawienia domyślne
const FLT=[...document.querySelectorAll('.flt')];
const fltPola=f=>[...f.querySelectorAll('select:not(.sortsel),input:not([type=search])')];
const fltZm=i=>i.type==='checkbox'?i.checked!==i.defaultChecked:i.type==='range'?+i.value>0:i.value!=='';
FLT.forEach(f=>{const q=f.querySelector('input[type=search]');q.insertAdjacentHTML('afterend','<button type="button" class="fbtn" aria-expanded="false">Filtry</button>');
 f.insertAdjacentHTML('beforeend','<button type="button" class="lnk keep" data-czysc hidden>Wyczyść filtry</button>');
 f.querySelector('.fbtn').onclick=e=>{e.currentTarget.setAttribute('aria-expanded',f.classList.toggle('open'))};
 f.querySelector('[data-czysc]').onclick=()=>{fltPola(f).concat(q).forEach(i=>{if(i.type==='checkbox')i.checked=i.defaultChecked;else i.value=i.type==='range'?0:'';if(i.type==='range')LS.set('rng_'+i.id,0)});
  const k=f.dataset.r;if(k==='best')GRB=null;PAGE[k]=40;({best:renderBest,dev:renderDev,wt:renderWt})[k]()}});
function filtryStan(){FLT.forEach(f=>{const n=fltPola(f).filter(fltZm).length+(f.dataset.r==='best'&&GRB?1:0);
 f.querySelector('.fbtn').textContent=n?`Filtry (${n})`:'Filtry';f.querySelector('[data-czysc]').hidden=!n&&!f.querySelector('input[type=search]').value})}
$('bInv').onclick=()=>{GRB=null;PAGE.best=40;renderBest()};

// ---------- zakładki
const TABS=[['new','Nowe'],['promo','Promocje'],['fav','Moja lista'],['best','Wszystkie oferty'],['wt','Rynek wtórny'],['dev','Od deweloperów'],['invs','Inwestycje'],['map','Mapa'],['inw','Apartamenty inwestycyjne']];
$('tabs').innerHTML=TABS.map(([k,t])=>`<button data-v="${k}">${t}</button>`).join('');
function show(v){TABS.forEach(([k])=>{$('view-'+k).hidden=k!==v;const b=$('tabs').querySelector(`[data-v="${k}"]`);b.classList.toggle('on',k===v);if(k===v)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});LS.set('tab',v);if(v==='map')renderMap();if(v==='fav')renderFav();
 $('linked').hidden=true;history.replaceState(null,'','#'+v);const t=$('tabs'),b=t.querySelector('.on');t.scrollLeft=b.offsetLeft-(t.clientWidth-b.offsetWidth)/2;
 // pasek jest przyklejony, więc jego miejsce liczymy od elementu nad nim
 const g=t.previousElementSibling.getBoundingClientRect().bottom+scrollY+8;if(scrollY>g)scrollTo(0,g)}
$('tabs').querySelectorAll('button').forEach(b=>b.onclick=()=>przejdz(b.dataset.v));
sorter('tb-invs','in_limit',-1,renderInvs);
$('iSort').addEventListener('input',()=>{const [k,d]=$('iSort').value.split(':');sortState['tb-invs']={k,d:+d};renderInvs()});
// sortowanie list ofert: lista „Sortuj” (pamiętana w przeglądarce)
const sortSel=(sel,tb,def,key,render)=>{const s=$(sel);s.value=LS.get('sort_'+sel,def);if(!s.value)s.value=def;
 const set=()=>{const [k,d]=s.value.split(':');sortState[tb]={k,d:+d}};set();s.addEventListener('input',()=>{set();LS.set('sort_'+sel,s.value);PAGE[key]=40;render()})};
sortSel('bSort','tb-best','score:-1','best',renderBest);sortSel('dSort','tb-dev','score:-1','dev',renderDev);sortSel('aSort','tb-inw','score:-1','inw',renderInw);
sortSel('pSort','tb-promo','score:-1','promo',renderPromo);
sortSel('wSort','tb-wt','score:-1','wt',renderWt);sortSel('fSort','tb-fav','added:1','fav',renderFav);
// suwaki „od X pkt” – pamiętane w przeglądarce, domyślnie 0 (nic nie jest ukryte)
['bMin','wMin','mMin'].forEach(id=>{$(id).value=LS.get('rng_'+id,0);$(id).addEventListener('input',()=>LS.set('rng_'+id,+$(id).value))});
// zmiana filtra – lista od początku (pierwsze 40)
['bRyn','bStr','bGr','bPok','bInw','bMin','bAdd','bLim','bDj','bQ'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.best=40;renderBest()}));
['dQ','dStr','dGr','dInv','dPok','dLim','dGym'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.dev=40;renderDev()}));
['pRyn','pLim'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.promo=40;renderPromo()}));
['aInv','aLim'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.inw=40;renderInw()}));
$('iTyp').value=LS.get('invTyp','m');$('iTyp').addEventListener('input',renderInvs);
['wQ','wStr','wDist','wMin','wDj','wLim','wAdd','wHid','wGym','wTar','wPar'].forEach(id=>$(id).addEventListener('input',()=>{PAGE.wt=40;renderWt()}));
['mDev','mWt','mMin','mTram','mFav'].forEach(id=>$(id).addEventListener('input',renderMap));
['kWk','kPr','kLa'].forEach(id=>$(id).addEventListener('input',()=>{K={wk:+$('kWk').value||0,pr:+$('kPr').value||0,la:+$('kLa').value||25};LS.set('kredyt',K);recalc();renderAll()}));
function renderRataInfo(){
 $('rataInfo').innerHTML=`<b>Kolumna „Rata”</b> = miesięczna rata kredytu: wkład własny <b>${fmt(K.wk)} zł</b>, oprocentowanie <b>${K.pr.toLocaleString('pl-PL')}%</b>, <b>${K.la} lat</b>, raty równe. `+
  `Kwota kredytu = koszt całkowity − wkład, gdzie koszt całkowity to cena`+
  ` + na rynku wtórnym PCC ${KC.pcc_wtorny_proc??2}% i prowizja biura ${KC.prowizja_biura_proc??2}% (gdy sprzedaje biuro)`+
  ` + wykończenie ${fmt(KC.wykonczenie_zl_m2??1600)} zł/m² przy stanie deweloperskim (wszystkie mieszkania od deweloperów). Apartamenty inwestycyjne: od ceny netto. `+
  `Rozbicie kosztu i raty: kliknij ofertę.`;
}
function renderAll(){renderNews();renderRataInfo();kpis();renderToday();renderPromo();renderBest();renderDev();renderInw();renderInvs();renderWt();if(!$('view-fav').hidden)renderFav();if(!$('view-map').hidden)renderMap();markDis();if(DET)openDet(DET,1)}
renderAll();
// start: link do oferty (#o=…) → panel szczegółów;
{const st0=history.state,hs=decodeURIComponent((location.hash||'').slice(1)),nn=watched().some(x=>(isNew(x)||isCheaper(x))&&x.in_limit);
 const t0=TABS.some(t=>t[0]===hs)?hs:nn?'new':LS.get('tab','best');show(TABS.some(t=>t[0]===t0)?t0:'best');
 if(hs.startsWith('o=')&&ofFind(hs.slice(2))){history.replaceState(st0,'');openDet(hs.slice(2),0,1)}}
// ręczna zmiana końcówki adresu albo Wstecz/Dalej: przełącz zakładkę lub otwórz szczegóły (replaceState tego nie wywołuje)
addEventListener('hashchange',()=>{const hs=decodeURIComponent((location.hash||'').slice(1));
 if(hs.startsWith('o=')){openDet(hs.slice(2),0,1);return}
 if(TABS.some(t=>t[0]===hs)){closeDet();if($('view-'+hs).hidden)show(hs)}});
// ---------- stan źródeł
// kropka w nagłówku: czy wszystkie źródła odpowiedziały (szczegóły w stopce)
$('meta').insertAdjacentHTML('beforeend',` · <a href="#health" class="srcdot ${D.errors.length?'bad':'ok'}" onclick="document.getElementById('health').scrollIntoView();return false">● ${D.errors.length?'problemy<span class="dsk"> ze źródłami</span>: '+D.errors.length:'źródła OK'}</a>`);
ZAP.filter(z=>z.status==='zmiana').forEach(z=>$('meta').insertAdjacentHTML('beforeend',` · <a href="${uu(z.url)}" target="_blank" rel="noopener" class="srcdot bad">● ${esc(z.name)}: sprzedaż mogła ruszyć</a>`));
// teksty zależne od wersji: lokalny plik (localStorage) albo strona z logowaniem (wspólne w Supabase)
if(ONLINE){document.querySelectorAll('.gdzieZapis').forEach(e=>e.textContent='są wspólne dla Was obojga (zapisywane na serwerze)')}
$('health').innerHTML=`<b>Stan źródeł:</b> ostatnie pobranie ${D.lastRun?fmtD(D.lastRun.slice(0,10))+' '+esc(D.lastRun.slice(11,16)):'?'}. `+(D.errors.length?`<span class="err">Problemy (${D.errors.length}):</span><ul>${D.errors.map(e=>`<li class="err">${esc(e)}</li>`).join('')}</ul>`:'wszystkie źródła odpowiedziały poprawnie.')+
 ` Dane: deweloperuch.pl, strony deweloperów, dane.gov.pl, Otodom, trojmiasto.pl, OpenStreetMap; mediany transakcji: RCN przez deweloperuch.pl; ceny transakcyjne przy ofertach: Rejestr Cen Nieruchomości (geoportal.gov.pl), akty do ${mr(RCNDO)||'?'}.`;
</script></body></html>"""


PROG_OBNIZKI = 0.005     # od jakiego spadku ceny (0,5%) strona i mail mówią o obniżce


def write(rows, crit, today, errors, path, investments=None, crit_inw=None, wt=None, wt_cfg=None, extra=None):
    """rows: mieszkania od deweloperów (r["watch"] z monitor.annotate); wt: widok rynku wtórnego; extra: kredyt, mediany, stops, info, lastRun."""
    flats = [{k: v for k, v in dict(r, history=[[d, p] for d, p in r["history"]]).items() if k != "crit"}
             for r in rows if r.get("watch")]
    first_run = min((r["first_seen"] for r in rows), default=today)
    data = dict(today=today, progObn=PROG_OBNIZKI, crit=crit, critInw=crit_inw or crit, errors=errors, flats=flats, firstRun=first_run,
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
const SH=new Set(['fav','favInv','invNote','dislike','wtHidden','wnetrze','parter']), ME=new Set(['seen','lastVisit','kredyt','lastBackup']);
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
 // BASE = to, co ta strona miała przy ostatnim zapisie (bez wpisów drugiej osoby – inaczej kolejny zapis uznałby je za skasowane tutaj);
 // zapisy idą jeden po drugim, żeby zmiana zrobiona w trakcie wysyłania nie zginęła
 let kolej=Promise.resolve();const flush=()=>{clearTimeout(timer);timer=null;return kolej=kolej.then(zapisz,zapisz)};
 async function zapisz(){const ks=Object.keys(pend);ks.forEach(k=>delete pend[k]);
  for(const k of ks){const scope=k[0]==='w'?'wspolne':uid,key=k.slice(2),mine=clone(S[k]);let val=mine;
   if(k[0]==='w'&&mine&&typeof mine==='object'&&!Array.isArray(mine)){
    const base=BASE[k]||{};const cur=await sb.from('mieszkania_stan').select('value').eq('scope',scope).eq('key',key).maybeSingle();
    if(cur.error){err('Nie zapisano zmian ('+cur.error.message+'). Sprawdź internet i odśwież stronę.');pend[k]=1;continue}
    val=Object.assign({},(cur.data&&cur.data.value)||{});
    Object.keys(mine).forEach(i=>{if(JSON.stringify(mine[i])!==JSON.stringify(base[i]))val[i]=mine[i]});
    Object.keys(base).forEach(i=>{if(!(i in mine))delete val[i]})}
   const {error}=await sb.from('mieszkania_stan').upsert({scope,key,value:val,updated_at:new Date().toISOString()});
   if(error){err('Nie zapisano zmian ('+error.message+'). Sprawdź internet i odśwież stronę.');pend[k]=1}else{BASE[k]=mine;err('')}}}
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
             "border-radius:8px;background:var(--acc);color:var(--bg);font:inherit;cursor:pointer}#saveErr{display:none;position:fixed;"
             "left:12px;right:12px;bottom:12px;padding:10px 14px;border-radius:8px;background:#b3412e;color:#fff;z-index:9999}#saveErr[style*=block]~#toast{bottom:96px}")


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
