"""ui.py - elemen tampilan SutanGrill (CSS, ikon SVG, komponen HTML). Tanpa logika data."""
from core import BRAND

P, G, GR, N, BG, M, GRID = (BRAND[k] for k in ("primary", "secondary", "success", "neutral", "bg", "muted", "grid"))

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
}


def icon(name, size=20, color="currentColor", sw=1.8):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_I[name]}</svg>')


# Motif gonjong + kisi panggangan untuk banner (SVG, garis tipis)
def hero_art():
    lines = "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="200" />' for x in range(0, 460, 22))
    return (f'<svg class="sg-art" viewBox="0 0 460 200" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">'
            f'<g stroke="{G}" stroke-width="1" opacity=".22">{lines}</g>'
            f'<g fill="none" stroke="{G}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M40 180 C120 170 160 120 175 40 C190 110 215 150 230 150 C245 150 270 110 285 40 C300 120 340 170 420 180" opacity=".95"/>'
            f'<path d="M80 180 C140 172 170 135 182 80 C195 130 215 160 230 160 C245 160 265 130 278 80 C290 135 320 172 380 180" opacity=".5"/>'
            f'</g></svg>')


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input {{ font-family:'Plus Jakarta Sans','Segoe UI',Arial,sans-serif; }}
.stApp {{ background:{BG}; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:1.6rem; padding-bottom:2rem; max-width:1480px; }}
h1,h2,h3,.sg-serif {{ font-family:'Fraunces',Georgia,serif !important; color:{N}; letter-spacing:-.01em; }}

/* ---------- sidebar gelap ---------- */
section[data-testid="stSidebar"] {{ background:{N}; border-right:none; }}
section[data-testid="stSidebar"] > div {{ padding-top:.4rem; }}
section[data-testid="stSidebar"] * {{ color:#EDE6DA; }}
.sg-brand {{ display:flex; align-items:center; gap:.7rem; padding:.2rem .2rem 1rem; border-bottom:1px solid rgba(255,255,255,.10); margin-bottom:1rem; }}
.sg-brand .chip {{ background:{BG}; border-radius:14px; width:52px; height:52px; display:flex; align-items:center; justify-content:center; flex:none; }}
.sg-brand .chip img {{ width:42px; height:42px; object-fit:contain; }}
.sg-brand .name {{ font-family:'Fraunces',serif; font-weight:700; font-size:1.3rem; color:#FFFFFF !important; line-height:1.1; }}
.sg-brand .tag {{ font-size:.68rem; color:#C9BFB0 !important; letter-spacing:.03em; }}
.sg-navlabel {{ font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:#A79E91 !important; margin:.2rem 0 .5rem .3rem; }}
/* radio menjadi menu */
section[data-testid="stSidebar"] div[role="radiogroup"] {{ gap:.3rem; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > div {{ width:100%; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {{ background:transparent; border-radius:12px; padding:.62rem .8rem; margin:0; width:100%;
   border-left:4px solid transparent; cursor:pointer; box-sizing:border-box; display:flex; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div {{ width:100%; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {{ background:rgba(255,255,255,.08); }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {{ display:none; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {{ font-size:.95rem; font-weight:500; margin:0; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {{ background:{P}; border-left-color:{G}; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {{ color:#FFFFFF !important; font-weight:700; }}
.sg-side-foot {{ margin-top:2rem; padding:.8rem .9rem; border-radius:12px; background:rgba(255,255,255,.06); font-size:.74rem; line-height:1.45; color:#C9BFB0 !important; }}
.sg-side-foot b {{ color:#FFFFFF !important; }}

/* ---------- banner ---------- */
.sg-hero {{ position:relative; overflow:hidden; background:{P}; border-radius:20px; padding:1.5rem 1.8rem 1.4rem; margin-bottom:1rem; color:#FFF; }}
.sg-hero .sg-art {{ position:absolute; right:0; top:0; height:100%; width:55%; pointer-events:none; }}
.sg-hero .eyebrow {{ font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; color:#F6DDB8; font-weight:600; }}
.sg-hero h1 {{ color:#FFFFFF !important; font-size:1.95rem; margin:.25rem 0 .2rem; line-height:1.15; }}
.sg-hero p {{ color:#F8E9E3; margin:0 0 .9rem; font-size:.95rem; max-width:560px; }}
.sg-pill {{ display:inline-flex; align-items:center; gap:.4rem; background:rgba(250,246,240,.14); border:1px solid rgba(250,246,240,.35);
   border-radius:999px; padding:.32rem .8rem; font-size:.78rem; margin-right:.4rem; color:#FFF; }}
.sg-pill svg {{ stroke:#F6DDB8; }}

/* ---------- filter bar ---------- */
div[data-testid="stHorizontalBlock"]:has(.sg-filter-mark) {{ background:#FFFFFF; border:1px solid {GRID}; border-radius:16px; padding:.7rem 1rem .2rem; margin-bottom:1rem; }}
.sg-filter-mark {{ display:none; }}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{ border-radius:10px !important; background:{BG} !important; border-color:{GRID} !important; }}
div[data-baseweb="tag"] {{ background:{P} !important; border-radius:8px !important; }}
div[data-baseweb="tag"] span {{ color:#FFF !important; }}
label[data-testid="stWidgetLabel"] p {{ font-size:.74rem; font-weight:600; letter-spacing:.03em; text-transform:uppercase; color:{M}; }}

/* ---------- kartu ---------- */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] .sg-card-mark),
div.st-key-card_wrap {{ }}
div[class*="st-key-card"] {{ background:#FFFFFF; border:1px solid {GRID}; border-radius:16px; padding:.9rem 1rem .5rem; box-shadow:none; }}
.sg-card-title {{ font-family:'Fraunces',serif; font-weight:700; font-size:1.08rem; color:{N}; margin:0 0 .1rem; }}
.sg-card-sub {{ font-size:.78rem; color:{M}; margin-bottom:.4rem; }}
h2.sg-sec {{ font-size:1.25rem; margin:.4rem 0 .6rem; }}

.kpi {{ background:#FFF; border:1px solid {GRID}; border-radius:16px; padding:.95rem 1rem .85rem; margin-bottom:.8rem; min-height:158px; display:flex; flex-direction:column; }}
.kpi-top {{ display:flex; align-items:center; gap:.6rem; }}
.kpi-ico {{ width:38px; height:38px; border-radius:11px; display:flex; align-items:center; justify-content:center; flex:none; background:#F3E4E0; color:{P}; }}
.kpi-ico.g {{ background:#FBEBD6; color:#8A4B0B; }} .kpi-ico.s {{ background:#DDEBDF; color:{GR}; }} .kpi-ico.n {{ background:#E9E5DE; color:{N}; }}
.kpi-label {{ font-size:.78rem; font-weight:600; color:{M}; line-height:1.2; }}
.kpi-value {{ font-weight:700; font-size:1.75rem; color:{N}; line-height:1.2; margin:.55rem 0 .25rem; }}
.kpi-value small {{ font-size:.85rem; font-weight:500; color:{M}; }}
.kpi-foot {{ margin-top:auto; min-height:26px; display:flex; align-items:center; justify-content:space-between; gap:.4rem; flex-wrap:wrap; }}
.kpi-tag {{ font-size:.7rem; font-weight:700; padding:.16rem .55rem; border-radius:999px; white-space:nowrap; }}
.kpi-tag.ok {{ background:#DDEBDF; color:{GR}; }} .kpi-tag.bad {{ background:#F3E4E0; color:{P}; }} .kpi-tag.info {{ background:#ECE7DF; color:{N}; }}
.kpi-sub {{ font-size:.72rem; color:{M}; }}
.bar {{ height:6px; background:#EEE7DC; border-radius:99px; overflow:hidden; margin:.1rem 0 .4rem; }}
.bar > i {{ display:block; height:100%; border-radius:99px; background:{P}; }} .bar.ok > i {{ background:{GR}; }}

/* ---------- insight ---------- */
.ins-wrap {{ background:#FFFFFF; border:1px solid {GRID}; border-radius:16px; padding:1rem 1.1rem .5rem; }}
.ins-head0 {{ display:flex; align-items:center; gap:.5rem; margin-bottom:.7rem; }}
.ins-head0 .ico {{ width:34px; height:34px; border-radius:10px; background:#FBEBD6; color:#8A4B0B; display:flex; align-items:center; justify-content:center; }}
.ins {{ background:{BG}; border-radius:12px; padding:.65rem .8rem; margin-bottom:.6rem; border-left:5px solid {P}; }}
.ins.ok {{ border-left-color:{GR}; }}
.ins-name {{ display:inline-block; font-size:.66rem; font-weight:700; letter-spacing:.05em; text-transform:uppercase; color:{P}; background:#F3E4E0; padding:.1rem .5rem; border-radius:999px; }}
.ins.ok .ins-name {{ color:{GR}; background:#DDEBDF; }}
.ins-title {{ font-weight:700; font-size:.92rem; color:{N}; margin-top:.3rem; }}
.ins-detail {{ font-size:.8rem; margin-top:.15rem; color:#4A4446; }}
.ins-action {{ font-size:.78rem; margin-top:.4rem; padding:.35rem .6rem; background:{N}; color:#FFF !important; border-radius:8px; display:block; }}
.ins-action b {{ color:{G} !important; }}

/* status & download */
.sg-chip {{ display:inline-block; font-size:.72rem; font-weight:700; padding:.15rem .6rem; border-radius:999px; }}
div[data-testid="stDownloadButton"] button {{ border-radius:10px; border:1px solid {P}; color:{P}; background:#FFF; font-weight:600; }}
div[data-testid="stDownloadButton"] button:hover {{ background:{P}; color:#FFF; }}
</style>
"""


def sidebar_brand(logo_b64):
    return (f"<div class='sg-brand'><div class='chip'><img src='data:image/png;base64,{logo_b64}' alt='Logo SutanGrill'></div>"
            f"<div><div class='name'>SutanGrill</div><div class='tag'>Analitik Operasional</div></div></div>"
            f"<div class='sg-navlabel'>Modul</div>")


def hero(title, subtitle, pills):
    ps = "".join(f"<span class='sg-pill'>{icon(i, 14)}{t}</span>" for i, t in pills)
    return (f"<div class='sg-hero'>{hero_art()}<div class='eyebrow'>Cita Rasa Minang, Sajian Cepat Modern</div>"
            f"<h1>{title}</h1><p>{subtitle}</p><div>{ps}</div></div>")


def kpi_card(label, value_html, ico, tone="", tag=None, tag_cls="info", sub="", bar=None):
    b = ""
    if bar is not None:
        b = f"<div class='bar {'ok' if tag_cls == 'ok' else ''}'><i style='width:{max(2, min(100, bar)):.0f}%'></i></div>"
    t = f"<span class='kpi-tag {tag_cls}'>{tag}</span>" if tag else ""
    return (f"<div class='kpi'><div class='kpi-top'><div class='kpi-ico {tone}'>{icon(ico, 20)}</div><div class='kpi-label'>{label}</div></div>"
            f"<div class='kpi-value'>{value_html}</div>{b}<div class='kpi-foot'>{t}<span class='kpi-sub'>{sub}</span></div></div>")


def insight_panel(items):
    body = ""
    for i in items:
        ok = i["level"] == "ok"
        mark = "&#10004; Aman" if ok else "&#9650; Perlu tindakan"
        body += (f"<div class='ins {'ok' if ok else ''}'><span class='ins-name'>{mark} &middot; {i['name']}</span>"
                 f"<div class='ins-title'>{i['title']}</div>"
                 + (f"<div class='ins-detail'>{i['detail']}</div>" if i["detail"] else "")
                 + (f"<div class='ins-action'><b>Saran:</b> {i['action']}</div>" if i["action"] else "") + "</div>")
    return (f"<div class='ins-wrap'><div class='ins-head0'><div class='ico'>{icon('bulb', 18)}</div>"
            f"<div><div class='sg-card-title' style='margin:0'>Panel Insight Otomatis</div>"
            f"<div class='sg-card-sub' style='margin:0'>Aturan: margin, keterlambatan, stok, pemborosan</div></div></div>{body}</div>")
