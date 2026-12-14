#!/usr/bin/env python3
"""Builds the Guaranteed Home Buyers demo into public/.

Home page, one page per Colorado city, a cities index, sitemap.xml and robots.txt.
Run: python3 build.py   (then serve public/)
"""
import json, math, shutil, html
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "public"
SITE = "https://guaranteedhomebuyers.net"
PHONE = "(720) 352-0848"
TEL = "+17203520848"
EMAIL = "info@guaranteedhomebuyers.net"
STREET = "1312 17th Street #313"

# name, lat, lon, county text, region, label side on the map (l, r, t, b)
CITIES = [
    ("Denver", 39.7392, -104.9903, "the City and County of Denver", "the Denver metro area", "t"),
    ("Aurora", 39.7294, -104.8319, "Arapahoe, Adams and Douglas counties", "the east Denver metro area", "r"),
    ("Colorado Springs", 38.8339, -104.8214, "El Paso County", "the Pikes Peak region", "l"),
    ("Lakewood", 39.7047, -105.0814, "Jefferson County", "the west Denver metro area", "b"),
    ("Thornton", 39.8680, -104.9719, "Adams County", "the north Denver metro area", "r"),
    ("Arvada", 39.8028, -105.0875, "Jefferson and Adams counties", "the northwest Denver metro area", "l"),
    ("Westminster", 39.8367, -105.0372, "Adams and Jefferson counties", "the northwest Denver metro area", "l"),
    ("Pueblo", 38.2544, -104.6091, "Pueblo County", "southern Colorado", "l"),
    ("Fort Collins", 40.5853, -105.0844, "Larimer County", "Northern Colorado", "r"),
    ("Boulder", 40.0150, -105.2705, "Boulder County", "the foothills of the Front Range", "l"),
    ("Greeley", 40.4233, -104.7091, "Weld County", "Northern Colorado", "r"),
    ("Longmont", 40.1672, -105.1019, "Boulder and Weld counties", "the northern Front Range", "r"),
    ("Loveland", 40.3978, -105.0750, "Larimer County", "Northern Colorado", "l"),
    ("Centennial", 39.5807, -104.8772, "Arapahoe County", "the south Denver metro area", "r"),
    ("Littleton", 39.6133, -105.0166, "Arapahoe, Jefferson and Douglas counties", "the south Denver metro area", "l"),
    ("Castle Rock", 39.3722, -104.8561, "Douglas County", "the area between Denver and Colorado Springs", "r"),
    ("Grand Junction", 39.0639, -108.5506, "Mesa County", "the Western Slope", "r"),
    ("Broomfield", 39.9205, -105.0867, "the City and County of Broomfield", "the area between Denver and Boulder", "l"),
    ("Highlands Ranch", 39.5539, -104.9694, "Douglas County", "the south Denver metro area", "b"),
    ("Parker", 39.5186, -104.7614, "Douglas County", "the southeast Denver metro area", "r"),
]
METRO = {"Denver", "Aurora", "Lakewood", "Thornton", "Arvada", "Westminster", "Centennial",
         "Littleton", "Broomfield", "Highlands Ranch", "Parker"}

def slug(n): return "sell-my-house-fast-" + n.lower().replace(" ", "-")
def esc(s): return html.escape(s, quote=True)

def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[1], a[2], b[1], b[2]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))

DEN = CITIES[0]
MAXD = max(km(DEN, c) for c in CITIES)

# ---------- Colorado map (the state really is a box: 37 to 41 N, 102.04 to 109.05 W) ----------
PX_LON, PX_LAT = 77.6, 100.0
def main_xy(lat, lon): return (6 + (lon + 109.05) * PX_LON, 6 + (41 - lat) * PX_LAT)
IN_X, IN_Y, IN_W, IN_H = 372, 196, 252, 214
def inset_xy(lat, lon): return (436 + (lon + 105.15) * 330, IN_Y + 14 + (39.95 - lat) * 425)

def label(x, y, side, name):
    d = {"r": (11, 4, "start"), "l": (-11, 4, "end"), "t": (0, -12, "middle"), "b": (0, 20, "middle")}[side]
    return f'<text x="{x + d[0]:.1f}" y="{y + d[1]:.1f}" text-anchor="{d[2]}">{esc(name)}</text>'

def city_node(c, x, y, here, href_prefix):
    name, side = c[0], c[5]
    d = km(DEN, c) / MAXD
    cls = "city is-here" if here == name else "city"
    return (f'<a class="{cls}" href="{href_prefix}{slug(name)}/" style="--d:{d:.3f}" aria-label="Sell my house fast in {esc(name)}">'
            f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="16"/><circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="6"/>'
            f'{label(x, y, side, name)}</a>')

def colorado_map(here=None, href_prefix="/"):
    w, h = 6 + 7.01 * PX_LON, 6 + 4 * PX_LAT
    parts = [f'<svg class="comap" viewBox="0 0 632 416" role="img" aria-labelledby="maptitle">',
             '<title id="maptitle">Map of Colorado with the cities we buy houses in. Select a city to open its page.</title>',
             f'<rect class="state" x="6" y="6" width="{w - 6:.1f}" height="{h - 6:.1f}" rx="3"/>',
             # region names only, no invented lines on the land
             '<text class="rangelabel" x="40" y="120">Western Slope</text>',
             '<text class="rangelabel" x="410" y="80">Eastern Plains</text>',
             '<text class="rangelabel" x="120" y="370">Southern Colorado</text>']
    # metro box on the main map, linked to the inset
    mx1, my1 = main_xy(39.97, -105.20); mx2, my2 = main_xy(39.48, -104.70)
    parts.append(f'<rect class="inset-link" x="{mx1:.1f}" y="{my1:.1f}" width="{mx2 - mx1:.1f}" height="{my2 - my1:.1f}"/>')
    parts.append(f'<path class="inset-link" d="M{mx2:.1f} {my2:.1f} L{IN_X:.1f} {IN_Y + 30:.1f}"/>')
    for c in CITIES:
        if c[0] in METRO:
            x, y = main_xy(c[1], c[2])
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#8C0F2C" aria-hidden="true"/>')
    for c in CITIES:
        if c[0] not in METRO:
            x, y = main_xy(c[1], c[2])
            parts.append(city_node(c, x, y, here, href_prefix))
    parts.append(f'<rect class="inset" x="{IN_X}" y="{IN_Y}" width="{IN_W}" height="{IN_H}" rx="10"/>')
    parts.append(f'<text class="inset-label" x="{IN_X + 12}" y="{IN_Y + 20}">DENVER METRO</text>')
    for c in CITIES:
        if c[0] in METRO:
            x, y = inset_xy(c[1], c[2])
            parts.append(city_node(c, x, y, here, href_prefix))
    parts.append('</svg>')
    return "".join(parts)

# ---------- shared pieces ----------
PHONE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.58a1 1 0 0 1-.25 1z"/></svg>'

def bar(home=True):
    cta = "#offer" if home else "#offer"
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="bar">
  <a class="logo" href="/" aria-label="Guaranteed Home Buyers, home"><span class="l1">Guaranteed</span><span class="l2">Home Buyers</span></a>
  <nav class="bar__links" aria-label="Main"><a href="/#how">How it works</a><a href="/colorado/">Cities we buy in</a><a href="/#situations">Situations</a><a href="/about/">About</a></nav>
  <a class="bar__call" href="tel:{TEL}">{PHONE_SVG}<span class="num">{PHONE}</span></a>
  <a class="btn" href="{cta}">Get my cash offer</a>
</header>'''

SITUATIONS = [("Divorce", "Sell the house and move on."),
              ("Inherited or probate house", "A house you never planned to own."),
              ("Facing foreclosure", "Sell fast, before it goes further."),
              ("Damaged or fire damage", "We buy it as is. No repairs."),
              ("Too much clutter", "No repairs or prep needed."),
              ("Downsize", "Pay less taxes and put more towards your quality of life.")]

def offer_form(title="Get my cash offer", city=None):
    opts = "".join(f"<option>{esc(s[0])}</option>" for s in SITUATIONS) + "<option>Something else</option>"
    addr_ph = f"Street address, {city}" if city else "Street address and city"
    return f'''<div class="offer" id="offer">
  <form novalidate>
    <h3>{esc(title)}</h3>
    <div class="hp" aria-hidden="true"><label for="f-web">Leave this empty</label><input id="f-web" name="website" tabindex="-1" autocomplete="off"></div>
    <div class="fgrid">
      <div class="f"><label for="f-name">Your name</label><input id="f-name" name="name" autocomplete="name" required></div>
      <div class="f"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" required></div>
      <div class="f f--wide"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
      <div class="f f--wide"><label for="f-addr">Property address</label><input id="f-addr" name="address" autocomplete="street-address" placeholder="{esc(addr_ph)}" required></div>
      <div class="f f--wide"><label for="f-sit">Your situation</label><select id="f-sit" name="situation"><option value="">Choose one</option>{opts}</select></div>
      <fieldset class="f f--wide"><legend>When do you want to sell?</legend>
        <div class="when">
          <label><input type="radio" name="timeline" value="As soon as possible" checked><span>As soon as possible</span></label>
          <label><input type="radio" name="timeline" value="Within 30 days"><span>Within 30 days</span></label>
          <label><input type="radio" name="timeline" value="In 1 to 3 months"><span>In 1 to 3 months</span></label>
          <label><input type="radio" name="timeline" value="Just exploring"><span>Just exploring</span></label>
        </div>
      </fieldset>
    </div>
    <div class="consent">
      <label><input type="checkbox" name="sms_offer" value="yes"><span>I agree to get text messages from Guaranteed Home Buyers about my cash offer, appointments and my home sale. Message frequency varies. Message and data rates may apply. Reply STOP to opt out, HELP for help.</span></label>
      <label><input type="checkbox" name="sms_marketing" value="yes"><span>I agree to get marketing text messages from Guaranteed Home Buyers, like news and special offers. Message frequency varies. Message and data rates may apply. Reply STOP to opt out, HELP for help.</span></label>
      <p>Both boxes are optional. You do not have to agree to get texts to get an offer. See our <a href="/privacy-policy/">Privacy Policy</a> and <a href="/terms-of-service/">Terms of Service</a>.</p>
    </div>
    <button class="btn" type="submit">Get my cash offer</button>
    <p class="err" role="alert"></p>
    <p class="fine">No obligation. Your details go only to Guaranteed Home Buyers and are not shared with third parties.</p>
  </form>
  <div class="done" aria-live="polite">
    <span class="stamp">Received</span>
    <h4>Thank you<span data-first></span>.</h4>
    <p>We have your details. Your no obligation cash offer comes within 24 hours.</p>
    <p>Want to talk sooner? Call <a href="tel:{TEL}">{PHONE}</a>.</p>
  </div>
</div>'''

def footer():
    return f'''<footer class="foot"><div class="wrap">
  <div class="foot__grid">
    <div><strong>Guaranteed Home Buyers</strong><br>{STREET}, Denver, CO 80202<br><a href="tel:{TEL}">{PHONE}</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></div>
    <div><a href="/about/">About</a><br><a href="/colorado/">Cities we buy in</a><br><a href="/#how">How it works</a><br><a href="/#offer">Get my cash offer</a><br><a href="/privacy-policy/">Privacy Policy</a><br><a href="/terms-of-service/">Terms of Service</a></div>
  </div>
  <p class="foot__line"><span>Backed by the Power of Equity Colorado Real Estate</span><span>MLS # 55040229</span><span>© 2026 Guaranteed Home Buyers</span></p>
  <p class="demo">Photos: public domain, Wikimedia Commons.</p>
</div></footer>'''

def hero_preload(path):
    # The hero photo is a CSS background, so the browser finds it late. Tell it early.
    img = "skyline" if path == "/" else "frontrange"
    return (f'<link rel="preload" as="image" href="/assets/{img}-s.webp" media="(max-width: 900px)" fetchpriority="high">'
            f'<link rel="preload" as="image" href="/assets/{img}.webp" media="(min-width: 901px)" fetchpriority="high">\n')

def head(title, desc, path, schema, extra=""):
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/assets/skyline.webp">
<meta name="theme-color" content="#0B1460">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='15' fill='%238C0F2C'/><rect y='17' width='32' height='15' fill='%2313208C'/></svg>">
{hero_preload(path)}<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bitter:wght@700;800&family=Oswald:wght@600&family=Public+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/scrollcraft.css"><link rel="stylesheet" href="/site.css">
{extra}<script type="application/ld+json">{json.dumps(schema)}</script>
</head>'''

def business(area):
    return {"@context": "https://schema.org", "@type": "RealEstateAgent", "name": "Guaranteed Home Buyers",
            "description": "Cash home buyer. We buy houses as is all over Colorado.",
            "url": SITE + "/", "telephone": "+1-720-352-0848", "email": EMAIL, "image": SITE + "/assets/skyline.webp",
            "address": {"@type": "PostalAddress", "streetAddress": STREET, "addressLocality": "Denver",
                         "addressRegion": "CO", "postalCode": "80202", "addressCountry": "US"},
            "areaServed": area}

TAIL = '<script src="/scrollcraft.js"></script><script>ScrollCraft.mount(document.body);</script><script src="/site.js"></script>\n</body></html>'

# ---------- home ----------
def home():
    chips = "".join(f'<li><a href="/{slug(c[0])}/">{esc(c[0])}</a></li>' for c in CITIES)
    sits = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span></li>" for a, b in SITUATIONS)
    schema = business([{"@type": "State", "name": "Colorado"}] + [{"@type": "City", "name": c[0] + ", CO"} for c in CITIES])
    sign = '''<svg viewBox="0 0 300 420" aria-hidden="true">
  <rect x="140" y="0" width="20" height="420" fill="#F4F1EA"/><rect x="140" y="0" width="6" height="420" fill="#d9d4c8"/>
  <rect x="40" y="40" width="240" height="14" fill="#F4F1EA"/>
  <g class="swing">
    <line x1="72" y1="54" x2="72" y2="86" stroke="#3b3b46" stroke-width="3"/><line x1="248" y1="54" x2="248" y2="86" stroke="#3b3b46" stroke-width="3"/>
    <rect x="34" y="84" width="252" height="176" rx="6" fill="#FFFDF8" stroke="#13208C" stroke-width="6"/>
    <rect x="34" y="84" width="252" height="58" rx="6" fill="#13208C"/>
    <g class="face-sale"><text x="160" y="125" text-anchor="middle" font-family="Oswald, Arial Narrow, sans-serif" font-weight="600" font-size="30" letter-spacing="5" fill="#fff">FOR SALE</text>
      <text x="160" y="196" text-anchor="middle" font-family="Oswald, Arial Narrow, sans-serif" font-weight="600" font-size="21" fill="#121530" letter-spacing="1">REPAIRS? SHOWINGS?</text>
      <text x="160" y="232" text-anchor="middle" font-family="Oswald, Arial Narrow, sans-serif" font-weight="600" font-size="21" fill="#121530" letter-spacing="1">WAITING?</text></g>
    <g class="face-sold"><text x="160" y="125" text-anchor="middle" font-family="Oswald, Arial Narrow, sans-serif" font-weight="600" font-size="30" letter-spacing="5" fill="#fff">SOLD</text>
      <text x="160" y="205" text-anchor="middle" font-family="Oswald, Arial Narrow, sans-serif" font-weight="600" font-size="46" fill="#8C0F2C" letter-spacing="3">AS IS</text>
      <text x="160" y="240" text-anchor="middle" font-family="Public Sans, sans-serif" font-weight="700" font-size="16" fill="#121530">for cash</text></g>
  </g>
</svg>'''
    stamps = [("No repairs", "We buy the house as is.", .12),
              ("No closing costs", "We cover them.", .26),
              ("No commissions", "No real estate commissions or fees.", .40),
              ("Closing date", "You choose it.", .54)]
    terms = "".join(f'<li class="term"><span class="term__label">{a}<small>{b}</small></span><span class="stamp" style="--at:{t}">{"Covered" if a=="No closing costs" else ("Yours to pick" if a=="Closing date" else "Included")}</span></li>' for a, b, t in stamps)
    body = f'''<body>
<span data-sc-progress></span>
{bar()}
<main id="main">

<section class="hero" data-sc-act="pin" data-sc-span="2.1" data-sc-drift="#F6F2EA">
  <div data-sc-stage>
    <div class="hero__back" data-sc-parallax="-1.2" role="img" aria-label="Denver skyline in fall with the Rocky Mountains behind it"></div>
    <div class="hero__haze" aria-hidden="true"></div>
    <div class="hero__copy">
      <h1>Sell your Colorado house as is. <em>Get a cash offer within 24 hours.</em></h1>
      <p>We buy houses all over Colorado. No repairs, no commissions, and we cover closing costs. You pick the closing date.</p>
      <div class="hero__ctas"><a class="btn" href="#offer">Get my cash offer</a><a class="btn btn--ghost" href="tel:{TEL}">Call {PHONE}</a><div class="sign sign--m" aria-hidden="true">{sign}</div></div>
    </div>
    <div class="sign" data-sc-parallax="0.9">{sign}</div>
    <div class="hero__ground" aria-hidden="true"></div>
  </div>
</section>

<section class="sec" id="situations" data-sc-act="flow">
  <div class="wrap sit">
    <div data-sc-in data-sc-stagger="70">
      <p class="kicker">Life happens</p>
      <h2 class="h2">Need to sell?</h2>
      <p class="lead">A life event can happen at anytime. Guaranteed Home Buyers is here to buy your home no matter your situation.</p>
      <ul class="sit__list">{sits}</ul>
    </div>
    <figure class="sit__photo" data-sc-reveal="right" data-sc-reveal-at="0.05 0.45">
      <img src="/assets/house-s.webp" srcset="/assets/house-s.webp 900w, /assets/house.webp 1920w" sizes="(max-width: 860px) 100vw, 50vw" width="1920" height="1536" loading="lazy" alt="A brick bungalow with a front porch and steps in Denver">
    </figure>
  </div>
</section>

<section class="peak" data-sc-act="pin" data-sc-span="3.3">
  <div data-sc-stage>
    <div class="peak__stage">
      <div class="peak__copy">
        <p class="kicker">Your offer</p>
        <h2 class="h2">No obligation.</h2>
        <p>A straightforward cash offer.</p>
      </div>
      <div class="sheet" role="group" aria-label="What every cash offer includes">
        <div class="sheet__head"><p class="sheet__title">Cash offer</p><p class="sheet__meta">Guaranteed Home Buyers<br>Colorado</p></div>
        <ul class="terms">{terms}</ul>
        <span class="stamp stamp--big" style="--at:.72">No obligation</span>
      </div>
    </div>
  </div>
</section>

<section class="how" id="how" data-sc-act="pan" data-sc-span="2.6">
  <div data-sc-stage>
    <div class="rail" data-sc-pan="0.06">
      <div class="rail__lead">
        <p class="kicker">How it works</p>
        <h2 class="h2">Four simple steps.</h2>
        <p class="lead">A simple and dependable way to sell now with Guaranteed Home Buyers.</p>
      </div>
      <article class="step"><div class="step__n">1</div><h3>Tell us about the house</h3><p>Fill in the short form or call us. A few details are enough.</p></article>
      <article class="step"><div class="step__n">2</div><h3>Get your cash offer</h3><p>A clear offer within 24 hours. No obligation.</p></article>
      <article class="step"><div class="step__n">3</div><h3>Pick your closing date</h3><p>Close when it works for you. We cover the closing costs.</p></article>
      <article class="step step--last"><div class="step__n">4</div><h3>SOLD</h3><p>That simple!</p></article>
    </div>
  </div>
</section>

<section class="mapsec" id="cities" data-sc-act="pin" data-sc-span="1.7">
  <div data-sc-stage>
    <div class="map__stage">
      <div>
        <p class="kicker">Where we buy</p>
        <h2 class="h2">All over Colorado.</h2>
        <p class="lead">Guaranteed Home Buyers buys homes in the Front Range from Fort Collins to Pueblo and from the Eastern Plains out to Grand Junction. Every city has its own page, tap on your city.</p>
        <ul class="chips">{chips}</ul>
      </div>
      {colorado_map()}
    </div>
  </div>
</section>

<section class="close" data-sc-act="flow">
  <div class="wrap close__grid">
    <div data-sc-in data-sc-stagger="80">
      <p class="kicker" style="color:#FFD36B">No obligation</p>
      <h2 class="h2">Take the stress out of selling your home.</h2>
      <p class="lead">Tell us about the house. Your cash offer comes within 24 hours, and you decide what happens next.</p>
      <div class="close__call"><span>Rather talk?</span><a class="big" href="tel:{TEL}">{PHONE}</a></div>
    </div>
    {offer_form()}
  </div>
  {footer()}
</section>

</main>
{TAIL}'''
    return head("Sell My House Fast in Colorado for Cash | Guaranteed Home Buyers",
                "We buy houses as is all over Colorado. Get a no obligation cash offer within 24 hours. No repairs, no commissions, and we cover closing costs.",
                "/", schema) + body

# ---------- city pages ----------
def city_page(c):
    name, lat, lon, county, region, _ = c
    near = sorted((x for x in CITIES if x[0] != name), key=lambda x: km(c, x))[:4]
    near_html = "".join(f'<li><a href="/{slug(x[0])}/">{esc(x[0])}</a></li>' for x in near)
    sits = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span></li>" for a, b in SITUATIONS)
    office = (f" Our office is at {STREET} in downtown Denver." if name == "Denver" else "")
    title = f"Sell My House Fast in {name}, CO for Cash | Guaranteed Home Buyers"
    desc = f"Need to sell your house fast in {name}, CO? We buy houses as is in {county} for cash. No repairs, no commissions, and a cash offer within 24 hours."
    path = f"/{slug(name)}/"
    schema = [business({"@type": "City", "name": f"{name}, CO"}),
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
                  {"@type": "ListItem", "position": 2, "name": "Colorado", "item": SITE + "/colorado/"},
                  {"@type": "ListItem", "position": 3, "name": name, "item": SITE + path}]}]
    body = f'''<body class="plain">
{bar(False)}
<main id="main">
<section class="cityhero">
  <div class="wrap">
    <div>
      <p class="crumbs"><a href="/">Home</a> / <a href="/colorado/">Colorado</a> / {esc(name)}</p>
      <h1>Sell your house fast in {esc(name)}, CO</h1>
      <p>We buy houses for cash in {esc(name)} and across {esc(county)}, in {esc(region)}. Sell it as is, on your timeline.{office}</p>
      <ul class="ticks"><li>Cash offer within 24 hours</li><li>No repairs or prep needed</li><li>No commissions, and we cover closing costs</li><li>You pick the closing date</li></ul>
      <a class="btn btn--ghost" style="color:#fff;border-color:rgba(255,255,255,.8)" href="tel:{TEL}">Call {PHONE}</a>
    </div>
    {offer_form(f"Get my {name} cash offer", name)}
  </div>
</section>

<section class="sec" data-sc-act="flow">
  <div class="wrap sit">
    <div data-sc-in data-sc-stagger="60">
      <p class="kicker">Selling in {esc(name)}</p>
      <h2 class="h2">We buy {esc(name)} houses in any situation.</h2>
      <p class="lead">Divorce, an inherited house, foreclosure, damage or too much clutter. You do not need to fix anything before you sell.</p>
      <ul class="sit__list">{sits}</ul>
    </div>
    <div>
      {colorado_map(here=name)}
      <p class="lead near">Also buying near {esc(name)}:</p>
      <ul class="chips">{near_html}</ul>
    </div>
  </div>
</section>

<section class="close" data-sc-act="flow">
  <div class="wrap">
    <div data-sc-in>
      <h2 class="h2">How selling to us works in {esc(name)}</h2>
      <p class="lead">Tell us about the house. Get a clear cash offer within 24 hours. Pick your closing date. We cover the closing costs.</p>
      <p style="margin-top:26px"><a class="btn" href="#offer">Get my cash offer</a></p>
    </div>
  </div>
  {footer()}
</section>
</main>
{TAIL}'''
    return head(title, desc, path, schema) + body

def index_page():
    items = "".join(f'<li><a href="/{slug(c[0])}/"><b>{esc(c[0])}</b><span>{esc(c[3][0].upper() + c[3][1:])}</span></a></li>' for c in sorted(CITIES, key=lambda c: c[0]))
    schema = business([{"@type": "City", "name": c[0] + ", CO"} for c in CITIES])
    body = f'''<body class="plain">
{bar(False)}
<main id="main">
<section class="cityhero"><div class="wrap" style="grid-template-columns:1fr">
  <div><p class="crumbs"><a href="/">Home</a> / Colorado</p>
  <h1>We buy houses all over Colorado</h1>
  <p>Pick your city for its own page, or call {PHONE}. Do not see your town? We still want to hear about the house.</p></div>
</div></section>
<section class="sec"><div class="wrap citybody">
  <div><h2 class="h2">Cities we buy in</h2><ul class="cityindex">{items}</ul></div>
  {colorado_map()}
</div></section>
<section class="close"><div class="wrap close__grid">
  <div><h2 class="h2">Get a cash offer for your Colorado house.</h2><p class="lead">No repairs, no commissions, and we cover closing costs.</p></div>
  {offer_form()}
</div>{footer()}</section>
</main>
{TAIL}'''
    return head("Cities We Buy Houses In, Colorado | Guaranteed Home Buyers",
                "Guaranteed Home Buyers buys houses for cash all over Colorado: Denver, Aurora, Colorado Springs, Fort Collins, Pueblo, Grand Junction and more.",
                "/colorado/", schema) + body

# ---------- about ----------
# Words come from Kevin's own old site (About and FAQ pages, read 2026-12-03).
# STORY and the team photo are added once Kevin sends them (access guide part 7).
# Kevin's own bio, pasted by him in the Upwork chat 2026-12-04. Only typos fixed.
STORY = [
    "Growing up in Aurora, Colorado, Kevin knows the Denver metropolitan area very well. His clients describe him as honest, passionate and sincere.",
    "Kevin understands the importance of education. After serving four years as an Infantry Medic in the United States Army National Guard, he earned a bachelor's degree in Exercise Science at Towson University in Maryland. He came back to Colorado and began his career as an educator, teaching middle and high school science and physical education. He coached several sports and was an Athletic Director at the middle school level. His advanced degree from the University of Denver, in Education Administration and Policy Studies, made him part of the administrative team as a middle and high school Dean of Students.",
    "He began his real estate career in 2016, and he is not your traditional buyer's or seller's agent. He mainly works with homeowners who want to sell an inherited, divorce, distressed or foreclosure property that is not listed on the Multiple Listing Service (MLS). He also helps investors find properties that sellers have not listed on the MLS, to fix and flip.",
    "Kevin is a certified Seller Representative Specialist (SRS) and applies its Code of Ethics and Standards to every transaction. His Short Sales and Foreclosure Resource (SFR) certification lets him guide homeowners through the foreclosure process.",
    "With his years in education and real estate, Kevin has the ability and knowledge to give you the information you need to sell your property with confidence and peace of mind.",
]
TEAM_PHOTO = "assets/kevin.webp"   # Kevin's headshot from his Drive folder, shown only when the file exists

def about_page():
    schema = business([{"@type": "State", "name": "Colorado"}])
    photo = ""
    if (ROOT / TEAM_PHOTO).exists():
        photo = f'<figure class="aboutphoto"><img src="/{TEAM_PHOTO}" alt="Kevin Green, Founder of Guaranteed Home Buyers" width="588" height="588" loading="lazy"><figcaption>Kevin Green, Founder</figcaption></figure>'
    story = ""
    if STORY:
        story = '<section class="sec sec--story"><div class="wrap aboutgrid aboutgrid--story"><div><h2 class="h2">Meet Kevin</h2>' + "".join(f"<p>{esc(t)}</p>" for t in STORY) + f"{photo}</div></div></section>"
        photo = ""
    steps = [("Tell us about the house", f"Fill in the form or call {PHONE}."),
             ("We talk and walk the house", "We call you to hear about your situation. Then we walk through the house with you, look at its condition and check what similar homes nearby sold for."),
             ("You get a fair cash offer", "It's 100% your decision. No pressure, and no obligation."),
             ("Close on your timeline", "In most cases with a clear title, we can close in 10-days. If there are any encumbrances, it may take longer.")]
    steplist = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span></li>" for a, b in steps)
    body = f'''<body class="plain">
{bar(False)}
<main id="main">
<section class="cityhero"><div class="wrap" style="grid-template-columns:1fr">
  <div><p class="crumbs"><a href="/">Home</a> / About</p>
  <h1>About</h1>
  <p>Guaranteed Home Buyers is locally owned and operated. We buy houses all over Colorado and pay cash! Our home-buying model is designed to bring you an offer that is honest and fair. Our core values center around honesty, efficiency, and delivering exceptional results. We take pride in bringing these same values to every client relationship.</p></div>
</div></section>
<section class="sec"><div class="wrap{' aboutgrid' if photo else ''}">
  <div class="aboutmission"><h2 class="h2">Mission</h2>
  <p>Provide straightforward, practical solutions that make your home selling process smooth, fast, and stress-free. We work diligently to secure the best possible outcome for you in selling your home.</p></div>
  {photo}
</div></section>
{story}
<section class="sec aboutsteps"><div class="wrap">
  <h2 class="h2">How we make an offer</h2>
  <ol class="steplist">{steplist}</ol>
</div></section>
<section class="close"><div class="wrap close__grid">
  <div><h2 class="h2">Tell us about your house.</h2><p class="lead">Or call us at <a href="tel:{TEL}">{PHONE}</a>.</p></div>
  {offer_form()}
</div>{footer()}</section>
</main>
{TAIL}'''
    return head("About | Guaranteed Home Buyers, Colorado Cash Home Buyers",
                "Guaranteed Home Buyers is a locally owned cash home buyer in Denver. We buy houses all over Colorado with an honest, fair offer.",
                "/about/", schema) + body

# ---------- privacy and terms ----------
# Added 2026-12-14 for the A2P text registration (manual setup: the site form is the opt in).
# Carriers check for: unticked optional SMS boxes, marketing separate from offer texts,
# frequency + rates + STOP/HELP, and a privacy policy that says mobile data is never shared.
UPDATED = "December 14, 2026"

PRIVACY = [
    ("Information we collect", [
        "When you fill in our form, call us or text us, we collect your name, mobile phone number, email, the property address and what you tell us about your situation and timeline. We also note which page of our website you used and, if you tick a text message box, the date and time you gave consent."]),
    ("How we use your information", [
        "We use your information to contact you about selling your house, to make you a cash offer, to set up a time to see the property and to answer your questions.",
        "If you agreed to get text messages, we also use your mobile number to send you those texts."]),
    ("SMS opt in and text messages", [
        "You opt in to text messages by ticking a text message box on the form at https://guaranteedhomebuyers.net. Both boxes are optional and not checked by default. One box is for texts about your cash offer, appointments and home sale. The other, separate box is for marketing texts like news and special offers.",
        "Message frequency varies. Message and data rates may apply. You can opt out at any time by replying STOP, and get help by replying HELP. Agreeing to texts is never required to get an offer."]),
    ("No sharing of SMS opt in data", [
        "No mobile information will be shared with third parties or affiliates for marketing or promotional purposes. Text messaging originator opt in data and consent will not be shared with any third parties. We do not sell or rent your personal information.",
        "We only share your details with the service providers that run our business for us, like our customer database and our phone and text provider, and only so they can provide that service to us."]),
    ("Cookies and tracking", [
        "Our website does not use advertising or tracking cookies. Our website host and our font provider may record basic technical data, like your IP address and browser type, so they can deliver the pages to you."]),
    ("Data security", [
        "Your information is sent over an encrypted connection (HTTPS) and kept in our password protected customer database. Only our team can see it. No system is perfect, but we take reasonable steps to protect your information."]),
    ("Your rights", [
        f"You can unsubscribe from text messages at any time by replying STOP. You can ask us to see, update or delete the information we have about you by emailing {EMAIL} or calling {PHONE}."]),
    ("Contact us", [
        f"Guaranteed Home Buyers, LLC, {STREET}, Denver, CO 80202. Phone {PHONE}. Email {EMAIL}."]),
]

TERMS = [
    ("SMS program description", [
        "Program name: Guaranteed Home Buyers text messages, sent by Guaranteed Home Buyers, LLC.",
        "If you tick the first box on our form, we text you about your cash offer, appointments and your home sale. If you tick the second, separate box, we may also text you marketing messages, like news and special offers. Each box is optional. Agreeing to texts is never a condition of getting an offer or selling your house."]),
    ("How to opt out (text STOP)", [
        "You can cancel at any time. Text STOP to the number that texted you. You will get one text confirming you are opted out, and no more texts after that. To join again, tick the text box on our form again."]),
    ("Support contact information", [
        f"For help, text HELP to the number that texted you, call us at {PHONE} or email {EMAIL}."]),
    ("Message and data rates", [
        "Message and data rates may apply. Message frequency varies."]),
    ("Carrier liability", [
        "Carriers are not liable for delayed or undelivered messages."]),
    ("Age restriction (18+)", [
        "You must be 18 or older to sign up for text messages."]),
    ("Privacy Policy", [
        '<a href="/privacy-policy/">Read our Privacy Policy</a> (https://guaranteedhomebuyers.net/privacy-policy/) to see how we handle your information. We never share your mobile number or text consent with third parties for marketing.']),
    ("Using this website", [
        "This website is run by Guaranteed Home Buyers, LLC. It gives general information about how we buy houses in Colorado. Asking for an offer puts you under no obligation. An offer is only final once it is in writing and signed by both sides."]),
    ("Contact us", [
        f"Guaranteed Home Buyers, LLC, {STREET}, Denver, CO 80202. Phone {PHONE}. Email {EMAIL}."]),
]

def legal_page(path, title, h1, intro, sections):
    schema = business([{"@type": "State", "name": "Colorado"}])
    secs = "".join(f'<h2>{esc(h)}</h2>' + "".join(f"<p>{t if t.startswith('<a ') else esc(t)}</p>" for t in ps) for h, ps in sections)
    body = f'''<body class="plain">
{bar(False)}
<main id="main">
<section class="cityhero"><div class="wrap" style="grid-template-columns:1fr">
  <div><p class="crumbs"><a href="/">Home</a> / {esc(h1)}</p>
  <h1>{esc(h1)}</h1>
  <p>{esc(intro)} Last updated {UPDATED}.</p></div>
</div></section>
<section class="sec"><div class="wrap legal">{secs}</div></section>
<section class="close close--foot"><div class="wrap">{footer()}</div></section>
</main>
{TAIL}'''
    return head(title, intro, path, schema) + body

def main():
    OUT.mkdir(exist_ok=True)
    for item in OUT.iterdir():  # keep the Vercel link between builds
        if item.name in (".vercel", ".gitignore", ".env.local"): continue
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.copytree(ROOT / "assets", OUT / "assets", ignore=shutil.ignore_patterns("logo.jpg"))
    for f in ("scrollcraft.css", "scrollcraft.js"): shutil.copy(ROOT / f, OUT / f)
    css = (ROOT / "src/site.css").read_text().replace("url(assets/", "url(/assets/")
    (OUT / "site.css").write_text(css)
    shutil.copy(ROOT / "src/site.js", OUT / "site.js")
    (OUT / "index.html").write_text(home())
    (OUT / "colorado").mkdir(); (OUT / "colorado/index.html").write_text(index_page())
    (OUT / "about").mkdir(); (OUT / "about/index.html").write_text(about_page())
    (OUT / "privacy-policy").mkdir(); (OUT / "privacy-policy/index.html").write_text(legal_page("/privacy-policy/", "Privacy Policy | Guaranteed Home Buyers", "Privacy Policy", "How Guaranteed Home Buyers, LLC collects, uses and protects your details.", PRIVACY))
    (OUT / "terms-of-service").mkdir(); (OUT / "terms-of-service/index.html").write_text(legal_page("/terms-of-service/", "Terms of Service | Guaranteed Home Buyers", "Terms of Service", "The terms of service for this website and for our SMS text messages.", TERMS))
    urls = ["/", "/about/", "/colorado/", "/privacy-policy/", "/terms-of-service/"]
    for c in CITIES:
        d = OUT / slug(c[0]); d.mkdir()
        (d / "index.html").write_text(city_page(c))
        urls.append(f"/{slug(c[0])}/")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    # IndexNow key file: lets Bing (and Yandex) be told about new or changed pages.
    (OUT / "6b9227869b8b66f537b4a08fff37a81f.txt").write_text("6b9227869b8b66f537b4a08fff37a81f")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(urls)} pages into {OUT}")

if __name__ == "__main__":
    main()
