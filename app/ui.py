"""ui.py - elemen tampilan SutanGrill (CSS, ikon SVG, komponen HTML, skrip hitung-naik). Tanpa logika data."""
import math
import re

from core import BRAND

P, G, GR, N, BG = (BRAND[k] for k in ("primary", "secondary", "success", "neutral", "bg"))
TXT2 = "#6B655C"       # teks sekunder (kontras 5,77:1 di atas putih)
LINE = "#E8E1D6"       # garis kartu 1 px
GOLD_LINE = "#E2B98C"  # garis emas tipis saat hover
P_SOFT, GR_SOFT, G_SOFT, N_SOFT = "#F5E6E2", "#DDEBDF", "#FBEBD6", "#EEE9E1"
G_TEXT = "#8A4B0B"     # cokelat emas untuk teks/ikon di atas latar emas lembut (bukan gold di atas cream)

# Ikon garis sederhana (24x24, stroke) - dibuat sendiri, bukan salinan set ikon pihak lain
_I = {
 "overview": '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
 "orders": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
 "kitchen": '<path d="M12 3c1 3 4 4 4 8a4 4 0 0 1-8 0c0-2 1-3 2-4 0 2 1 2 1 2 1-2 1-4 1-6z"/><path d="M5 20h14"/>',
 "inventory": '<path d="M3 8l9-5 9 5v8l-9 5-9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
 "profit": '<path d="M4 19V5"/><path d="M4 19h16"/><path d="M8 15l4-4 3 3 5-6"/>',
 "tables": '<path d="M4 9h16"/><path d="M6 9v10M18 9v10M9 9V5h6v4"/>',
 "revenue": '<circle cx="12" cy="12" r="9"/><path d="M9 14.5c.5 1 1.7 1.5 3 1.5s3-.6 3-2-1.5-1.8-3-2-3-.6-3-2 1.4-2 3-2c1.2 0 2.3.5 2.8 1.4M12 6v2M12 16v2"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "alert": '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.5"/>',
 "seat": '<path d="M6 11V7a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v4"/><path d="M4 11h16v4H4zM6 15v4M18 15v4"/>',
 "percent": '<path d="M19 5L5 19"/><circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>',
 "leaf": '<path d="M5 19c0-8 5-13 14-14 0 9-5 14-13 14"/><path d="M5 19c3-4 6-7 10-9"/>',
 "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 21h4"/>',
 "bulb": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
 "cal": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
 "pin": '<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
 "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
 "chev": '<path d="M6 9l6 6 6-6"/>',
 "db": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
 "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.8c2 .7 3.2 2.5 3.5 5.2"/>',
 "store": '<path d="M4 9l1.5-5h13L20 9"/><path d="M4 9c0 1.7 1.3 3 2.7 3S9.3 10.7 9.3 9c0 1.7 1.2 3 2.7 3s2.7-1.3 2.7-3c0 1.7 1.2 3 2.6 3S20 10.7 20 9"/><path d="M5.5 12v8h13v-8M10 20v-4h4v4"/>',
 "download": '<path d="M12 4v11M7.5 10.5L12 15l4.5-4.5"/><path d="M5 19h14"/>',
 "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
}


def icon(name, size=20, color="currentColor", sw=1.8):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_I[name]}</svg>')


# Motif gonjong + kisi panggangan untuk banner (SVG, garis tipis). Kisi muncul bertahap, gonjong bergeser pelan satu kali.
def hero_art():
    lines = "".join(f'<line class="grid-l" style="--i:{k}" x1="{x}" y1="0" x2="{x}" y2="200" />'
                    for k, x in enumerate(range(0, 460, 22)))
    return (f'<svg class="sg-art" viewBox="0 0 460 200" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">'
            f'<g stroke="{G}" stroke-width="1" opacity=".22">{lines}</g>'
            f'<g class="gonjong" fill="none" stroke="{G}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M40 180 C120 170 160 120 175 40 C190 110 215 150 230 150 C245 150 270 110 285 40 C300 120 340 170 420 180" opacity=".95"/>'
            f'<path d="M80 180 C140 172 170 135 182 80 C195 130 215 160 230 160 C245 160 265 130 278 80 C290 135 320 172 380 180" opacity=".5"/>'
            f'</g></svg>')


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root {{ --sg-ease: cubic-bezier(.22,.61,.36,1); }}
html, body, [class*="css"], .stMarkdown, button, input, textarea {{ font-family:'Plus Jakarta Sans','Segoe UI',Arial,sans-serif; }}
.stApp {{ background:{BG}; }}
header[data-testid="stHeader"] {{ background:transparent; height:2.6rem; }}
.stAppDeployButton, [data-testid="stAppDeployButton"] {{ display:none !important; }}
.block-container {{ padding-top:2.9rem; padding-bottom:2rem; max-width:1480px; }}
h1,h2,h3,.sg-serif {{ font-family:'Fraunces',Georgia,serif !important; color:{N}; letter-spacing:-.01em; }}
div[data-testid="stElementContainer"][data-stale="true"] {{ opacity:.55; transition:opacity 200ms ease-out; }}

/* ---------- keyframes (hanya transform & opacity, 150-500 ms) ---------- */
@keyframes sg-in {{ from {{ opacity:0; transform:translateY(10px); }} to {{ opacity:1; transform:none; }} }}
@keyframes sg-fade {{ from {{ opacity:0; }} to {{ opacity:1; }} }}
@keyframes sg-grow-x {{ from {{ transform:scaleX(0); }} to {{ transform:scaleX(1); }} }}
@keyframes sg-grow-y {{ from {{ transform:scaleY(0); }} to {{ transform:scaleY(1); }} }}
@keyframes sg-pulse {{ 0% {{ transform:scale(1); }} 50% {{ transform:scale(1.07); }} 100% {{ transform:scale(1); }} }}
@keyframes sg-drift {{ from {{ opacity:0; transform:translateX(14px); }} to {{ opacity:1; transform:none; }} }}
@keyframes sg-ring {{ from {{ opacity:0; transform:rotate(-150deg); }} to {{ opacity:1; transform:rotate(-90deg); }} }}

/* ---------- bilah atas ---------- */
.sg-top {{ display:flex; align-items:center; justify-content:space-between; gap:1rem; margin:0 0 .9rem; padding:.55rem .6rem .55rem 1rem;
   background:#FFFFFF; border:1px solid {LINE}; border-radius:16px; animation:sg-fade 300ms ease-out both; }}
.sg-crumb {{ font-size:.78rem; color:{TXT2}; display:flex; align-items:center; gap:.45rem; }}
.sg-crumb b {{ color:{N}; font-family:'Fraunces',serif; font-size:1.12rem; font-weight:700; }}
.sg-crumb .sep {{ color:#B5AC9F; }}
.sg-top-r {{ display:flex; align-items:center; gap:.7rem; }}
.sg-chip-synth {{ font-size:.72rem; font-weight:700; color:{G_TEXT}; background:{G_SOFT}; border-radius:999px; padding:.28rem .7rem; display:inline-flex; align-items:center; gap:.35rem; }}
.sg-bell {{ position:relative; width:38px; height:38px; border-radius:10px; background:{BG}; border:1px solid {LINE}; display:flex; align-items:center; justify-content:center; color:{N}; }}
.sg-bell i {{ position:absolute; top:-6px; right:-6px; min-width:19px; height:19px; padding:0 5px; border-radius:999px; background:{P}; color:#FFF;
   font-style:normal; font-size:.66rem; font-weight:800; display:flex; align-items:center; justify-content:center; border:2px solid #FFF;
   animation:sg-pulse 500ms ease-out 3; }}
.sg-bell i.ok {{ background:{GR}; animation:none; }}
.sg-user {{ display:flex; align-items:center; gap:.55rem; padding-left:.7rem; border-left:1px solid {LINE}; }}
.sg-user .av {{ width:36px; height:36px; border-radius:999px; background:{N}; color:#FFF; font-weight:700; font-size:.78rem; display:flex; align-items:center; justify-content:center; }}
.sg-user b {{ display:block; font-size:.8rem; color:{N}; line-height:1.15; }}
.sg-user small {{ font-size:.7rem; color:{TXT2}; }}

/* ---------- sidebar gelap ---------- */
section[data-testid="stSidebar"] {{ background:{N}; border-right:none; }}
section[data-testid="stSidebar"] > div {{ padding-top:.2rem; }}
section[data-testid="stSidebar"] * {{ color:#EDE6DA; }}
.sg-brand {{ display:flex; align-items:center; gap:.7rem; padding:.2rem .2rem 1rem; border-bottom:1px solid rgba(255,255,255,.10); margin-bottom:.6rem; }}
.sg-brand .chip {{ background:{BG}; border-radius:12px; width:52px; height:52px; display:flex; align-items:center; justify-content:center; flex:none; }}
.sg-brand .chip img {{ width:42px; height:42px; object-fit:contain; }}
.sg-brand .name {{ font-family:'Fraunces',serif; font-weight:700; font-size:1.3rem; color:#FFFFFF !important; line-height:1.1; }}
.sg-brand .tag {{ font-size:.68rem; color:#C9BFB0 !important; letter-spacing:.03em; }}
.sg-navlabel, section[data-testid="stSidebar"] div[role="radiogroup"] > div.sg-g::before {{ font-size:.66rem; letter-spacing:.14em; text-transform:uppercase; color:#A79E91 !important; font-weight:700; }}
.sg-navlabel {{ margin:1.4rem 0 .5rem .3rem; }}
section[data-testid="stSidebar"] div[role="radiogroup"] {{ gap:.25rem; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > div {{ width:100%; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {{ background:transparent; border-radius:12px; padding:.6rem .8rem; margin:0; width:100%;
   border-left:4px solid transparent; cursor:pointer; box-sizing:border-box; display:flex;
   transition:background-color 220ms ease-out, border-color 220ms ease-out, transform 150ms ease-out; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div, section[data-testid="stSidebar"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"] {{ width:100%; flex:1; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {{ background:rgba(250,246,240,.08); }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:active {{ transform:scale(.97); }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {{ display:none; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {{ font-size:.93rem; font-weight:500; margin:0; display:flex; align-items:center; width:100%; gap:.4rem; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p::before {{ transition:transform 180ms ease-out; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover p::before {{ transform:translateX(2px); }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"],
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) {{ background:{P}; border-left-color:{G}; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p,
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) p {{ color:#FFFFFF !important; font-weight:700; }}

/* ---------- banner ---------- */
.sg-hero {{ position:relative; overflow:hidden; background:{P}; border-radius:20px; padding:1.4rem 1.8rem 1.3rem; margin-bottom:1rem; color:#FFF; animation:sg-in 350ms ease-out both; }}
.sg-hero .sg-art {{ position:absolute; right:0; top:0; height:100%; width:55%; pointer-events:none; }}
.sg-hero .grid-l {{ animation:sg-fade 300ms ease-out both; animation-delay:calc(var(--i) * 25ms); }}
.sg-hero .gonjong {{ animation:sg-drift 480ms ease-out 120ms both; }}
.sg-hero .eyebrow {{ font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; color:#F6DDB8; font-weight:600; }}
.sg-hero h1 {{ color:#FFFFFF !important; font-size:1.85rem; margin:.25rem 0 .2rem; line-height:1.15; padding:0; }}
.sg-hero p {{ color:#F8E9E3; margin:0 0 .85rem; font-size:.93rem; max-width:560px; }}
.sg-pill {{ display:inline-flex; align-items:center; gap:.4rem; background:rgba(250,246,240,.14); border:1px solid rgba(250,246,240,.35);
   border-radius:999px; padding:.3rem .8rem; font-size:.78rem; margin-right:.4rem; color:#FFF; }}
.sg-pill svg {{ stroke:#F6DDB8; }}

/* ---------- filter bar ---------- */
div[data-testid="stHorizontalBlock"]:has(.sg-filter-mark) {{ background:#FFFFFF; border:1px solid {LINE}; border-radius:16px; padding:.7rem 1rem .2rem; margin-bottom:1rem; }}
.sg-filter-mark {{ display:none; }}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{ border-radius:10px !important; background:{BG} !important; border-color:{LINE} !important;
   transition:border-color 180ms ease-out; }}
div[data-baseweb="select"] > div:hover, div[data-baseweb="input"] > div:hover {{ border-color:{GOLD_LINE} !important; }}
div[data-baseweb="tag"] {{ background:{N} !important; border-radius:999px !important; transition:transform 150ms ease-out; }}
div[data-baseweb="tag"]:active {{ transform:scale(.97); }}
div[data-baseweb="tag"] span {{ color:#FFF !important; }}
label[data-testid="stWidgetLabel"] p {{ font-size:.72rem; font-weight:700; letter-spacing:.05em; text-transform:uppercase; color:{TXT2}; }}

/* ---------- tombol, segmented control, popover ---------- */
.stButton button, div[data-testid="stDownloadButton"] button, div[data-testid="stPopover"] button {{ border-radius:10px;
   transition:background-color 180ms ease-out, color 180ms ease-out, border-color 180ms ease-out, transform 150ms ease-out; }}
.stButton button:active, div[data-testid="stDownloadButton"] button:active, div[data-testid="stPopover"] button:active,
div[data-testid="stButtonGroup"] button:active {{ transform:scale(.97); }}
div[data-testid="stDownloadButton"] button {{ border:1px solid {P}; color:{P}; background:#FFF; font-weight:600; }}
div[data-testid="stDownloadButton"] button:hover, div[data-testid="stDownloadButton"] button:focus-visible {{ background:{P}; color:#FFF; }}
.stButton button {{ border:1px solid {LINE}; background:{BG}; color:{N}; font-weight:600; font-size:.82rem; }}
.stButton button:hover {{ border-color:{P}; color:{P}; background:#FFF; }}
div[data-testid="stPopover"] > div > button, div[data-testid="stPopover"] button[kind] {{ border:1px solid transparent; background:transparent; color:{TXT2};
   min-height:32px; padding:0 .45rem; }}
div[data-testid="stPopover"] button:hover {{ background:{BG}; border-color:{LINE}; color:{N}; }}
div[data-testid="stPopoverBody"] {{ border-radius:12px; border:1px solid {LINE}; }}
div[data-testid="stButtonGroup"] {{ background:{BG}; border:1px solid {LINE}; border-radius:10px; padding:3px; gap:2px; }}
div[data-testid="stButtonGroup"] button {{ border:none !important; border-radius:8px !important; background:transparent; color:{TXT2}; font-size:.76rem; font-weight:600;
   min-height:28px; padding:.15rem .65rem; transition:background-color 180ms ease-out, color 180ms ease-out, transform 150ms ease-out; }}
div[data-testid="stButtonGroup"] button:hover {{ color:{N}; background:#FFF; }}
div[data-testid="stButtonGroup"] button[kind$="Active"], div[data-testid="stButtonGroup"] button[aria-checked="true"] {{ background:{N} !important; color:#FFF !important; }}
div[data-testid="stButtonGroup"] button p {{ font-size:.76rem; color:inherit; }}

/* ---------- kartu ---------- */
.kpi, div[class*="st-key-card_"], .ins-wrap {{ transition:transform 220ms var(--sg-ease), box-shadow 220ms ease-out, border-color 220ms ease-out; }}
.kpi:hover, div[class*="st-key-card_"]:hover, .ins-wrap:hover {{ transform:translateY(-3px); box-shadow:0 8px 20px rgba(35,31,32,.06); border-color:{GOLD_LINE}; }}
div[class*="st-key-card_"] {{ background:#FFFFFF; border:1px solid {LINE}; border-radius:16px; padding:.9rem 1rem .6rem; box-shadow:none;
   animation:sg-in 380ms ease-out both; }}
div[class*="st-key-hd_"] {{ gap:.5rem; }}
div[class*="st-key-hd_"] [data-testid="stMarkdownContainer"] {{ margin-bottom:0 !important; }}
div[class*="st-key-hd_"] {{ padding-bottom:.2rem; }}
.sg-card-title {{ font-family:'Fraunces',serif; font-weight:700; font-size:1.06rem; color:{N}; margin:0 0 .1rem; line-height:1.25; }}
.sg-card-sub {{ font-size:.77rem; color:{TXT2}; margin-bottom:.25rem; }}
.sg-pop-title {{ font-weight:700; font-size:.86rem; color:{N}; }}
.sg-pop-note {{ font-size:.76rem; color:{TXT2}; margin:.2rem 0 .6rem; line-height:1.45; }}

.kpi {{ background:#FFF; border:1px solid {LINE}; border-radius:16px; padding:.9rem 1rem .8rem; margin-bottom:.8rem; min-height:166px; display:flex; flex-direction:column;
   animation:sg-in 360ms ease-out both; animation-delay:var(--d, 0ms); }}
.kpi-top {{ display:flex; align-items:center; gap:.6rem; }}
.kpi-ico {{ width:38px; height:38px; border-radius:10px; display:flex; align-items:center; justify-content:center; flex:none; background:{P_SOFT}; color:{P}; }}
.kpi-ico.g {{ background:{G_SOFT}; color:{G_TEXT}; }} .kpi-ico.s {{ background:{GR_SOFT}; color:{GR}; }} .kpi-ico.n {{ background:{N_SOFT}; color:{N}; }}
.kpi-label {{ font-size:.78rem; font-weight:600; color:{TXT2}; line-height:1.2; flex:1; }}
.kpi-delta {{ font-size:.68rem; font-weight:700; color:{N}; background:{N_SOFT}; border-radius:999px; padding:.14rem .5rem; white-space:nowrap; }}
.kpi-mid {{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:.25rem .5rem; margin:.5rem 0 .3rem; min-width:0; }}
.kpi-value {{ font-weight:800; font-size:clamp(1.35rem, 1.6vw, 1.7rem); color:{N}; line-height:1.15; font-variant-numeric:tabular-nums; white-space:nowrap; }}
.kpi-value small {{ font-size:.82rem; font-weight:600; color:{TXT2}; }}
.spark {{ display:block; width:100%; border-radius:8px; margin:.1rem 0 .55rem; }}
.spark .ln {{ transform-box:fill-box; transform-origin:left; animation:sg-grow-x 450ms ease-out 150ms both; }}
.kpi-foot {{ margin-top:auto; min-height:24px; display:flex; align-items:center; justify-content:space-between; gap:.4rem; flex-wrap:wrap; }}
.kpi-tag {{ font-size:.68rem; font-weight:700; padding:.16rem .55rem; border-radius:999px; white-space:nowrap; display:inline-block;
   animation:sg-pulse 420ms ease-out 450ms 1; }}
.kpi-tag.ok {{ background:{GR_SOFT}; color:{GR}; }} .kpi-tag.bad {{ background:{P_SOFT}; color:{P}; }} .kpi-tag.info {{ background:{N_SOFT}; color:{N}; animation:none; }}
.kpi-tag.alarm {{ background:{P}; color:#FFF; animation:sg-pulse 500ms ease-out 450ms 3; }}
.kpi-sub {{ font-size:.71rem; color:{TXT2}; }}
.bar {{ height:6px; background:#EEE7DC; border-radius:999px; overflow:hidden; margin:.1rem 0 .45rem; }}
.bar > i {{ display:block; height:100%; border-radius:999px; background:{P}; transform-origin:left; animation:sg-grow-x 480ms var(--sg-ease) 200ms both; }}
.bar.ok > i {{ background:{GR}; }} .bar.mid > i {{ background:#8C857B; }}

/* ---------- donat: ringkasan jenis pesanan ---------- */
.mix-row {{ display:grid; grid-template-columns:auto 1fr auto auto; gap:.6rem; align-items:center; padding:.42rem 0; border-top:1px solid {LINE}; font-size:.8rem; }}
.mix-row .sw {{ width:10px; height:10px; border-radius:3px; }}
.mix-row b {{ color:{N}; }} .mix-row span.r {{ color:{TXT2}; font-size:.74rem; text-align:right; }}

/* ---------- tabel menu prioritas ---------- */
.sg-table {{ width:100%; border-collapse:collapse; font-size:.8rem; border:none !important; margin:0; }}
.sg-table th, .sg-table td {{ border-left:none !important; border-right:none !important; border-top:none !important; background:transparent; }}
.sg-table th {{ text-align:left; font-size:.68rem; letter-spacing:.06em; text-transform:uppercase; color:{TXT2}; font-weight:700; padding:.4rem .5rem; border-bottom:1px solid {LINE}; }}
.sg-table td {{ padding:.5rem .5rem; border-bottom:1px solid #F1ECE4; color:{N}; vertical-align:middle; }}
.sg-table tr {{ animation:sg-fade 300ms ease-out both; }}
.sg-table tbody tr:hover td {{ background:{BG}; }}
.sg-table td.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
.sg-table .mn {{ font-weight:700; }} .sg-table .ct {{ font-size:.7rem; color:{TXT2}; }}
.sg-table .bar {{ margin:0; min-width:90px; }}
.st-chip {{ font-size:.68rem; font-weight:700; padding:.16rem .6rem; border-radius:999px; white-space:nowrap; }}
.st-chip.bad {{ background:{P_SOFT}; color:{P}; }} .st-chip.mid {{ background:{N_SOFT}; color:{N}; }} .st-chip.ok {{ background:{GR_SOFT}; color:{GR}; }}

/* ---------- cincin target ---------- */
.ring-wrap {{ display:flex; flex-direction:column; gap:.6rem; align-items:center; }}
.ring-svg {{ flex:none; }}
.ring-arc {{ transform-box:view-box; transform-origin:100px 100px; transform:rotate(-90deg); animation:sg-ring 480ms var(--sg-ease) both; animation-delay:var(--d,0ms); }}
.ring-leg {{ width:100%; min-width:0; }}
.ring-lbl {{ fill:#FFFFFF; font-size:9px; font-weight:800; font-family:'Plus Jakarta Sans',sans-serif; animation:sg-fade 300ms ease-out both; animation-delay:var(--d,0ms); }}
.ring-item {{ display:grid; grid-template-columns:22px 1fr auto; gap:.5rem; align-items:center; padding:.38rem 0; border-top:1px solid {LINE}; }}
.ring-item:first-child {{ border-top:none; }}
.ring-no {{ width:22px; height:22px; border-radius:999px; font-size:.68rem; font-weight:800; display:flex; align-items:center; justify-content:center; }}
.ring-no.ok {{ background:{GR_SOFT}; color:{GR}; }} .ring-no.bad {{ background:{P_SOFT}; color:{P}; }}
.ring-name {{ font-size:.8rem; font-weight:700; color:{N}; line-height:1.2; }}
.ring-note {{ font-size:.7rem; color:{TXT2}; }}
.ring-val {{ text-align:right; font-size:.8rem; font-weight:700; color:{N}; font-variant-numeric:tabular-nums; }}
.ring-val small {{ display:block; font-size:.68rem; color:{TXT2}; font-weight:600; }}

/* ---------- insight ---------- */
.ins-wrap {{ background:#FFFFFF; border:1px solid {LINE}; border-radius:16px; padding:1rem 1.1rem .5rem; animation:sg-in 380ms ease-out both; }}
.ins-head0 {{ display:flex; align-items:center; gap:.6rem; margin-bottom:.7rem; }}
.ins-head0 .ico {{ width:36px; height:36px; border-radius:10px; background:{G_SOFT}; color:{G_TEXT}; display:flex; align-items:center; justify-content:center; flex:none; }}
.ins {{ background:{BG}; border-radius:12px; padding:.6rem .8rem; margin-bottom:.6rem; border-left:5px solid {P}; interpolate-size:allow-keywords; }}
.ins.ok {{ border-left-color:{GR}; }}
.ins summary {{ list-style:none; cursor:pointer; display:grid; grid-template-columns:1fr auto; gap:.4rem; align-items:start; }}
.ins summary::-webkit-details-marker {{ display:none; }}
.ins summary .chev {{ color:{TXT2}; transition:transform 250ms ease-out; margin-top:.1rem; }}
.ins[open] summary .chev {{ transform:rotate(180deg); }}
.ins::details-content {{ block-size:0; overflow:hidden; opacity:0; transition:block-size 300ms ease-out, opacity 250ms ease-out, content-visibility 300ms allow-discrete; }}
.ins[open]::details-content {{ block-size:auto; opacity:1; }}
.ins-name {{ display:inline-block; font-size:.64rem; font-weight:700; letter-spacing:.05em; text-transform:uppercase; color:{P}; background:{P_SOFT};
   padding:.12rem .55rem; border-radius:999px; animation:sg-pulse 420ms ease-out 400ms 1; }}
.ins.ok .ins-name {{ color:{GR}; background:{GR_SOFT}; }}
.ins-title {{ font-weight:700; font-size:.9rem; color:{N}; margin-top:.3rem; }}
.ins-detail {{ font-size:.79rem; margin-top:.2rem; color:#4A4446; line-height:1.45; }}
.ins-action {{ font-size:.77rem; margin:.45rem 0 .1rem; padding:.4rem .65rem; background:{N}; color:#FFF !important; border-radius:10px; display:block; line-height:1.4; }}
.ins-action b {{ color:#F2C08A !important; }}

/* ---------- tile ringkasan kecil (Data & Export) ---------- */
.tiles {{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:16px; margin-bottom:1rem; }}
.tile {{ background:#FFF; border:1px solid {LINE}; border-radius:16px; padding:.85rem 1rem; display:flex; gap:.7rem; align-items:center;
   animation:sg-in 360ms ease-out both; animation-delay:var(--d,0ms); transition:transform 220ms var(--sg-ease), border-color 220ms ease-out; }}
.tile:hover {{ transform:translateY(-3px); border-color:{GOLD_LINE}; }}
.tile .kpi-ico {{ width:40px; height:40px; }}
.tile b {{ display:block; font-size:1.3rem; color:{N}; font-variant-numeric:tabular-nums; line-height:1.15; }}
.tile > div > span {{ font-size:.74rem; color:{TXT2}; }}
/* ---------- skor cabang & tentang data ---------- */
.sg-table td.ok {{ color:{GR}; font-weight:700; }} .sg-table td.bad {{ color:{P}; font-weight:700; }}
.sg-table td .best {{ display:inline-block; margin-right:.3rem; font-size:.8rem; color:{G_TEXT}; }}
.sg-table td.num {{ white-space:nowrap; }}
.sg-table.wrap td {{ white-space:normal; }}
.about p, .about li {{ font-size:.84rem; color:#3A3436; line-height:1.6; }}
.about ul {{ padding-left:1.1rem; margin:.2rem 0 .4rem; }}
.about .legend-sw {{ display:inline-block; width:12px; height:12px; border-radius:3px; vertical-align:-1px; margin-right:.35rem; }}
.note-box {{ background:{G_SOFT}; color:#4A3415; border-radius:12px; padding:.7rem .9rem; font-size:.82rem; line-height:1.5; margin:.3rem 0 .6rem; }}
.note-box b {{ color:{G_TEXT}; }}
@media (max-width: 1200px) {{ .tiles {{ grid-template-columns:repeat(2, minmax(0,1fr)); }} }}

/* ---------- ringkasan cabang ---------- */
.br-row {{ padding:.6rem 0; border-top:1px solid {LINE}; font-size:.84rem; }}
.br-h {{ display:flex; justify-content:space-between; align-items:center; gap:.5rem; margin-bottom:.35rem; }}
.br-m {{ display:flex; flex-wrap:wrap; gap:.2rem .9rem; font-size:.76rem; color:{TXT2}; margin-top:.35rem; }}
.br-m b {{ color:{N}; }}

/* ---------- animasi grafik Plotly (masuk < 500 ms) ---------- */
div[class*="st-key-card_"] .trace.bars .point path {{ transform-box:fill-box; transform-origin:bottom; animation:sg-grow-y 450ms var(--sg-ease) both; }}
div[class*="st-key-card_h"] .trace.bars .point path {{ transform-origin:left; animation-name:sg-grow-x; }}
div[class*="st-key-card_"] .trace.scatter .js-line {{ transform-box:fill-box; transform-origin:left; animation:sg-grow-x 480ms var(--sg-ease) both; }}
div[class*="st-key-card_"] .trace.scatter .points path, div[class*="st-key-card_"] .heatmaplayer, div[class*="st-key-card_"] .pielayer,
div[class*="st-key-card_"] .boxlayer, div[class*="st-key-card_"] .polarlayer .trace path {{ animation:sg-fade 400ms ease-out both; }}

/* ---------- layar penuh grafik ----------
   transform/animasi pada kartu membuat bingkai layar penuh Streamlit (position:fixed) terkurung di dalam kartu,
   sehingga tidak memenuhi layar dan sulit ditutup. Matikan saat layar penuh aktif. */
div[class*="st-key-card_"]:has([aria-label="Close fullscreen"]),
div[class*="st-key-card_"]:has([aria-label="Close fullscreen"]):hover {{ transform:none !important; animation:none !important;
   box-shadow:none !important; transition:none !important; }}
[data-testid="stFullScreenFrame"]:has([aria-label="Close fullscreen"]) {{ background:#FFFFFF; z-index:1000100; }}

/* ---------- aksesibilitas gerak ---------- */
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation:none !important; transition:none !important; scroll-behavior:auto !important; }}
  .kpi:hover, div[class*="st-key-card_"]:hover, .ins-wrap:hover {{ transform:none !important; }}
}}
/* ---------- bilah atas (container Streamlit) ---------- */
div.st-key-topbar {{ background:#FFFFFF; border:1px solid {LINE}; border-radius:16px; padding:.45rem .6rem .45rem 1rem; margin:0 0 .9rem;
   gap:.6rem; animation:sg-fade 300ms ease-out both; }}
div.st-key-topbar [data-testid="stMarkdownContainer"] {{ margin-bottom:0 !important; }}
div.st-key-bell div[data-testid="stPopover"] button, div.st-key-prefs div[data-testid="stPopover"] button,
div.st-key-theme_btn div.stButton button {{ width:38px; height:38px; min-height:38px; padding:0; border-radius:10px;
   background:{BG}; border:1px solid {LINE}; color:{N}; justify-content:center; position:relative; }}
div.st-key-bell div[data-testid="stPopover"] button:hover, div.st-key-prefs div[data-testid="stPopover"] button:hover,
div.st-key-theme_btn div.stButton button:hover {{ border-color:{GOLD_LINE}; color:{N}; background:{BG}; }}
div.st-key-bell button span[role="img"], div.st-key-prefs button span[role="img"], div.st-key-theme_btn button span[role="img"],
div.st-key-theme_btn button [data-testid="stIconMaterial"] {{ font-size:1.3rem !important; line-height:1; color:inherit; }}
div.st-key-bell button div[aria-hidden="true"], div.st-key-prefs button div[aria-hidden="true"] {{ display:none; }}
div.st-key-bell button [data-testid="stMarkdownContainer"] p, div.st-key-prefs button [data-testid="stMarkdownContainer"] p,
div.st-key-theme_btn button [data-testid="stMarkdownContainer"] p {{ margin:0; line-height:1; color:inherit; }}
.bell-item {{ background:{BG}; border-left:4px solid {P}; border-radius:10px; padding:.5rem .65rem .45rem; margin:.1rem 0 0; }}
.bell-item.ok {{ border-left-color:{GR}; }}
.bell-title {{ font-weight:700; font-size:.84rem; color:{N}; margin-top:.25rem; line-height:1.3; }}
.bell-mod {{ font-size:.72rem; color:{TXT2}; margin-top:.15rem; }}
.sg-pref-note {{ font-size:.72rem; color:{TXT2}; line-height:1.45; margin-top:.3rem; max-width:260px; }}
.sg-scroll {{ max-height:380px; overflow:auto; border-radius:10px; }}
.sg-scroll .sg-table td {{ white-space:nowrap; }}
[data-testid="stMultiSelect"] div[role="group"], [data-testid="stSelectbox"] div[role="group"],
[data-testid="stDateInputField"], [data-testid="stDateInputField"] > div {{ background:{BG} !important; border-color:{LINE} !important; border-radius:10px; }}
[data-testid="stSelectbox"] div[role="group"], [data-testid="stDateInputField"] input,
[data-testid="stDateInputField"] span {{ color:{N} !important; -webkit-text-fill-color:{N}; }}
div[class*="st-key-bell_go_"] button {{ background:transparent !important; border:none !important; padding:.1rem 0 .3rem .15rem; min-height:0;
   color:{P} !important; font-weight:700; font-size:.8rem; }}
div[class*="st-key-bell_go_"] button p {{ font-size:.8rem; color:inherit !important; }}
div[class*="st-key-bell_go_"] button:hover {{ text-decoration:underline; }}
.spark {{ background:{BG}; height:var(--spark-h, 34px); }}
.spark.t-n {{ --sk:{N}; --skf:{N_SOFT}; }} .spark.t-bad {{ --sk:{P}; --skf:{P_SOFT}; }} .spark.t-ok {{ --sk:{GR}; --skf:{GR_SOFT}; }}
</style>
"""

# ------------------------------------------------------------------ tema terang / gelap
# Warna di CSS di atas dipetakan ke variabel CSS sehingga satu stylesheet melayani dua tema.
_VAR_MAP = [
    ("color:#231F20", "color:var(--sg-ink)"), ("color:#6B655C", "color:var(--sg-text2)"),
    ("background:#FAF6F0", "background:var(--sg-bg)"), ("background:#FFFFFF", "background:var(--sg-card)"),
    ("background:#FFF;", "background:var(--sg-card);"),
    ("color:#9E1B1E", "color:var(--sg-p-text)"), ("color:#2E6F40", "color:var(--sg-gr-text)"), ("color:#8A4B0B", "color:var(--sg-g-text)"),
    ("--sk:#9E1B1E", "--sk:var(--sg-p-text)"), ("--sk:#2E6F40", "--sk:var(--sg-gr-text)"), ("--sk:#231F20", "--sk:var(--sg-ink)"),
    ("#F5E6E2", "var(--sg-p-soft)"), ("#DDEBDF", "var(--sg-gr-soft)"), ("#FBEBD6", "var(--sg-g-soft)"), ("#EEE9E1", "var(--sg-n-soft)"),
    ("#E8E1D6", "var(--sg-line)"), ("#F1ECE4", "var(--sg-line2)"), ("#EEE7DC", "var(--sg-track)"),
    ("color:#4A4446", "color:var(--sg-text2)"), ("color:#3A3436", "color:var(--sg-ink)"), ("color:#4A3415", "color:var(--sg-note-text)"),
    ("rgba(35,31,32,.06)", "var(--sg-shadow)"), ("border:2px solid #FFF", "border:2px solid var(--sg-card)"),
    ('section[data-testid="stSidebar"] { background:#231F20;', 'section[data-testid="stSidebar"] { background:var(--sg-side);'),
    ('[aria-checked="true"] { background:#231F20 !important;', '[aria-checked="true"] { background:var(--sg-seg-active) !important;'),
    ("background:#231F20; color:#FFF; font-weight:700; font-size:.78rem;", "background:var(--sg-avatar); color:#FFF; font-weight:700; font-size:.78rem;"),
]


def _themeable(css):
    import re as _re
    for a, b in _VAR_MAP:
        css = css.replace(a, b)
    css = _re.sub(r"(\.ins-action \{[^}]*?)background:#231F20", r"\1background:var(--sg-action)", css)
    # chip logo di sidebar tetap krem agar logo terbaca di kedua tema
    css = css.replace(".sg-brand .chip { background:var(--sg-bg);", ".sg-brand .chip { background:#FAF6F0;")
    return css


CSS = _themeable(CSS)

_LIGHT = dict(bg="#FAF6F0", card="#FFFFFF", ink="#231F20", text2="#6B655C", line="#E8E1D6", line2="#F1ECE4", track="#EEE7DC",
              p_text="#9E1B1E", gr_text="#2E6F40", g_text="#8A4B0B", p_soft="#F5E6E2", gr_soft="#DDEBDF", g_soft="#FBEBD6",
              n_soft="#EEE9E1", note_text="#4A3415", side="#231F20", action="#231F20", seg_active="#231F20", avatar="#231F20",
              ring_track="#F1EBE2", shadow="rgba(35,31,32,.06)")
# Gelap: semua pasangan teks/latar >= 4,5:1 (lihat tabel kontras di laporan)
_DARK = dict(bg="#171314", card="#221D1E", ink="#F2ECE3", text2="#B9AFA3", line="#3A3234", line2="#2E2729", track="#3A3234",
             p_text="#F28B8D", gr_text="#8BD0A2", g_text="#F2C08A", p_soft="#3E2326", gr_soft="#1E3527", g_soft="#3B2C19",
             n_soft="#322B2D", note_text="#F2DFC4", side="#0F0C0D", action="#0F0C0D", seg_active="#5A4E50", avatar="#5A4E50",
             ring_track="#3A3234", shadow="rgba(0,0,0,.35)")
THEME_COLORS = {"light": _LIGHT, "dark": _DARK}

_DARK_NATIVE = """
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], header[data-testid="stHeader"] { background:var(--sg-bg) !important; }
.stApp, [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p, [data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"], [data-testid="stAlertContainer"] p { color:var(--sg-ink); }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, div[data-baseweb="input"] input,
div[data-baseweb="select"] input { color:var(--sg-ink) !important; -webkit-text-fill-color:var(--sg-ink); }
div[data-baseweb="select"] svg, div[data-baseweb="input"] svg { color:var(--sg-text2); fill:var(--sg-text2); }
div[data-baseweb="popover"] > div, [role="listbox"], div[data-baseweb="menu"] { background:var(--sg-card) !important; border-color:var(--sg-line) !important; }
[role="option"] { color:var(--sg-ink) !important; background:transparent; }
[role="option"]:hover, [role="option"][aria-selected="true"] { background:var(--sg-n-soft) !important; }
div[data-baseweb="calendar"], div[data-baseweb="calendar"] > div, div[data-baseweb="calendar"] div[role="grid"], [data-testid="stDateInputPopover"], [role="dialog"]:has([role="grid"]) { background:var(--sg-card) !important; color:var(--sg-ink); }
div[data-baseweb="calendar"] button, div[data-baseweb="calendar"] [role="gridcell"] div:not([aria-selected="true"]) { color:var(--sg-ink); }
div[data-baseweb="calendar"] svg { fill:var(--sg-ink); color:var(--sg-ink); }
div[data-testid="stPopoverBody"] { background:var(--sg-card) !important; color:var(--sg-ink); }
[data-testid="stTooltipContent"], div[data-baseweb="tooltip"] > div { background:var(--sg-card) !important; color:var(--sg-ink) !important;
   border:1px solid var(--sg-line); }
[data-testid="stTooltipContent"] p { color:var(--sg-ink) !important; }
.modebar-btn path { fill:var(--sg-text2) !important; } .modebar { background:transparent !important; }
div[data-testid="stTooltipIcon"] svg, [data-testid="stTooltipHoverTarget"] svg { stroke:var(--sg-text2); color:var(--sg-text2); }
"""


def theme_css(dark=False):
    c = _DARK if dark else _LIGHT
    v = ";".join(f"--sg-{k.replace('_', '-')}:{val}" for k, val in c.items())
    return f"<style>:root{{{v}}}" + (_DARK_NATIVE if dark else "") + "</style>"


# ------------------------------------------------------------------ kepadatan tampilan: Ringkas
COMPACT_CSS = """<style>
.block-container { padding-bottom:1rem; }
div[data-testid="stVerticalBlock"] { gap:.55rem; } div[data-testid="stHorizontalBlock"] { gap:.6rem; }
div.st-key-topbar { padding:.3rem .5rem .3rem .8rem; margin-bottom:.5rem; }
div[data-testid="stHorizontalBlock"]:has(.sg-filter-mark) { padding:.45rem .8rem .05rem; margin-bottom:.5rem; }
.sg-hero { padding:.8rem 1.3rem .75rem; margin-bottom:.55rem; border-radius:16px; }
.sg-hero h1 { font-size:1.4rem; margin:.1rem 0 .35rem; } .sg-hero p { display:none; } .sg-hero .eyebrow { font-size:.64rem; }
.sg-pill { padding:.2rem .65rem; font-size:.72rem; }
.kpi { padding:.6rem .75rem .55rem; min-height:118px; margin-bottom:.5rem; --spark-h:24px; }
.kpi-ico { width:30px; height:30px; } .kpi-ico svg { width:17px; height:17px; }
.kpi-value { font-size:clamp(1.15rem, 1.35vw, 1.4rem); } .kpi-mid { margin:.3rem 0 .2rem; }
.spark { margin:.05rem 0 .35rem; }
div[class*="st-key-card_"] { padding:.6rem .75rem .35rem; }
.sg-card-title { font-size:.98rem; } .sg-card-sub { font-size:.72rem; margin-bottom:.1rem; }
.sg-table td { padding:.3rem .45rem; } .sg-table th { padding:.3rem .45rem; }
.ins-wrap { padding:.7rem .8rem .3rem; } .ins { padding:.45rem .6rem; margin-bottom:.45rem; }
.mix-row { padding:.25rem 0; } .br-row { padding:.4rem 0; } .ring-item { padding:.25rem 0; }
.tile { padding:.6rem .8rem; } .tiles { gap:10px; margin-bottom:.55rem; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] { padding:.42rem .75rem; }
</style>"""


# Hitung naik (count-up) angka KPI. Nilai akhir sudah ada di HTML, jadi tanpa JS atau dengan
# prefers-reduced-motion angka langsung tampil apa adanya. Satu MutationObserver untuk semua render ulang.
COUNTUP_JS = """
<script>
(function () {
  if (window.__sgCount) { window.__sgCount(); return; }
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  function fmt(v, d) { return v.toLocaleString('id-ID', {minimumFractionDigits: d, maximumFractionDigits: d}); }
  function run() {
    var els = document.querySelectorAll('[data-count]:not([data-done])');
    els.forEach(function (el) {
      el.setAttribute('data-done', '1');
      if (reduce.matches) return;
      var to = parseFloat(el.dataset.count), d = parseInt(el.dataset.dec || '0', 10), fin = el.textContent, t0 = null, D = 700;
      function step(t) {
        if (t0 === null) t0 = t;
        var p = Math.min(1, (t - t0) / D), e = 1 - Math.pow(1 - p, 3);
        el.textContent = p < 1 ? fmt(to * e, d) : fin;
        if (p < 1) requestAnimationFrame(step);
      }
      el.textContent = fmt(0, d);
      requestAnimationFrame(step);
    });
  }
  var queued = false;
  window.__sgCount = run;
  new MutationObserver(function () {
    if (queued) return; queued = true;
    requestAnimationFrame(function () { queued = false; run(); });
  }).observe(document.body, {childList: true, subtree: true});
  run();
})();
</script>
"""

_NUM = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")


def countup(text):
    """Bungkus angka pertama pada teks berformat Indonesia agar dihitung naik oleh COUNTUP_JS."""
    m = _NUM.search(text)
    if not m:
        return text
    s = m.group(0)
    val = float(s.replace(".", "").replace(",", "."))
    dec = len(s.split(",")[1]) if "," in s else 0
    return f"{text[:m.start()]}<span data-count='{val}' data-dec='{dec}'>{s}</span>{text[m.end():]}"


def sparkline(values, tone="n", w=240, h=34):
    vals = [v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = [(i / (len(vals) - 1) * (w - 4) + 2, h - 4 - (v - lo) / rng * (h - 10)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"M{pts[0][0]:.1f},{h} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{pts[-1][0]:.1f},{h} Z"
    tone = tone if tone in ("bad", "ok") else "n"
    return (f"<svg class='spark t-{tone}' width='100%' height='{h}' viewBox='0 0 {w} {h}' preserveAspectRatio='none' aria-hidden='true'>"
            f"<path d='{area}' style='fill:var(--skf)' opacity='.9'/>"
            f"<polyline class='ln' points='{line}' fill='none' style='stroke:var(--sk)' stroke-width='1.8' stroke-linejoin='round' stroke-linecap='round' vector-effect='non-scaling-stroke'/>"
            f"</svg>")


def crumb_html(page, group):
    return (f"<div class='sg-crumb'><span>SutanGrill</span><span class='sep'>/</span><span>{group}</span>"
            f"<span class='sep'>/</span><b>{page}</b></div>")


def synth_chip_html():
    return ("<span class='sg-chip-synth' title='Data sintetis 1-31 Oktober 2026; pola dirancang sehingga temuan tidak dapat "
            f"digeneralisasi ke restoran nyata. Koordinat asal pelanggan bersifat pendekatan.'>{icon('db', 13)}Data sintetis</span>")


def user_html(scope):
    return (f"<span class='sg-user'><span class='av' aria-hidden='true'>MR</span><span><b>Manajer Restoran</b>"
            f"<small>{scope}</small></span></span>")


def bell_item_html(item, module):
    ok = item["level"] == "ok"
    mark = "&#10004; Aman" if ok else "&#9650; Perlu tindakan"
    return (f"<div class='bell-item {'ok' if ok else ''}'><span class='ins-name'>{mark} &middot; {item['name']}</span>"
            f"<div class='bell-title'>{item['title']}</div><div class='bell-mod'>Modul: {module}</div></div>")


def topbar(page, group, alerts, scope):
    badge = f"<i class='{'ok' if not alerts else ''}'>{alerts}</i>"
    title = f"{alerts} peringatan aktif" if alerts else "Tidak ada peringatan aktif"
    return (f"<div class='sg-top'><div class='sg-crumb'><span>SutanGrill</span><span class='sep'>/</span><span>{group}</span>"
            f"<span class='sep'>/</span><b>{page}</b></div>"
            f"<div class='sg-top-r'><span class='sg-chip-synth' title='Data sintetis 1-31 Oktober 2026; pola dirancang sehingga temuan tidak dapat digeneralisasi ke restoran nyata. Koordinat asal pelanggan bersifat pendekatan.'>{icon('db', 13)}Data sintetis</span>"
            f"<span class='sg-bell' title='{title}' aria-label='{title}'>{icon('bell', 18)}{badge}</span>"
            f"<span class='sg-user'><span class='av' aria-hidden='true'>MR</span><span><b>Manajer Restoran</b><small>{scope}</small></span></span>"
            f"</div></div>")


def sidebar_brand(logo_b64):
    return (f"<div class='sg-brand'><div class='chip'><img src='data:image/png;base64,{logo_b64}' alt='Logo SutanGrill'></div>"
            f"<div><div class='name'>SutanGrill</div><div class='tag'>Analitik Operasional</div></div></div>")


def hero(title, subtitle, pills):
    ps = "".join(f"<span class='sg-pill'>{icon(i, 14)}{t}</span>" for i, t in pills)
    return (f"<div class='sg-hero'>{hero_art()}<div class='eyebrow'>Cita Rasa Minang, Sajian Cepat Modern</div>"
            f"<h1>{title}</h1><p>{subtitle}</p><div>{ps}</div></div>")


def kpi_card(label, value_html, ico, tone="", tag=None, tag_cls="info", sub="", bar=None, spark="", delta="", delay=0):
    b = ""
    if bar is not None:
        b = f"<div class='bar {'ok' if tag_cls == 'ok' else ''}'><i style='width:{max(2, min(100, bar)):.0f}%'></i></div>"
    t = f"<span class='kpi-tag {tag_cls}'>{tag}</span>" if tag else ""
    d = f"<span class='kpi-delta' title='Rata-rata 7 hari terakhir dibanding 7 hari sebelumnya'>{delta}</span>" if delta else ""
    return (f"<div class='kpi' style='--d:{delay}ms'><div class='kpi-top'><div class='kpi-ico {tone}'>{icon(ico, 20)}</div>"
            f"<div class='kpi-label'>{label}</div></div>"
            f"<div class='kpi-mid'><div class='kpi-value'>{countup(value_html)}</div>{d}</div>{spark}{b}"
            f"<div class='kpi-foot'>{t}<span class='kpi-sub'>{sub}</span></div></div>")


def card_head(title, sub=""):
    return f"<div class='sg-card-title'>{title}</div>" + (f"<div class='sg-card-sub'>{sub}</div>" if sub else "")


def insight_panel(items, open_all=False):
    body, opened = "", False
    for i in items:
        ok = i["level"] == "ok"
        mark = "&#10004; Aman" if ok else "&#9650; Perlu tindakan"
        head = (f"<div><span class='ins-name'>{mark} &middot; {i['name']}</span>"
                f"<div class='ins-title'>{i['title']}</div></div>")
        inner = ((f"<div class='ins-detail'>{i['detail']}</div>" if i["detail"] else "")
                 + (f"<div class='ins-action'><b>Saran:</b> {i['action']}</div>" if i["action"] else ""))
        if inner:
            body += (f"<details class='ins {'ok' if ok else ''}' {'open' if not ok and (open_all or not opened) else ''}><summary>{head}"
                     f"<span class='chev'>{icon('chev', 16)}</span></summary>{inner}</details>")
            opened = opened or not ok
        else:
            body += f"<div class='ins {'ok' if ok else ''}'>{head}</div>"
    return (f"<div class='ins-wrap'><div class='ins-head0'><div class='ico'>{icon('bulb', 18)}</div>"
            f"<div><div class='sg-card-title' style='margin:0'>Panel Insight Otomatis</div>"
            f"<div class='sg-card-sub' style='margin:0'>Empat aturan bisnis, dihitung ulang dari filter aktif. Klik kartu untuk buka/tutup.</div></div></div>{body}</div>")


def mix_summary(g, colors, fmt_n, fmt_pct, fmt_idr):
    rows = "".join(f"<div class='mix-row'><span class='sw' style='background:{colors[t]}'></span><b>{t}</b>"
                   f"<span>{fmt_n(r.n)} &middot; {fmt_pct(r.share)}</span><span class='r'>rata-rata {fmt_idr(r.avg)}</span></div>"
                   for t, r in g.iterrows())
    return f"<div style='margin-top:.2rem'>{rows}</div>"


def priority_table(df, fmt_n, fmt_pct, fmt_idr):
    cls = {"Perlu tindakan": "bad", "Pantau": "mid", "Aman": "ok"}
    rows = ""
    for k, (name, r) in enumerate(df.iterrows()):
        c = cls[r.status]
        rows += (f"<tr style='animation-delay:{k * 40}ms'><td><div class='mn'>{name}</div><div class='ct'>{r.category}</div></td>"
                 f"<td class='num'>{fmt_n(r.porsi)}</td><td class='num'>{fmt_idr(r.laba)}</td><td class='num'><b>{fmt_pct(r.margin_pct)}</b></td>"
                 f"<td><div class='bar {c}' title='{fmt_pct(r.progress, 0)} dari target 56%'><i style='width:{max(2, r.progress):.0f}%'></i></div></td>"
                 f"<td><span class='st-chip {c}'>{r.status}</span></td></tr>")
    return ("<table class='sg-table'><thead><tr><th>Menu</th><th style='text-align:right'>Porsi</th><th style='text-align:right'>Laba kotor</th>"
            "<th style='text-align:right'>Margin</th><th>Progres ke 56%</th><th>Status</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>")


def ring_card(rows, fmt_num):
    radii = [86, 71, 56, 41, 26]
    arcs, legend = "", ""
    for k, (r, rad) in enumerate(zip(rows, radii)):
        circ = 2 * math.pi * rad
        prog = 0 if r["progress"] != r["progress"] else r["progress"]
        col = GR if r["ok"] else P
        arcs += (f"<circle cx='100' cy='100' r='{rad}' fill='none' style='stroke:var(--sg-ring-track)' stroke-width='10'/>"
                 f"<circle class='ring-arc' style='--d:{k * 60}ms' cx='100' cy='100' r='{rad}' fill='none' stroke='{col}' stroke-width='10' "
                 f"stroke-linecap='round' stroke-dasharray='{circ * prog / 100:.1f} {circ:.1f}'/>"
                 f"<text class='ring-lbl' style='--d:{k * 60 + 300}ms' x='100' y='{100 - rad + 3.2:.1f}' text-anchor='middle'>{k + 1}</text>")
        st = "ok" if r["ok"] else "bad"
        v = "-" if r["value"] != r["value"] else fmt_num(r["value"]) + r["unit"]
        legend += (f"<div class='ring-item'><span class='ring-no {st}'>{k + 1}</span>"
                   f"<div><div class='ring-name'>{r['name']}</div><div class='ring-note'>{r['note']}</div></div>"
                   f"<div class='ring-val'>{v}<small>{'Tercapai' if r['ok'] else f'{fmt_num(prog, 0)}% dari target'}</small></div></div>")
    svg = (f"<svg class='ring-svg' width='170' height='170' viewBox='0 0 200 200' role='img' "
           f"aria-label='Capaian lima target KPI, cincin 1 terluar'>{arcs}</svg>")
    return (f"<div class='ring-wrap'>{svg}<div class='ring-leg'>{legend}</div></div>"
            f"<div class='sg-card-sub' style='margin-top:.5rem'>Cincin 1 = terluar. Hijau = target tercapai, maroon = perlu perhatian. "
            f"Untuk KPI yang makin kecil makin baik, capaian = target dibagi nilai aktual.</div>")


def table_html(headers, rows, aligns=None, cls=""):
    """Tabel HTML sederhana bergaya SutanGrill. rows: list of list sel (HTML). aligns: 'r' untuk rata kanan."""
    aligns = aligns or [""] * len(headers)
    th = "".join(f"<th{' style=\'text-align:right\'' if a == 'r' else ''}>{h}</th>" for h, a in zip(headers, aligns))
    body = ""
    for k, r in enumerate(rows):
        tds = ""
        for c, a in zip(r, aligns):
            if isinstance(c, tuple):  # (isi, kelas tambahan)
                c, extra = c
            else:
                extra = ""
            tds += f"<td class='{('num ' if a == 'r' else '') + extra}'>{c}</td>"
        body += f"<tr style='animation-delay:{min(k, 12) * 30}ms'>{tds}</tr>"
    if not rows:
        body = f"<tr><td colspan='{len(headers)}' style='color:{TXT2}'>Tidak ada data untuk pilihan filter ini.</td></tr>"
    return f"<table class='sg-table {cls}'><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def mini_bar(value, cap, tone="bad"):
    w = 0 if value != value else max(2, min(100, value / cap * 100))
    return f"<div class='bar {tone}' style='margin:0;min-width:70px'><i style='width:{w:.0f}%'></i></div>"


def stat_tiles(items):
    """items: list of (ikon, angka, label)."""
    out = "".join(f"<div class='tile' style='--d:{k * 50}ms'><div class='kpi-ico n'>{icon(ic, 20)}</div>"
                  f"<div><b>{countup(v)}</b><span>{lab}</span></div></div>" for k, (ic, v, lab) in enumerate(items))
    return f"<div class='tiles'>{out}</div>"
