#!/usr/bin/env python3
"""Build the waqarazeem.dev blog.

Reads posts from _blog/en/*.md and _blog/ar/*.md (front matter + Markdown body)
and writes:
  blog/<slug>.html, blog/index.html            (English)
  ar/blog/<slug>.html, ar/blog/index.html      (Arabic)
  blog/posts.json                               (list used by /admin)
and refreshes the blog URLs inside sitemap.xml.

The page shell (styles, menu, footer) is taken from an existing service page,
so the blog always matches the rest of the site.

Front matter keys (all values may be JSON strings, YAML is fine too):
  title, slug, date (YYYY-MM-DD), updated, status (published|draft),
  focus_keyword, meta_title, meta_description, excerpt,
  image (/img/blog/....webp), image_alt, translation (slug in the other language),
  faq: [{"q": "...", "a": "..."}]
"""
import datetime as dt
import html
import json
import math
import os
import re
import sys

import markdown
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://waqarazeem.dev"
WA = "966558720153"

LANG = {
    "en": {
        "src": "_blog/en",
        "out": "blog",
        "shell": "wordpress-maintenance-hosting.html",
        "shell_dir": "/",
        "dir": "ltr",
        "blog": "Blog",
        "home": "Portfolio",
        "blog_title": "Blog – WordPress, online stores and websites in Saudi Arabia | Waqar Azeem",
        "blog_desc": "Practical guides on website design, WordPress, Shopify and WooCommerce stores, landing pages and SEO for businesses in Riyadh and Saudi Arabia.",
        "blog_h1": "Blog",
        "blog_lead": "Practical guides on websites, online stores, landing pages and SEO for businesses in Saudi Arabia.",
        "read": "min read",
        "updated": "Updated",
        "faq": "Questions",
        "cta_eyebrow": "Need help with this?",
        "cta_h": "Get a free quote for your website",
        "cta_p": "I build WordPress websites, Shopify and WooCommerce stores and landing pages for businesses in Saudi Arabia. Send me a message and get a reply the same day.",
        "cta_btn": "Chat on WhatsApp",
        "cta_msg": "Hi Waqar, I read your article \"{t}\" and I need a website",
        "more": "More articles",
        "all": "All articles →",
        "readmore": "Read article →",
        "empty": "New articles are coming soon.",
        "other": "اقرأ بالعربية",
        "toc": "On this page",
        "side_h": "Need a website like this?",
        "side_p": "Get a fixed quote for your website or online store. Reply the same day.",
        "locale": "en_US",
        "months": ["January", "February", "March", "April", "May", "June", "July",
                   "August", "September", "October", "November", "December"],
    },
    "ar": {
        "src": "_blog/ar",
        "out": "ar/blog",
        "shell": "ar/wordpress-maintenance-hosting.html",
        "shell_dir": "/ar/",
        "dir": "rtl",
        "blog": "المدونة",
        "home": "الرئيسية",
        "blog_title": "المدونة – تصميم مواقع ومتاجر إلكترونية في السعودية | وقار عظيم",
        "blog_desc": "مقالات عملية عن تصميم المواقع، ووردبريس، متاجر شوبيفاي وووكومرس، صفحات الهبوط والسيو للشركات في الرياض والسعودية.",
        "blog_h1": "المدونة",
        "blog_lead": "مقالات عملية عن المواقع والمتاجر الإلكترونية وصفحات الهبوط والسيو للشركات في السعودية.",
        "read": "دقائق قراءة",
        "updated": "آخر تحديث",
        "faq": "أسئلة شائعة",
        "cta_eyebrow": "تحتاج مساعدة؟",
        "cta_h": "اطلب عرض سعر مجاني لموقعك",
        "cta_p": "أصمم مواقع ووردبريس ومتاجر شوبيفاي وووكومرس وصفحات هبوط للشركات في السعودية. راسلني واحصل على رد في نفس اليوم.",
        "cta_btn": "راسلني على واتساب",
        "cta_msg": "مرحباً وقار، قرأت مقالك \"{t}\" وأحتاج موقعاً",
        "more": "مقالات أخرى",
        "all": "كل المقالات ←",
        "readmore": "اقرأ المقال ←",
        "empty": "مقالات جديدة قريباً.",
        "other": "Read in English",
        "toc": "في هذا المقال",
        "side_h": "تحتاج موقعاً لشركتك؟",
        "side_p": "احصل على عرض سعر واضح لموقعك أو متجرك، والرد في نفس اليوم.",
        "locale": "ar_SA",
        "months": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
                   "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
    },
}

BLOG_CSS = """
<style>
.post-hero h1{max-width:900px}
.post-meta{color:var(--muted);font-size:.95rem;margin-top:14px;display:flex;gap:14px;flex-wrap:wrap}
.post-cover{margin:28px 0 0;border-radius:18px;overflow:hidden;border:1px solid var(--line);max-width:960px}
.post-cover img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}
.post-body{max-width:760px;font-size:1.08rem;line-height:1.8}
.post-body h2{margin:2.2em 0 .6em;font-size:1.6rem;line-height:1.3}
.post-body h3{margin:1.8em 0 .5em;font-size:1.25rem}
.post-body p,.post-body ul,.post-body ol{margin:0 0 1.1em}
.post-body ul,.post-body ol{padding-inline-start:1.3em}
.post-body li{margin:.35em 0}
.post-body a{color:var(--accent);text-decoration:underline;text-underline-offset:3px}
.post-body img{max-width:100%;height:auto;border-radius:14px;border:1px solid var(--line);margin:10px 0}
.post-body blockquote{margin:1.4em 0;padding:14px 20px;border-inline-start:4px solid var(--accent);background:var(--accent-soft);border-radius:10px}
.post-body table{width:100%;border-collapse:collapse;margin:1.2em 0;font-size:.98rem}
.post-body th,.post-body td{border:1px solid var(--line);padding:10px 12px;text-align:start}
.post-body th{background:var(--panel)}
.post-body code{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:1px 6px;font-size:.92em}
.post-layout{display:grid;grid-template-columns:270px minmax(0,1fr);gap:56px;align-items:start}
.post-side{position:sticky;top:96px;display:flex;flex-direction:column;gap:16px}
.toc{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 18px 14px;overflow:hidden}
.toc-h{display:flex;justify-content:space-between;align-items:center;font-size:.78rem;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:600;margin-bottom:10px}
.toc-h span{letter-spacing:0;text-transform:none;font-weight:500}
.toc-bar{height:3px;border-radius:3px;background:var(--line);margin-bottom:12px;overflow:hidden}
.toc-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#f0a6ca,#9ab4ff);transition:width .15s}
.toc ol{list-style:none;margin:0;padding:0;counter-reset:t}
.toc li{counter-increment:t}
.toc a{display:flex;gap:10px;padding:7px 10px;margin:0 -10px;border-radius:9px;color:var(--muted);text-decoration:none;font-size:.93rem;line-height:1.4;border-inline-start:2px solid transparent;transition:background .15s,color .15s}
.toc a::before{content:counter(t,decimal-leading-zero);font-size:.75rem;opacity:.6;padding-top:2px;font-variant-numeric:tabular-nums}
.toc a:hover{color:inherit;background:rgba(255,255,255,.04)}
.toc a.on{color:#fff;background:rgba(154,180,255,.09);border-inline-start-color:#9ab4ff}
.side-cta{border:1px solid var(--line);border-radius:16px;padding:18px;background:linear-gradient(160deg,rgba(240,166,202,.10),rgba(154,180,255,.06))}
.side-cta b{display:block;font-size:1.02rem;margin-bottom:6px}
.side-cta p{margin:0 0 12px;color:var(--muted);font-size:.9rem;line-height:1.55}
.side-cta .btn{width:100%;justify-content:center;text-align:center}
.toc-m{display:none}
@media (max-width:1000px){
 .post-layout{grid-template-columns:1fr;gap:0}
 .post-side{display:none}
 .toc-m{display:block;margin:0 0 28px;background:var(--panel);border:1px solid var(--line);border-radius:14px}
 .toc-m summary{cursor:pointer;padding:14px 18px;font-weight:600;list-style:none;display:flex;justify-content:space-between}
 .toc-m summary::after{content:"+";font-size:1.2rem;line-height:1}
 .toc-m[open] summary::after{content:"−"}
 .toc-m ol{margin:0;padding:0 18px 14px 18px;padding-inline-start:36px}
 .toc-m a{color:inherit;display:block;padding:5px 0}
}
.post-body h2{scroll-margin-top:96px}
.blog-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:22px}
.blog-card{background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column;color:inherit;text-decoration:none;transition:transform .2s}
.blog-card:hover{transform:translateY(-3px)}
.blog-card img{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;display:block;background:var(--accent-soft)}
.blog-card .bc{padding:16px 18px 20px;display:flex;flex-direction:column;gap:8px;flex:1}
.blog-card h2,.blog-card h3{font-size:1.15rem;line-height:1.35;margin:0}
.blog-card p{margin:0;color:var(--muted);font-size:.96rem}
.blog-card small{color:var(--muted)}
.blog-card .rm{margin-top:auto;color:var(--accent);font-weight:600}
</style>"""


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(str(s or ""), quote=True)


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    old = None
    if os.path.exists(full):
        with open(full, encoding="utf-8") as f:
            old = f.read()
    if old != text:
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote", path)


def absolutize(fragment, base_dir):
    """Turn relative links of a page that lives in base_dir into absolute paths."""
    def fix(m):
        attr, q, url = m.group(1), m.group(2), m.group(3)
        if re.match(r"^(https?:|mailto:|tel:|data:|#|/|javascript:)", url):
            return m.group(0)
        if url.startswith("./"):
            url = url[2:]
        if url.startswith("../"):
            new = "/" + url[3:]
        else:
            new = base_dir + url
        return f'{attr}={q}{new}{q}'
    return re.sub(r'\b(href|src)=(["\'])([^"\']*)\2', fix, fragment)


def shell_parts(lang):
    cfg = LANG[lang]
    page = read(cfg["shell"])
    styles = "\n".join(re.findall(r"<style[^>]*>.*?</style>", page, flags=re.S))
    icon = re.search(r'<link rel="icon"[^>]*>', page)
    fonts = re.findall(r'<link rel="(?:preconnect|stylesheet)"[^>]*>', page)
    nav = re.search(r'<nav id="nav">.*?</nav>(?=\s*<header)', page, flags=re.S).group(0)
    footer = re.search(r"<footer[^>]*>.*?</footer>", page, flags=re.S).group(0)
    tail = page[page.index("</footer>") + len("</footer>"):]
    tail = tail.replace("</body>", "").replace("</html>", "").strip()
    nav = absolutize(nav, cfg["shell_dir"])
    if 'class="nav-blog"' not in nav and f'href="/{cfg["out"]}/"' not in nav:
        nav = nav.replace('<a class="lang-switch"', f'<a class="nav-blog" href="/{cfg["out"]}/">{cfg["blog"]}</a>\n    <a class="lang-switch"', 1)
    footer = absolutize(footer, cfg["shell_dir"])
    tail = tail.replace("page_type:'service'", "page_type:'blog'")
    return {
        "styles": styles,
        "icon": icon.group(0) if icon else "",
        "fonts": "\n".join(dict.fromkeys(fonts)),
        "nav": nav,
        "footer": footer,
        "tail": tail,
    }


def set_lang_switch(nav, href):
    return re.sub(r'(<a class="lang-switch" href=")[^"]*(")', r"\g<1>" + href + r"\2", nav)


def set_footer_lang(footer, href):
    return re.sub(r'(<span class="lk"><a href=")[^"]*(" lang=)', r"\g<1>" + href + r"\2", footer)


def fmt_date(d, lang):
    m = LANG[lang]["months"][d.month - 1]
    return f"{d.day} {m} {d.year}" if lang == "ar" else f"{m} {d.day}, {d.year}"


def to_date(v):
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(str(v)[:10])


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return s or "post"


def post_url(lang, slug):
    return f"{SITE}/{LANG[lang]['out']}/{slug}.html"


def word_count(text):
    return len(re.findall(r"\w+", text, flags=re.U))


# ---------------------------------------------------------------- loading
def load_posts(lang):
    cfg = LANG[lang]
    src = os.path.join(ROOT, cfg["src"])
    posts = []
    if not os.path.isdir(src):
        return posts
    for name in sorted(os.listdir(src)):
        if not name.endswith(".md"):
            continue
        raw = read(os.path.join(cfg["src"], name))
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, flags=re.S)
        if not m:
            print("skip (no front matter):", name, file=sys.stderr)
            continue
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
        status = str(meta.get("status", "published")).lower()
        if status == "draft":
            continue
        if status == "scheduled":
            when = str(meta.get("publish_at") or "")
            now_riyadh = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
            if not when or when > now_riyadh:
                print("scheduled, not yet:", name, when)
                continue
            meta["date"] = when[:10]
        slug = slugify(meta.get("slug") or name[:-3])
        date = to_date(meta.get("date") or dt.date.today())
        updated = to_date(meta.get("updated") or date)
        md = markdown.Markdown(extensions=["extra", "sane_lists", "toc"],
                               extension_configs={"toc": {"toc_depth": "2-2", "slugify": toc_slug}})
        body_html = md.convert(body)
        body_html = body_html.replace("<img ", '<img loading="lazy" decoding="async" ')
        body_html = re.sub(r'<a href="(https?://(?!waqarazeem\.dev)[^"]+)"',
                           r'<a href="\1" target="_blank" rel="noopener"', body_html)
        toc = [(t["id"], t["name"]) for t in md.toc_tokens if t.get("level") == 2]
        title = meta.get("title") or slug
        words = word_count(re.sub(r"<[^>]+>", " ", body_html))
        posts.append({
            "lang": lang,
            "slug": slug,
            "title": title,
            "meta_title": meta.get("meta_title") or title,
            "meta_description": meta.get("meta_description") or meta.get("excerpt") or "",
            "excerpt": meta.get("excerpt") or meta.get("meta_description") or "",
            "focus_keyword": meta.get("focus_keyword") or "",
            "image": meta.get("image") or "",
            "image_alt": meta.get("image_alt") or title,
            "translation": slugify(meta["translation"]) if meta.get("translation") else "",
            "faq": [f for f in (meta.get("faq") or []) if f.get("q") and f.get("a")],
            "date": date,
            "updated": updated,
            "words": words,
            "minutes": max(1, math.ceil(words / 200)),
            "html": body_html,
            "toc": toc,
        })
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


def toc_slug(value, separator):
    s = re.sub(r"[^\w\s-]", "", value, flags=re.U).strip().lower()
    return re.sub(r"[\s_-]+", "-", s, flags=re.U)


# ---------------------------------------------------------------- pages
def head(lang, parts, title, desc, url, image, alternates, og_type, extra=""):
    cfg = LANG[lang]
    img = (SITE + image) if image.startswith("/") else (image or SITE + "/img/og-portfolio.jpg?v=2")
    alt_links = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{u}">' for l, u in alternates)
    return f"""<!doctype html>
<html lang="{lang}" dir="{cfg['dir']}"><head>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-KP22CD7T"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());</script>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
{alt_links}
<meta property="og:type" content="{og_type}"><meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(img)}"><meta property="og:locale" content="{cfg['locale']}">
<meta property="og:site_name" content="Waqar Azeem">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{esc(img)}">
{parts['icon']}
{parts['fonts']}
{parts['styles']}
{BLOG_CSS}
{extra}
</head><body>"""


def person():
    return {"@type": "Person", "@id": f"{SITE}/#person", "name": "Waqar Azeem",
            "jobTitle": "WordPress Developer", "url": f"{SITE}/",
            "address": {"@type": "PostalAddress", "addressLocality": "Riyadh", "addressCountry": "SA"}}


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


def card(p, lang, h="h2"):
    cfg = LANG[lang]
    img = f'<img src="{esc(p["image"])}" alt="{esc(p["image_alt"])}" loading="lazy" width="640" height="360">' if p["image"] else '<img alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=">'
    return (f'<a class="blog-card" href="/{cfg["out"]}/{p["slug"]}.html">{img}<div class="bc">'
            f'<small>{fmt_date(p["date"], lang)} · {p["minutes"]} {cfg["read"]}</small>'
            f'<{h}>{esc(p["title"])}</{h}><p>{esc(p["excerpt"])}</p>'
            f'<span class="rm">{cfg["readmore"]}</span></div></a>')


def build_post(p, lang, parts, siblings, other_lang_slugs):
    cfg = LANG[lang]
    url = post_url(lang, p["slug"])
    other = "ar" if lang == "en" else "en"
    alternates = [(lang, url)]
    switch = f"/{LANG[other]['out']}/"
    if p["translation"] and p["translation"] in other_lang_slugs:
        o_url = post_url(other, p["translation"])
        alternates.append((other, o_url))
        switch = f"/{LANG[other]['out']}/{p['translation']}.html"
        alternates.append(("x-default", url if lang == "en" else o_url))
    nav = set_lang_switch(parts["nav"], switch)

    img_abs = SITE + p["image"] if p["image"].startswith("/") else p["image"]
    graph = [{
        "@type": "BlogPosting", "@id": url + "#article", "headline": p["title"][:110],
        "description": p["meta_description"], "inLanguage": lang,
        "datePublished": p["date"].isoformat(), "dateModified": p["updated"].isoformat(),
        "mainEntityOfPage": {"@type": "WebPage", "@id": url}, "url": url,
        "author": person(), "publisher": {"@id": f"{SITE}/#person"},
        "wordCount": p["words"],
    }]
    if p["focus_keyword"]:
        graph[0]["keywords"] = p["focus_keyword"]
    if img_abs:
        graph[0]["image"] = {"@type": "ImageObject", "url": img_abs, "width": 1200, "height": 675}
    graph.append({"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": cfg["home"], "item": f"{SITE}{cfg['shell_dir']}"},
        {"@type": "ListItem", "position": 2, "name": cfg["blog"], "item": f"{SITE}/{cfg['out']}/"},
        {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]})
    if p["faq"]:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in p["faq"]]})
    schema = ld({"@context": "https://schema.org", "@graph": graph})
    extra = (f'<meta property="article:published_time" content="{p["date"].isoformat()}">'
             f'<meta property="article:modified_time" content="{p["updated"].isoformat()}">\n{schema}')

    meta_line = f'<span>{fmt_date(p["date"], lang)}</span><span>{p["minutes"]} {cfg["read"]}</span>'
    if p["updated"] != p["date"]:
        meta_line += f'<span>{cfg["updated"]}: {fmt_date(p["updated"], lang)}</span>'
    cover = (f'<figure class="post-cover"><img src="{esc(p["image"])}" alt="{esc(p["image_alt"])}" '
             f'width="1200" height="675" fetchpriority="high"></figure>') if p["image"] else ""
    toc_items = "".join(f'<li><a href="#{esc(i)}">{esc(n)}</a></li>' for i, n in p["toc"])
    from urllib.parse import quote as _q
    wa_side = f"https://wa.me/{WA}?text=" + _q(cfg["cta_msg"].format(t=p["title"]))
    side = (f'<aside class="post-side">'
            + (f'<div class="toc" id="toc"><div class="toc-h">{cfg["toc"]}<span id="tocpct">0%</span></div>'
               f'<div class="toc-bar"><i id="tocbar"></i></div><ol>{toc_items}</ol></div>' if p["toc"] else "")
            + f'<div class="side-cta"><b>{cfg["side_h"]}</b><p>{cfg["side_p"]}</p>'
              f'<a class="btn solid sm" href="{wa_side}" target="_blank" rel="noopener">{cfg["cta_btn"]}</a></div></aside>')
    toc_m = (f'<details class="toc-m"><summary>{cfg["toc"]}</summary><ol>{toc_items}</ol></details>' if len(p["toc"]) >= 2 else "")
    toc_js = """<script>(function(){var t=document.getElementById('toc');if(!t)return;var links=[].slice.call(t.querySelectorAll('a')),bar=document.getElementById('tocbar'),pct=document.getElementById('tocpct'),art=document.querySelector('.post-body');
var heads=links.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))});
function on(){var y=window.scrollY+130,cur=0;heads.forEach(function(h,i){if(h&&h.getBoundingClientRect().top+window.scrollY<=y)cur=i;});links.forEach(function(a,i){a.classList.toggle('on',i===cur)});
var r=art.getBoundingClientRect(),total=art.offsetHeight-window.innerHeight*.6,done=Math.min(1,Math.max(0,-r.top/total));bar.style.width=(done*100)+'%';pct.textContent=Math.round(done*100)+'%';}
window.addEventListener('scroll',on,{passive:true});on();})();</script>"""
    faq = ""
    if p["faq"]:
        faq = (f'<section><div class="wrap"><h2>{cfg["faq"]}</h2><div class="faq">' +
               "".join(f'<details><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>' for f in p["faq"]) +
               "</div></div></section>")
    from urllib.parse import quote
    wa = f"https://wa.me/{WA}?text=" + quote(cfg["cta_msg"].format(t=p["title"]))
    cta = (f'<section><div class="wrap"><div class="cta"><p class="eyebrow">{cfg["cta_eyebrow"]}</p>'
           f'<h2>{cfg["cta_h"]}</h2><p>{cfg["cta_p"]}</p><div class="ctas">'
           f'<a class="btn solid" href="{wa}" target="_blank" rel="noopener">{cfg["cta_btn"]}</a>'
           f'<a class="btn" href="{cfg["shell_dir"]}services.html">{"خدماتي" if lang == "ar" else "My services"}</a></div></div></div></section>')
    more = [s for s in siblings if s["slug"] != p["slug"]][:3]
    related = ""
    if more:
        related = (f'<section><div class="wrap"><h2>{cfg["more"]}</h2><div class="blog-grid">' +
                   "".join(card(s, lang, "h3") for s in more) +
                   f'</div><p style="margin-top:18px"><a href="/{cfg["out"]}/">{cfg["all"]}</a></p></div></section>')

    body = f"""
{nav}
<header class="hero post-hero"><div class="wrap">
<p class="crumb"><a href="{cfg['shell_dir']}">{cfg['home']}</a> › <a href="/{cfg['out']}/">{cfg['blog']}</a> › {esc(p['title'])}</p>
<h1 style="margin-top:22px">{esc(p['title'])}</h1>
<p class="post-meta">{meta_line}</p>
{cover}
</div></header>
<main><section><div class="wrap post-layout">
{side}
<article class="post-body">
{toc_m}
{p['html']}
</article></div></section>
{faq}
{related}
</main>
{re.sub(r'(<a class="wa" href=")[^"]*', lambda m: m.group(1) + wa, set_footer_lang(parts['footer'], switch), count=1)}
{parts['tail']}
{toc_js}
</body></html>
"""
    return head(lang, parts, p["meta_title"], p["meta_description"], url, p["image"], alternates, "article", extra) + body


def build_index(posts, lang, parts):
    cfg = LANG[lang]
    other = "ar" if lang == "en" else "en"
    url = f"{SITE}/{cfg['out']}/"
    o_url = f"{SITE}/{LANG[other]['out']}/"
    alternates = [(lang, url), (other, o_url), ("x-default", f"{SITE}/blog/")]
    nav = set_lang_switch(parts["nav"], f"/{LANG[other]['out']}/")
    graph = [{"@type": "Blog", "@id": url + "#blog", "name": cfg["blog_h1"], "url": url, "inLanguage": lang,
              "description": cfg["blog_desc"], "author": person(),
              "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": post_url(lang, p["slug"]),
                            "datePublished": p["date"].isoformat()} for p in posts]},
             {"@type": "BreadcrumbList", "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": cfg["home"], "item": f"{SITE}{cfg['shell_dir']}"},
                 {"@type": "ListItem", "position": 2, "name": cfg["blog"], "item": url}]}]
    grid = ('<div class="blog-grid">' + "".join(card(p, lang) for p in posts) + "</div>") if posts else f"<p>{cfg['empty']}</p>"
    body = f"""
{nav}
<header class="hero"><div class="wrap">
<p class="crumb"><a href="{cfg['shell_dir']}">{cfg['home']}</a> › {cfg['blog']}</p>
<h1 style="margin-top:22px">{cfg['blog_h1']}</h1>
<p class="lead">{cfg['blog_lead']}</p>
</div></header>
<main><section><div class="wrap">{grid}</div></section></main>
{re.sub(r'(<a class="wa" href=")[^"]*', lambda m: m.group(1) + "https://wa.me/966558720153?text=" + quote_text("مرحباً وقار، قرأت مدونتك" if lang == "ar" else "Hi Waqar, I read your blog"), set_footer_lang(parts['footer'], f"/{LANG[other]['out']}/"), count=1)}
{parts['tail']}
</body></html>
"""
    return head(lang, parts, cfg["blog_title"], cfg["blog_desc"], url, "", alternates, "website",
                ld({"@context": "https://schema.org", "@graph": graph})) + body


HOME = {
    "en": {"file": "index.html", "eyebrow": "Blog", "h": "Latest articles",
           "lead": "Practical guides on websites, online stores and SEO for businesses in Saudi Arabia.",
           "before": '<section id="faq">'},
    "ar": {"file": "ar/index.html", "eyebrow": "المدونة", "h": "أحدث المقالات",
           "lead": "مقالات عملية عن المواقع والمتاجر الإلكترونية والسيو للشركات في السعودية.",
           "before": '<section id="faq">'},
}


HOME_BLOG_SECTION = False  # blog list removed from home pages (Dec 2026); menu and footer still link to /blog/


def quote_text(t):
    from urllib.parse import quote
    return quote(t)


def update_home(posts, lang):
    h = HOME[lang]
    cfg = LANG[lang]
    page = read(h["file"])
    page = re.sub(r"\n?<!--BLOG:START-->.*?<!--BLOG:END-->\n?", "\n", page, flags=re.S)
    if posts and HOME_BLOG_SECTION:
        css = BLOG_CSS.strip()
        block = (f'<!--BLOG:START-->{css}\n<section id="blog"><div class="wrap">'
                 f'<p class="eyebrow">{h["eyebrow"]}</p><h2>{h["h"]}</h2>'
                 f'<p class="svc-lead">{h["lead"]}</p><div class="blog-grid" style="margin-top:26px">'
                 + "".join(card(p, lang, "h3") for p in posts[:3]) +
                 f'</div><p style="margin-top:22px"><a class="btn" href="/{cfg["out"]}/">{cfg["all"]}</a></p>'
                 f'</div></section>\n<!--BLOG:END-->\n')
        page = page.replace(h["before"], block + h["before"], 1)
    write(h["file"], page)


def update_sitemap(all_posts):
    path = "sitemap.xml"
    xml = read(path)
    xml = re.sub(r"\s*<url><loc>https://waqarazeem\.dev/(?:ar/)?blog/[^<]*</loc>.*?</url>", "", xml, flags=re.S)
    today = dt.date.today().isoformat()
    entries = [f'  <url><loc>{SITE}/blog/</loc><lastmod>{today}</lastmod><priority>0.7</priority></url>',
               f'  <url><loc>{SITE}/ar/blog/</loc><lastmod>{today}</lastmod><priority>0.7</priority></url>']
    for p in all_posts:
        entries.append(f'  <url><loc>{post_url(p["lang"], p["slug"])}</loc>'
                       f'<lastmod>{p["updated"].isoformat()}</lastmod><priority>0.6</priority></url>')
    xml = xml.replace("</urlset>", "\n".join(entries) + "\n</urlset>")
    write(path, xml)


def main():
    posts = {l: load_posts(l) for l in LANG}
    slugs = {l: {p["slug"] for p in posts[l]} for l in LANG}
    listing = []
    for lang in LANG:
        parts = shell_parts(lang)
        other = "ar" if lang == "en" else "en"
        out = LANG[lang]["out"]
        keep = set()
        for p in posts[lang]:
            write(f"{out}/{p['slug']}.html", build_post(p, lang, parts, posts[lang], slugs[other]))
            keep.add(f"{p['slug']}.html")
            listing.append({"lang": lang, "slug": p["slug"], "title": p["title"],
                            "date": p["date"].isoformat(), "url": post_url(lang, p["slug"])})
        write(f"{out}/index.html", build_index(posts[lang], lang, parts))
        keep.add("index.html")
        keep.add("posts.json")
        # remove pages of posts that were deleted or set to draft
        folder = os.path.join(ROOT, out)
        for name in os.listdir(folder):
            if name.endswith(".html") and name not in keep:
                os.remove(os.path.join(folder, name))
                print("removed", f"{out}/{name}")
    for lang in LANG:
        update_home(posts[lang], lang)
    write("blog/posts.json", json.dumps(listing, ensure_ascii=False, indent=1) + "\n")
    update_sitemap(posts["en"] + posts["ar"])


if __name__ == "__main__":
    main()
