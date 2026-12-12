#!/usr/bin/env python3
"""Off-Grid Solar Atlas static site generator.

  python3 build.py          build data.csv into dist/
  python3 build.py --ping   build, then submit all URLs to IndexNow (run AFTER deploying)
"""
import csv
import datetime
import json
import os
import random
import sys
import urllib.request

SITE_URL = "https://offgrid-solar-atlas.netlify.app"
INDEXNOW_KEY = "8e3ce05883da491994ee94584ac8fb3a"
SITE_NAME = "Off-Grid Solar Atlas"

# Set to True ONLY if rating/review_count are genuine reviews collected from real
# users of this site. Invented or copied ratings break Google's review rules and
# consumer protection law.
SHOW_RATINGS = False

COLUMNS = (
    "slug title h1_heading meta_description category sub_category region_state_name "
    "country_name continent_region peak_sun_hours grid_rate_per_kwh kit_capacity_label "
    "battery_kwh solar_wattage_w buyer_scenario msrp_retail_price standard_online_price "
    "partner_discounted_price instant_savings_usd savings_percent tax_credit_rebate_usd "
    "net_cost_after_rebate payback_period_years ten_year_bill_savings_usd "
    "battery_chemistry_cycles ac_inverter_output_w recharge_time_hours top_solar_brand "
    "warranty_years rating review_count daily_check_count unique_data_insight faq_q1 "
    "faq_a1 faq_q2 faq_a2 faq_q3 faq_a3 faq_q4 faq_a4 affiliate_deep_link"
).split()

OUT = "dist"
STATIC_PAGES = ("about", "methodology", "privacy", "contact")
RESERVED = set(STATIC_PAGES) | {"index", "ai-index"}
SAFE = set("abcdefghijklmnopqrstuvwxyz0123456789-_")

CSS = """*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,sans-serif;background:#f6f8f7;color:#14211c;padding-bottom:82px}
a{color:#0a6b47}main,header,footer{max-width:860px;margin:auto;padding:12px 16px}header a{font-weight:800;text-decoration:none}
h1{font-size:1.65rem;line-height:1.2;margin:.5em 0}h2{font-size:1.25rem;margin-top:1.6em}
.live{background:#e5f7ee;font-size:.85rem;text-align:center;padding:7px 12px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#12a150;margin-right:7px;animation:p 1.6s infinite}
@keyframes p{50%{opacity:.3}}
.card{background:#fff;border:1px solid #d5e0da;border-radius:12px;padding:16px;margin:14px 0}
.deal{background:#0d2b20;color:#fff;border:0}.deal s{opacity:.7;margin-right:10px}
.price{font-size:2.3rem;font-weight:800;color:#ffd34d}
.badge{display:inline-block;background:#fff;color:#0d2b20;border-radius:6px;padding:4px 9px;font-weight:700;font-size:.9rem}
.cta{display:block;text-align:center;background:#c2410c;color:#fff;font-weight:800;text-decoration:none;border:0;border-radius:9px;padding:14px;margin:12px 0;animation:g 2s infinite}
@keyframes g{50%{box-shadow:0 0 0 7px rgba(194,65,12,.25)}}
.out{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;text-align:center}.out b{display:block;font-size:1.3rem}
input[type=range],input[type=search]{width:100%}input,textarea{font:inherit;padding:8px}textarea{width:100%}
table{width:100%;border-collapse:collapse;background:#fff}th,td{text-align:left;padding:9px;border:1px solid #d5e0da;vertical-align:top}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}.grid a{background:#fff;border:1px solid #d5e0da;border-radius:9px;padding:11px}
.small{font-size:.82rem;opacity:.8}footer{border-top:1px solid #d5e0da;margin-top:30px}
.bar{position:fixed;bottom:0;left:0;right:0;background:#fff;border-top:1px solid #d5e0da;padding:8px 12px calc(8px + env(safe-area-inset-bottom));display:flex;gap:10px;align-items:center;justify-content:center;z-index:5}
.bar .cta{margin:0;padding:11px 16px}
dialog{border:0;border-radius:14px;max-width:360px;padding:20px}dialog::backdrop{background:rgba(0,0,0,.55)}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}"""

DATE_JS = """<script>var d=document.getElementById('today');if(d)d.textContent=new Date().toLocaleDateString('en-US',{year:'numeric',month:'long',day:'numeric'})</script>"""

CALC_JS = """<script>(function(){var c=document.getElementById('calc');if(!c)return;
var $=function(i){return document.getElementById(i)},price=+c.dataset.price,rebate=+c.dataset.rebate,kwh=+c.dataset.kwh,rate=+c.dataset.rate;
var f=function(n){return '$'+Math.round(n).toLocaleString('en-US')};
function run(){var bill=+$('bill').value,t=$('reb'),net=price-(t&&t.checked?rebate:0),m=Math.min(bill,kwh*rate);
$('bv').textContent=f(bill);$('net').textContent=f(net);
$('pay').textContent=m>0?(net/(m*12)).toFixed(1)+' yrs':'n/a';$('ten').textContent=f(m*120)}
c.addEventListener('input',run);run()})();
(function(){var p=document.getElementById('exit');if(!p||!p.showModal)return;var k='exitSeen';
function show(){try{if(sessionStorage.getItem(k))return;sessionStorage.setItem(k,'1')}catch(e){if(p.dataset.s)return}p.dataset.s=1;p.showModal()}
document.addEventListener('mouseout',function(e){if(!e.relatedTarget&&e.clientY<=0)show()});
if(matchMedia('(pointer:coarse)').matches)setTimeout(show,45000)})()</script>"""

SEARCH_JS = """<script>(function(){var q=document.getElementById('q'),r=document.getElementById('res'),data;
function load(){return data||(data=fetch('/search.json').then(function(x){return x.json()}))}
q.addEventListener('focus',load);
q.addEventListener('input',function(){var v=q.value.trim().toLowerCase();load().then(function(a){r.textContent='';if(v.length<2)return;
var n=0;for(var i=0;i<a.length&&n<30;i++){if((a[i][1]+' '+a[i][2]).toLowerCase().indexOf(v)>-1){var l=document.createElement('a');l.href='/'+a[i][0]+'.html';l.textContent=a[i][1];r.appendChild(l);n++}}
if(!n)r.textContent='No matching kits.'})})})()</script>"""


def esc(value):
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))


def num(value):
    try:
        n = float(str(value).replace("$", "").replace(",", "").replace("%", "").strip())
        return n if n == n and abs(n) != float("inf") else 0.0
    except ValueError:
        return 0.0


def money(value):
    return "${:,.0f}".format(num(value))


def slugify(text):
    out = "".join(ch if ch in SAFE else "-" for ch in text.lower())
    return "-".join(p for p in out.split("-") if p) or "general"


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)


def url_of(name):
    return SITE_URL + "/" if name == "index.html" else SITE_URL + "/" + name


def ld(graph):
    data = {"@context": "https://schema.org", "@graph": graph}
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>")


def crumbs(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
        for i, (n, u) in enumerate(items)]}


def page(name, title, description, body, modified, schema="", extra=""):
    url = url_of(name)
    nav = " · ".join('<a href="/{}.html">{}</a>'.format(p, p.title()) for p in STATIC_PAGES)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>{t}</title><meta name=\"description\" content=\"{d}\">"
        '<link rel="canonical" href="{u}">'
        '<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">'
        '<meta name="last-modified" content="{m}">'
        '<meta property="og:type" content="website"><meta property="og:site_name" content="{s}">'
        '<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">'
        '<meta property="og:url" content="{u}">'
        '<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{t}">'
        '<meta name="twitter:description" content="{d}">'
        "<style>{css}</style>{schema}</head><body>"
        '<header><a href="/">☀️ {s}</a></header><main>{body}</main>'
        "<footer class=\"small\"><p><b>{s}</b>: solar and battery cost estimates. We may earn a "
        "commission from partner links, at no extra cost to you. Estimates are not quotes, or tax, "
        "legal or electrical advice. Confirm price, stock, incentives and installation rules "
        "before buying.</p><p>{nav} · <a href=\"/ai-index.html\">Calculator index</a></p></footer>"
        "{extra}</body></html>"
    ).format(t=esc(title), d=esc(description), u=esc(url), m=modified, s=esc(SITE_NAME),
             css=CSS, schema=schema, body=body, nav=nav, extra=extra)


def prepare(row):
    """Derive the figures shown on a page. Removes the ended US federal 30% credit."""
    price = num(row["partner_discounted_price"])
    rebate = num(row["tax_credit_rebate_usd"])
    us = row["country_name"].strip().lower() in ("united states", "usa", "us", "united states of america")
    bases = [num(row[c]) for c in ("msrp_retail_price", "standard_online_price", "partner_discounted_price")]
    federal = us and rebate > 0 and any(b > 0 and abs(rebate / b - 0.30) < 0.005 for b in bases)
    ten = num(row["ten_year_bill_savings_usd"])
    if federal:
        rebate = 0.0
        net = price
        payback = price / (ten / 10) if ten > 0 else 0
    else:
        net = num(row["net_cost_after_rebate"]) or max(price - rebate, 0)
        payback = num(row["payback_period_years"])
    link = row["affiliate_deep_link"].strip()
    row.update(_price=price, _rebate=rebate, _us=us, _federal=federal, _net=net,
               _payback="{:.1f} years".format(payback) if payback > 0 else "n/a",
               _link=link if link.lower().startswith(("https://", "http://")) else "",
               _cat=slugify(row["category"]))
    return row


def load():
    with open("data.csv", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit("data.csv is missing columns: " + ", ".join(missing))
        rows, seen = [], set()
        for line, row in enumerate(reader, 2):
            row = {c: (row[c] or "").strip() for c in COLUMNS}
            slug = row["slug"]
            if (not slug or set(slug) - SAFE or slug in seen or slug in RESERVED
                    or slug.startswith(("category-", "sitemap"))):
                sys.exit("Line {}: invalid, reserved or duplicate slug '{}' (use a-z 0-9 - _)".format(line, slug))
            seen.add(slug)
            rows.append(prepare(row))
    if not rows:
        sys.exit("data.csv has no rows")
    return rows


def related_links(i, rows, groups, position):
    """10 links: 4 ring neighbours in the category (no orphans) plus 6 stable picks."""
    row = rows[i]
    group = groups[row["_cat"]]
    picks = []

    def add(j):
        if j != i and j not in picks and len(picks) < 10:
            picks.append(j)

    for step in range(1, 5):
        add(group[(position[i] + step) % len(group)])
    rng = random.Random(row["slug"])
    for pool in (group, range(len(rows))):
        for j in rng.sample(pool, min(20, len(pool))):
            add(j)
    return "".join(link_to(rows[j]) for j in picks)


def link_to(row):
    return '<a href="/{}.html">{}</a>'.format(row["slug"], esc(row["h1_heading"] or row["title"]))


def cta(row, label="Claim Bundle Discount &amp; Check Kit Stock →"):
    if not row["_link"]:
        return ""
    return ('<a class="cta" href="{}" target="_blank" rel="nofollow sponsored noopener">{}</a>'
            .format(esc(row["_link"]), label))


def landing(row, related, today, modified):
    name = row["slug"] + ".html"
    cat_url = "category-{}.html".format(row["_cat"])
    price, rebate = row["_price"], row["_rebate"]
    rate = num(row["grid_rate_per_kwh"])
    kwh = num(row["solar_wattage_w"]) / 1000 * num(row["peak_sun_hours"]) * 30 * 0.8
    monthly = min(150, kwh * rate)
    start_net = price - rebate
    faqs = [(row["faq_q%d" % n], row["faq_a%d" % n]) for n in range(1, 5)]
    faqs = [(q, a) for q, a in faqs if q and a]

    product = {"@type": "Product", "name": row["h1_heading"], "description": row["meta_description"],
               "category": row["category"], "sku": row["slug"]}
    if row["top_solar_brand"]:
        product["brand"] = {"@type": "Brand", "name": row["top_solar_brand"]}
    if price > 0:
        product["offers"] = {"@type": "Offer", "priceCurrency": "USD", "price": "%.2f" % price,
                             "priceValidUntil": "2026-12-31", "url": url_of(name)}
    has_rating = SHOW_RATINGS and 1 <= num(row["rating"]) <= 5 and num(row["review_count"]) >= 1
    if has_rating:
        product["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": num(row["rating"]),
                                      "reviewCount": int(num(row["review_count"]))}
    graph = [product, crumbs([("Home", SITE_URL + "/"), (row["category"], url_of(cat_url)),
                              (row["h1_heading"], url_of(name))])]
    if faqs:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs]})

    if rebate > 0:
        toggle = ('<p><label><input type="checkbox" id="reb" checked> Subtract listed incentive of {} '
                  "(uncheck for before-rebate cost; check you qualify)</label></p>").format(money(rebate))
    else:
        toggle = ""
    note = ('<p class="small">The 30% federal residential clean energy credit is not available for '
            "purchases after December 31, 2025, so it is not subtracted here.</p>") if row["_us"] else ""

    old = "".join("<s>{} {}</s>".format(label, money(row[col])) for label, col in
                  (("MSRP", "msrp_retail_price"), ("Online", "standard_online_price"))
                  if num(row[col]) > price)
    save = ""
    if num(row["instant_savings_usd"]) > 0:
        save = "Save {:g}% ({}) • ".format(num(row["savings_percent"]), money(row["instant_savings_usd"]))

    specs = [
        ("Top solar brand", row["top_solar_brand"]), ("Battery capacity", row["battery_kwh"] + " kWh"),
        ("Solar array", row["solar_wattage_w"] + " W"), ("AC inverter output", row["ac_inverter_output_w"] + " W"),
        ("Battery chemistry / cycles", row["battery_chemistry_cycles"]),
        ("Recharge time", row["recharge_time_hours"] + " hours"), ("Peak sun hours", row["peak_sun_hours"] + " per day"),
        ("Grid rate", "$" + row["grid_rate_per_kwh"].lstrip("$") + " per kWh"), ("Listed payback estimate", row["_payback"]),
        ("Listed 10-year bill savings", money(row["ten_year_bill_savings_usd"])),
        ("Warranty", row["warranty_years"] + " years")]
    if has_rating:
        specs.append(("User rating", "{} / 5 ({} reviews)".format(row["rating"], row["review_count"])))

    body = [
        '<p class="small"><a href="/">Home</a> › <a href="/{}">{}</a></p>'.format(cat_url, esc(row["category"])),
        "<h1>{}</h1>".format(esc(row["h1_heading"])),
        "<p>{}</p>".format(esc(" · ".join(x for x in (
            row["kit_capacity_label"], row["sub_category"], row["buyer_scenario"],
            row["region_state_name"], row["country_name"], row["continent_region"]) if x))),
        '<section class="card" id="calc" data-price="{}" data-rebate="{}" data-kwh="{}" data-rate="{}">'
        .format(price, rebate, round(kwh, 2), rate),
        "<b>Solar &amp; battery ROI calculator</b>",
        '<p><label for="bill">Monthly electric bill: <b id="bv">$150</b></label>'
        '<input type="range" id="bill" min="80" max="600" step="10" value="150"></p>', toggle,
        '<div class="out"><div>Net cost<b id="net">{}</b></div><div>Payback<b id="pay">{}</b></div>'
        '<div>10-year savings<b id="ten">{}</b></div></div>'.format(
            money(start_net), "%.1f yrs" % (start_net / (monthly * 12)) if monthly > 0 else "n/a",
            money(monthly * 120)),
        '<p class="small">Estimate: 80% system efficiency, flat grid rate, savings capped at your bill. '
        'Excludes installation, financing and degradation. <a href="/methodology.html">Method</a></p>',
        note, "</section>",
        '<section class="card deal" id="deal">{}<div>Partner price</div><div class="price">{}</div>'
        '<span class="badge">{}Net After Rebate: {}</span>{}'
        '<div class="small">Sponsored link: we may earn a commission. Price and stock can change; '
        "confirm at checkout.</div></section>".format(
            old, money(price), save, money(row["_net"]), cta(row)),
        "<h2>Solar &amp; battery specs</h2><table>",
        "".join('<tr><th scope="row">{}</th><td>{}</td></tr>'.format(k, esc(v)) for k, v in specs),
        "</table>",
    ]
    if row["unique_data_insight"]:
        body.append("<h2>Data insight</h2><p>{}</p>".format(esc(row["unique_data_insight"])))
    if faqs:
        body.append("<h2>FAQ</h2>" + "".join(
            '<div class="card"><h3>{}</h3><p>{}</p></div>'.format(esc(q), esc(a)) for q, a in faqs))
    body.append('<h2>Related solar kits</h2><div class="grid">{}</div>'.format(related))

    live = ('<div class="live"><span class="dot"></span>2026 solar kit estimates · Data updated {} · '
            'Today: <span id="today">{}</span></div>').format(modified, today)
    extra = ""
    if row["_link"]:
        extra = ('<div class="bar"><b>{}</b>{}</div><dialog id="exit"><h2>Before you go</h2>'
                 "<p>Check current pricing and any state or utility incentives for this kit.</p>{}"
                 '<form method="dialog"><button>Close</button></form></dialog>').format(
                     money(price), cta(row, "Check Kit Stock →"), cta(row, "Check current price →"))
    html = page(name, row["title"], row["meta_description"], "".join(body), modified,
                ld(graph), extra + DATE_JS + CALC_JS)
    return html.replace("<header>", live + "<header>", 1)


def static_pages(modified):
    pages = {
        "about": ("About", "<p>{0} compares solar and battery kits by cost, capacity and estimated "
                  "payback. It is funded by affiliate commissions: we may be paid when you buy through "
                  "a partner link. We do not sell or install equipment.</p>".format(SITE_NAME)),
        "methodology": ("Methodology", "<p>Specs, prices and listed estimates come from our kit data file, "
                        "last updated {0}.</p><h2>Calculator</h2><p>Monthly production = array watts ÷ 1000 × "
                        "peak sun hours × 30 × 0.8. Monthly savings = the lower of your bill and production × "
                        "grid rate. Payback = net cost ÷ yearly savings. Ten-year savings = monthly savings × "
                        "120. It ignores rate changes, degradation, installation and financing.</p>"
                        "<h2>Tax credits</h2><p>The US 30% federal residential clean energy credit ended for "
                        "expenditures after December 31, 2025 and is not subtracted.</p>".format(modified)),
        "privacy": ("Privacy", "<p>This site sets no analytics or advertising cookies. It uses session "
                    "storage to avoid showing a popup twice. Our host may log IP addresses and requests. "
                    "Messages sent through the contact form are stored by our host so we can reply. "
                    "Partner sites reached through our links have their own privacy policies and may set "
                    "cookies to attribute sales.</p>"),
        "contact": ("Contact", '<p>Send corrections or questions.</p><form name="contact" method="POST" '
                    'data-netlify="true"><input type="hidden" name="form-name" value="contact">'
                    '<p><label>Email<br><input type="email" name="email" required></label></p>'
                    '<p><label>Message<br><textarea name="message" rows="5" required></textarea></label></p>'
                    '<button class="cta">Send</button></form>'),
    }
    for slug, (title, body) in pages.items():
        write(slug + ".html", page(slug + ".html", title + " | " + SITE_NAME,
                                   title + " page for " + SITE_NAME, "<h1>%s</h1>%s" % (title, body), modified))


def build():
    rows = load()
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        path = os.path.join(OUT, old)
        if os.path.isfile(path):
            os.remove(path)

    today = datetime.date.today().strftime("%B %d, %Y")
    # Real data-change date: search engines ignore lastmod values that are not accurate.
    modified = datetime.date.fromtimestamp(os.path.getmtime("data.csv")).isoformat()

    groups, position, names = {}, {}, {}
    for i, row in enumerate(rows):
        group = groups.setdefault(row["_cat"], [])
        position[i] = len(group)
        group.append(i)
        names.setdefault(row["_cat"], row["category"] or "General")

    urls = ["index.html"] + [p + ".html" for p in STATIC_PAGES] + ["ai-index.html"]

    for i, row in enumerate(rows):
        row["category"] = names[row["_cat"]]
        name = row["slug"] + ".html"
        write(name, landing(row, related_links(i, rows, groups, position), today, modified))
        urls.append(name)

    for cat, members in groups.items():
        name = "category-{}.html".format(cat)
        title = "{} Solar Kits | {}".format(names[cat], SITE_NAME)
        body = '<h1>{} solar kits</h1><p>{:,} calculators.</p><div class="grid">{}</div>'.format(
            esc(names[cat]), len(members), "".join(link_to(rows[i]) for i in members))
        write(name, page(name, title, "Compare {} {} solar kit calculators.".format(len(members), names[cat]),
                         body, modified, ld([crumbs([("Home", SITE_URL + "/"), (names[cat], url_of(name))])])))
        urls.append(name)

    best = sorted(rows, key=lambda r: num(r["ten_year_bill_savings_usd"]), reverse=True)
    cards = "".join('<a href="/category-{}.html"><b>{}</b><br>{:,} kits</a>'.format(c, esc(names[c]), len(m))
                    for c, m in sorted(groups.items()))
    home = ('<h1>Off-grid solar &amp; battery ROI calculators</h1>'
            '<p><label for="q">Search by state or region</label><input type="search" id="q" '
            'placeholder="e.g. Texas"></p><div class="grid" id="res" aria-live="polite"></div>'
            '<h2>Browse by category</h2><div class="grid">{}</div>'
            '<h2>Highest listed 10-year savings</h2><div class="grid">{}</div>').format(
                cards, "".join(link_to(r) for r in best[:90]))
    write("index.html", page("index.html", "Off-Grid Solar Kit ROI Calculators | " + SITE_NAME,
                             "Compare off-grid solar and battery kits by price, capacity and payback.",
                             home, modified, extra=SEARCH_JS))
    write("search.json", json.dumps(
        [[r["slug"], r["h1_heading"], r["region_state_name"] + " " + r["country_name"]] for r in rows],
        ensure_ascii=False, separators=(",", ":")))

    items = "".join("<li>{}: {} battery kWh, {} W solar, partner price {}, listed payback {}, "
                    "10-year savings {}. {}</li>".format(
                        link_to(r), esc(r["battery_kwh"]), esc(r["solar_wattage_w"]), money(r["_price"]),
                        r["_payback"], money(r["ten_year_bill_savings_usd"]), esc(r["region_state_name"]))
                    for r in best[:500])
    write("ai-index.html", page("ai-index.html", "Solar ROI Calculator Index | " + SITE_NAME,
                                "Summaries of 500 solar and battery ROI calculators.",
                                "<h1>Solar &amp; battery ROI calculators</h1><ol>%s</ol>" % items, modified))
    static_pages(modified)

    sitemaps = []
    for n, start in enumerate(range(0, len(urls), 1000), 1):
        entries = "".join("<url><loc>{}</loc><lastmod>{}</lastmod></url>".format(url_of(u), modified)
                          for u in urls[start:start + 1000])
        sitemaps.append("sitemap-{}.xml".format(n))
        write(sitemaps[-1], '<?xml version="1.0" encoding="UTF-8"?>'
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + entries + "</urlset>")
    write("sitemap_index.xml", '<?xml version="1.0" encoding="UTF-8"?>'
          '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join("<sitemap><loc>{}/{}</loc><lastmod>{}</lastmod></sitemap>".format(SITE_URL, s, modified)
                    for s in sitemaps) + "</sitemapindex>")

    write(INDEXNOW_KEY + ".txt", INDEXNOW_KEY)
    bots = ("*", "Googlebot", "Bingbot", "GPTBot", "PerplexityBot")
    write("robots.txt", "".join("User-agent: %s\nAllow: /\n\n" % b for b in bots)
          + "Sitemap: %s/sitemap_index.xml\n" % SITE_URL)
    write("llms.txt", "# {0}\n\n> Solar and battery kit cost and payback estimates. Affiliate-funded.\n\n"
          "## Key pages\n- [Calculator index]({1}/ai-index.html)\n- [Methodology]({1}/methodology.html)\n"
          "- [Sitemap]({1}/sitemap_index.xml)\n\n## Categories\n".format(SITE_NAME, SITE_URL)
          + "".join("- [{}]({}/category-{}.html)\n".format(names[c], SITE_URL, c) for c in sorted(groups)))

    print("Built {:,} kit pages, {:,} URLs, {} sitemaps into {}/".format(len(rows), len(urls), len(sitemaps), OUT))
    print("Removed an assumed federal 30% credit from {:,} US rows.".format(sum(r["_federal"] for r in rows)))
    text_cols = ["title", "h1_heading", "meta_description", "unique_data_insight"] + [
        "faq_%s%d" % (k, n) for k in "qa" for n in range(1, 5)]
    stale = [r["slug"] for r in rows if r["_us"] and any(
        "30%" in r[c] or "tax credit" in r[c].lower() for c in text_cols)]
    if stale:
        with open("stale_credit_rows.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(stale))
        print("WARNING: {:,} US rows mention a tax credit or '30%' in their text. "
              "Fix them before publishing (see stale_credit_rows.txt).".format(len(stale)))
    if datetime.date.today() >= datetime.date(2026, 12, 15):
        print("WARNING: Offer priceValidUntil is 2026-12-31. Update it in build.py for later prices.")
    return urls


def ping(urls):
    key_url = "{}/{}.txt".format(SITE_URL, INDEXNOW_KEY)
    try:
        with urllib.request.urlopen(key_url, timeout=30) as res:
            if res.read().decode().strip() != INDEXNOW_KEY:
                sys.exit("Key file content is wrong at " + key_url)
    except OSError as e:
        sys.exit("Key file not reachable ({}). Deploy dist/ first, then run --ping.".format(e))
    failed = 0
    for start in range(0, len(urls), 1000):
        payload = {"host": SITE_URL.split("//")[1], "key": INDEXNOW_KEY, "keyLocation": key_url,
                   "urlList": [url_of(u) for u in urls[start:start + 1000]]}
        req = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                print("Batch {}: HTTP {}".format(start // 1000 + 1, res.status))
        except OSError as e:
            failed += 1
            print("Batch {} failed: {}".format(start // 1000 + 1, e))
    if failed:
        sys.exit("{} batch(es) failed".format(failed))


if __name__ == "__main__":
    built = build()
    if "--ping" in sys.argv[1:]:
        ping(built)
