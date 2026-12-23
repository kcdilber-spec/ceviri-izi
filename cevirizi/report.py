"""Markdown raporu ve yerel, yan yana inceleme sayfası."""
import json
import re
from html import escape
from urllib.parse import urlsplit

from .model import EFFECTS
from .store import DECISIONS

def safe_url(value):
    """Yalnız boşluksuz, kimlik bilgisi taşımayan http(s) adresi bağlantı olur."""
    if not isinstance(value, str) or not value or any(c <= " " or c == "\x7f" for c in value):
        return None
    try:
        parts = urlsplit(value)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc or "@" in parts.netloc:
        return None
    return value

def md(value):
    """Belge ve kullanıcı metni Markdown/HTML biçimlendirmesi ya da bağlantı üretemez."""
    text = str(value).replace("\r", " ").replace("\n", " ")
    return re.sub(r"([\\`*\[\]<>|])", r"\\\1", text)

def md_url(value):
    if not value:
        return "URL yok"
    if not safe_url(value):
        return "URL (bağlantı yapılmadı): " + md(value)
    target = re.sub(r"[()<>\"`|\\]", lambda m: "%%%02X" % ord(m.group()), value)
    return f"[{md(value)}]({target})"

def pages(a):
    parts = [f"basılı s. {a['page_printed']}" if a["page_printed"] else "",
             f"dijital s. {a['page_digital']}" if a["page_digital"] else "",
             f"sayfa (türü belirtilmemiş): {a['page']}" if a["page"] and not (a["page_printed"] or a["page_digital"]) else ""]
    return "; ".join(p for p in parts if p) or "sayfa belirtilmemiş"

def markdown(project, result):
    out = [f"# {md(result['title'])}", "",
           f"Bağlam kipi: **{result['context_mode']}**", "",
           f"Yazılım {result['software_version']} · kural {result['rule_version']} · model: {result['model_version']}",
           f"Proje özeti: `{result['project_digest']}`", "",
           "Amaç: {purpose} · Okur: {audience} · Tür: {genre} · Dönem: {period}".format(
               **{k: md(v) for k, v in result["brief"].items()}),
           "", result["note"], ""]
    out += [f"> Uyarı: {w}" for w in result["warnings"]]
    out += ["", "## Metinler (yan yana)", "", "| Hizalama | Kaynak | Hedef |", "|---|---|---|"]

    def cell(ids):
        return "<br>".join(md(project["segments"][s]["text"]) for s in ids) or "—"
    out += [f"| {a['id']} ({a['shape']}) | {cell(a['source'])} | {cell(a['target'])} |"
            for a in result["alignments"]]
    out += ["", "## Belgeler ve kaynaklar", ""]
    out += [f"- {d['side']} · {md(d['id'])}: {md(d['edition'])}; konum: {md(d['locator'])}; tür: {d['kind']}; "
            f"{md_url(d.get('url', ''))}" for d in project["documents"].values()]
    out += ["", "Bağlantının açılması tarihî doğruluk anlamına gelmez.", ""]
    out += ["", "## Kartlar", ""]
    if not result["cards"]:
        out += ["Aday bulunamadı. Bu, sorun olmadığı anlamına gelmez.", ""]
    for c in result["cards"]:
        out += [f"### {c['dimension']} — {c['effect']} ({c['origin']})",
                f"- Kart: `{c['card_id']}` · hizalama: {c['alignment'] or '—'} {c['alignment_shape']}",
                f"- A) Gözlenen işlem: {c['operation']} — {md(c['operation_note'])}",
                f"- B) İşlev: {md(c['function'])}",
                f"- C) İşlev etkisi: {c['effect']}",
                f"- D) Gerekçe: {md(c['reason'])}",
                f"- Kanıt durumu: {c['evidence_gate']}"]
        if c.get("relation"):
            out.append(f"- Akrabalık durumu: kaynak={c['relation']['source']}, hedef={c['relation']['target']}")
        if c["flags"]:
            out.append("- İnceleme işaretleri: " + ", ".join(c["flags"]))
        out += [f"- Alternatif okuma ({a['effect']}): {md(a['reason'])}" for a in c["alternatives"]]
        out += [f"- UYARI, sonraki bağlam ({a['side']}, {a['segment']} [{a['start']}:{a['end']}]): «{md(a['quote'])}» "
                + ("— geriye dönük kipte hesaba katıldı" if result["context_mode"] == "butun" else "— etkiye katılmadı")
                for a in c.get("later_evidence", [])]
        out.append("- Kanıt aralıkları:")
        for a in c["anchors"]:
            out.append(f"  - {a['side']} · {md(a['doc'])}/{md(a['segment'])} [{a['start']}:{a['end']}] «{md(a['quote'])}» — "
                       f"{a['kind']}; baskı: {md(a['edition'])}; konum: {md(a['locator'])}; {md(pages(a))}; "
                       f"çev. {md(a['translator'])}; rev. {md(a['revision'])}; lisans: {md(a['license'])}; "
                       f"{md_url(a['url'])}")
        history = c.get("history", [])
        out.append("- E) İnsan incelemesi: " + ("henüz yok" if not history else ""))
        out += [f"  - r{h['revision']} {h['time']} {md(h['reviewer'])}: {h['decision']}"
                f"{' / etki=' + h['effect'] if h['effect'] else ''} — {md(h['note'])}" for h in history]
        if c.get("prior_decisions_not_carried"):
            out.append(f"  - {c['prior_decisions_not_carried']} eski karar önceki metin, kural veya bağlam kipine ait; taşınmadı.")
        out.append("")
    if result.get("stale_decisions"):
        out += ["## Güncel karta bağlı olmayan eski kararlar", ""]
        out += [f"- {d['time']} {md(d['reviewer'])}: {d['decision']} — {md(d['note'])} (kart {d['card_id']})"
                for d in result["stale_decisions"]]
    return "\n".join(out) + "\n"

CSS = """
:root{color-scheme:light dark}
body{font:15px/1.5 -apple-system,system-ui,sans-serif;margin:1.5rem;max-width:80rem}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #8886;padding:.5rem;vertical-align:top;width:50%;text-align:left}
article{border:1px solid #8886;border-radius:8px;padding:.8rem;margin:.8rem 0}
article.on{border:2px solid #c60}mark{background:#fd6;color:#000}
button.sel{font:inherit;cursor:pointer}.warn{background:#c602;padding:.5rem;border-radius:6px}
dt{font-weight:600}dd{margin:0 0 .3rem 0}input,select,textarea{font:inherit;margin:.2rem 0}textarea{width:100%}
"""

JS = """
function select(id){
 const card=document.getElementById('k-'+id);
 document.querySelectorAll('article').forEach(a=>a.classList.toggle('on',a===card));
 const spans=JSON.parse(card.dataset.spans);
 document.querySelectorAll('[data-seg]').forEach(el=>{
  const text=Array.from(el.dataset.text); const on=new Array(text.length).fill(false);
  spans.filter(s=>s[0]===el.dataset.seg).forEach(s=>{for(let i=s[1];i<s[2];i++)on[i]=true});
  el.textContent=''; let i=0;
  while(i<text.length){let j=i;while(j<text.length&&on[j]===on[i])j++;
   const node=on[i]?document.createElement('mark'):document.createElement('span');
   node.textContent=text.slice(i,j).join('');el.appendChild(node);i=j}
 });
}
document.querySelectorAll('button.sel').forEach(b=>b.addEventListener('click',()=>select(b.dataset.id)));
"""

def options(values, blank=None):
    head = f'<option value="">{escape(blank)}</option>' if blank else ""
    return head + "".join(f"<option>{escape(v)}</option>" for v in values)

def html(project, result, token=None, nonce="izi", message=""):
    """token verilirse karar formu eklenir (yalnız yerel sunucu)."""
    e = escape

    def link(url):
        if safe_url(url):
            return f'<a href="{e(url)}" rel="noopener noreferrer" target="_blank">{e(url)}</a>'
        return e(url) if url else "URL yok"

    def cell(ids):
        return "".join(
            f'<p data-seg="{e(s)}" data-text="{e(project["segments"][s]["text"])}">{e(project["segments"][s]["text"])}</p>'
            for s in ids) or "<em>karşılık yok</em>"
    rows = "".join(f'<tr><td><small>{e(a["id"])} · {e(a["shape"])}</small>{cell(a["source"])}</td>'
                   f'<td><small>hedef</small>{cell(a["target"])}</td></tr>' for a in result["alignments"])
    aligned = {s for a in result["alignments"] for s in a["source"] + a["target"]}
    for sid in project["order"]:
        if sid not in aligned:
            side = project["segments"][sid]["side"]
            both = [cell([sid]), "<em>hizalanmamış</em>"]
            if side == "target":
                both.reverse()
            rows += f"<tr><td>{both[0]}</td><td>{both[1]}</td></tr>"
    cards = []
    for c in result["cards"]:
        spans = [[a["segment"], a["start"], a["end"]] for a in c["anchors"]]
        evidence = "".join(
            f"<li>{e(a['side'])} · {e(a['segment'])} [{a['start']}:{a['end']}] «{e(a['quote'])}» — "
            f"<strong>{e(a['kind'])}</strong>; baskı: {e(a['edition'])}; konum: {e(a['locator'])}; {e(pages(a))}; "
            f"çev. {e(a['translator'])}; rev. {e(a['revision'])}; lisans: {e(a['license'])}; {link(a['url'])}</li>"
            for a in c["anchors"])
        later = "".join(
            f"<li>{e(a['side'])} · {e(a['segment'])} [{a['start']}:{a['end']}] «{e(a['quote'])}»</li>"
            for a in c.get("later_evidence", []))
        if later:
            used = ("geriye dönük kipte hesaba katıldı" if result["context_mode"] == "butun" else "etkiye katılmadı")
            evidence += f"<li><strong>UYARI: sonraki bağlam kanıtı ({used})</strong><ul>{later}</ul></li>"
        history = "".join(
            f"<li>r{h['revision']} {e(h['time'])} — {e(h['reviewer'])}: <strong>{e(h['decision'])}</strong>"
            f"{' / ' + e(h['effect']) if h['effect'] else ''} — {e(h['note'])}</li>"
            for h in c.get("history", [])) or "<li>henüz karar yok</li>"
        extra = "".join(f"<dt>Alternatif okuma ({e(a['effect'])})</dt><dd>{e(a['reason'])}</dd>" for a in c["alternatives"])
        if c.get("relation"):
            extra += f"<dt>Akrabalık durumu</dt><dd>kaynak: {e(c['relation']['source'])} · hedef: {e(c['relation']['target'])}</dd>"
        if c["flags"]:
            extra += f"<dt>İnceleme işaretleri</dt><dd>{e(', '.join(c['flags']))}</dd>"
        if c.get("prior_decisions_not_carried"):
            extra += f"<dt>Uyarı</dt><dd>{c['prior_decisions_not_carried']} eski karar önceki metin, kural veya bağlam kipine ait; taşınmadı.</dd>"
        form = ""
        if token:
            form = (f'<form method="post" action="/review"><input type="hidden" name="token" value="{e(token)}">'
                    f'<input type="hidden" name="card_id" value="{c["card_id"]}">'
                    '<input name="reviewer" placeholder="İnceleyen" required> '
                    f'<select name="decision" required>{options(DECISIONS, "karar…")}</select> '
                    f'<select name="effect">{options(sorted(EFFECTS), "etki (isteğe bağlı)")}</select>'
                    '<textarea name="note" placeholder="Gerekçe" required></textarea>'
                    "<button>Kararı ekle</button></form>")
        cards.append(
            f'<article id="k-{c["card_id"]}" data-spans="{e(json.dumps(spans))}">'
            f'<button class="sel" data-id="{c["card_id"]}">Pasajı göster</button> '
            f"<strong>{e(c['dimension'])}</strong> — {e(c['effect'])} <small>({e(c['origin'])}, {c['card_id']})</small>"
            f"<dl><dt>A) Gözlenen işlem</dt><dd>{e(c['operation'])} — {e(c['operation_note'])}</dd>"
            f"<dt>B) Kültürel/anlatısal işlev</dt><dd>{e(c['function'])}</dd>"
            f"<dt>C) İşlev etkisi</dt><dd>{e(c['effect'])}</dd>"
            f"<dt>D) Gerekçe · kanıt durumu</dt><dd>{e(c['reason'])} · <strong>{e(c['evidence_gate'])}</strong></dd>{extra}</dl>"
            f"<ul>{evidence}</ul><p><strong>E) Karar geçmişi</strong></p><ul>{history}</ul>{form}</article>")
    warnings = "".join(f'<p class="warn">{e(w)}</p>' for w in result["warnings"])
    note = f'<p class="warn">{e(message)}</p>' if message else ""
    sources = "".join(
        f"<li>{e(d['side'])} · {e(d['id'])}: {e(d['edition'])}; konum: {e(d['locator'])}; {e(d['kind'])}; "
        f"{link(d.get('url', ''))}</li>" for d in project["documents"].values())
    return (
        '<!doctype html><html lang="tr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'nonce-{nonce}\'; '
        f'script-src \'nonce-{nonce}\'; form-action \'self\'">'
        f"<title>{e(result['title'])}</title><style nonce=\"{nonce}\">{CSS}</style></head><body>"
        f"<h1>{e(result['title'])}</h1>{note}"
        f"<p>Bağlam kipi: <strong>{e(result['context_mode'])}</strong></p>"
        f"<p>Amaç: {e(result['brief']['purpose'])}<br>Okur: {e(result['brief']['audience'])} · "
        f"Tür: {e(result['brief']['genre'])} · Dönem: {e(result['brief']['period'])}</p>"
        f"<p><small>{e(result['note'])} · {e(result['software_version'])} / {e(result['rule_version'])}</small></p>"
        f"{warnings}<table><tr><th>Kaynak</th><th>Çeviri</th></tr>{rows}</table>"
        f"<h2>Belgeler ve kaynaklar</h2><ul>{sources}</ul><p><small>Bağlantının açılması tarihî doğruluk anlamına gelmez.</small></p>"
        f"<h2>Kartlar ({len(cards)})</h2>{''.join(cards)}"
        f'<script nonce="{nonce}">{JS}</script></body></html>')


CSV_FIELDS = ("card_id", "alignment", "group", "dimension", "operation", "effect", "function", "reason",
              "source_quotes", "target_quotes", "flags", "evidence_gate", "last_decision", "last_reviewer",
              "rule_version", "software_version")

def _cell(value):
    """Tablo programının formül sanabileceği hücreleri başına ' koyarak metin olarak işaretler."""
    value = str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value

def csv_text(result):
    """Kartları tablo programında kodlamak için CSV olarak verir (her kart bir satır)."""
    import csv, io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n")
    w.writeheader()
    for c in result["cards"]:
        quotes = lambda side: " | ".join(a["quote"] for a in c.get("anchors", []) if a.get("side") == side)
        last = (c.get("history") or [{}])[-1]
        row = {"card_id": c.get("card_id", ""), "alignment": c.get("alignment", ""), "group": c.get("group", ""),
               "dimension": c.get("dimension", ""), "operation": c.get("operation", ""),
               "effect": c.get("effect", ""), "function": c.get("function", ""), "reason": c.get("reason", ""),
               "source_quotes": quotes("source"), "target_quotes": quotes("target"),
               "flags": " | ".join(map(str, c.get("flags", []))), "evidence_gate": c.get("evidence_gate", ""),
               "last_decision": last.get("decision", ""), "last_reviewer": last.get("reviewer", ""),
               "rule_version": c.get("rule_version", ""), "software_version": c.get("software_version", "")}
        w.writerow({k: _cell(v) for k, v in row.items()})
    return buf.getvalue()
