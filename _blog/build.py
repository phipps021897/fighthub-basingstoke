#!/usr/bin/env python3
"""Build the Fight Hub Basingstoke blog.

Source posts live in _blog/posts/<slug>.html (a few `key: value` lines, a
`---` line, then the article body as HTML). Running this script writes:

  blog/index.html              the blog listing page
  blog/<slug>/index.html       one page per post
  sitemap.xml                  the block between the blog markers
  index.html                   the "From the blog" block between its markers

Run from anywhere:  python3 _blog/build.py

The _blog folder starts with an underscore so GitHub Pages does not publish it.
In a post body, write links to other site pages as {{root}}page.html and to
other posts as {{root}}blog/<slug>/ so they resolve from any depth.
"""

import html
import json
import math
import pathlib
import re
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "_blog" / "posts"
SITE = "https://fighthubbasingstoke.co.uk"
CSS_VERSION = "4"
JS_VERSION = "2"
ORG_NAME = "Fight Hub Basingstoke"

NAV = [
    ("index.html", "Home"),
    ("classes.html", "Classes"),
    ("timetable.html", "Timetable"),
    ("gallery.html", "Gallery"),
    ("reviews.html", "Reviews"),
    ("membership.html", "Membership"),
    ("about.html", "About"),
    ("blog/", "Blog"),
    ("location.html", "Location"),
    ("contact.html", "Contact"),
    ("sponsored-by.html", "Sponsors"),
]


def esc(text):
    return html.escape(text, quote=True)


def strip_tags(fragment):
    text = re.sub(r"<[^>]+>", "", fragment)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def load_posts():
    posts = []
    for path in sorted(POSTS_DIR.glob("*.html")):
        head, sep, body = path.read_text().partition("\n---\n")
        if not sep:
            raise SystemExit(f"{path.name}: missing '---' line between the header and the body")
        meta = {}
        for line in head.splitlines():
            if line.strip():
                key, _, value = line.partition(":")
                meta[key.strip()] = value.strip()
        for key in ("title", "description", "date", "category", "image", "image_alt", "excerpt"):
            if key not in meta:
                raise SystemExit(f"{path.name}: missing '{key}:' in the header")
        meta["slug"] = path.stem
        meta["body"] = body.strip()
        meta["url"] = f"{SITE}/blog/{path.stem}/"
        meta.setdefault("seo_title", f"{meta['title']} | Fight Hub Basingstoke")
        meta.setdefault("updated", meta["date"])
        meta.setdefault("image_pos", "center")
        meta.setdefault("order", "50")
        words = len(strip_tags(meta["body"]).split())
        meta["minutes"] = max(2, math.ceil(words / 200))
        meta["faqs"] = [
            (strip_tags(q), strip_tags(a))
            for q, a in re.findall(
                r'<details class="faq-item"[^>]*>\s*<summary>(.*?)</summary>(.*?)</details>',
                meta["body"],
                flags=re.S,
            )
        ]
        posts.append(meta)
    # Newest first; `order` breaks ties between posts published on the same day.
    posts.sort(key=lambda p: (-date.fromisoformat(p["date"]).toordinal(), int(p["order"])))
    return posts


def head_html(root, title, description, canonical, image, json_ld, og_type="website"):
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{ORG_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}/images/{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&amp;family=Inter:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}css/styles.css?v={CSS_VERSION}">
<script type="application/ld+json">
{json.dumps(json_ld, indent=2, ensure_ascii=False)}
</script>
</head>
<body>
"""


def header_html(root):
    items = []
    for href, label in NAV:
        current = ' aria-current="page"' if label == "Blog" else ""
        items.append(f'      <li><a href="{root}{href}"{current}>{label}</a></li>')
    return f"""
<header class="site-header">
  <nav class="nav" aria-label="Primary">
    <a href="{root}index.html" class="nav-logo"><img src="{root}images/logo.png" alt="Fight Hub Basingstoke"></a>
    <ul class="nav-links" id="nav-links">
{chr(10).join(items)}
    </ul>
    <div class="nav-cta">
      <a href="{root}membership.html" class="btn btn-outline">Free Trial</a>
      <button class="nav-toggle" aria-label="Toggle menu" aria-expanded="false" aria-controls="nav-links">☰</button>
    </div>
  </nav>
</header>
"""


def footer_html(root):
    return f"""
<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div>
        <a href="{root}index.html" class="nav-logo"><img src="{root}images/logo.png" alt="Fight Hub Basingstoke"></a>
        <p style="margin-top:16px;">Basingstoke's boxing, Muay Thai, K1 &amp; MMA gym. Classes for kids, youth and adults, every level welcome.</p>
        <div class="footer-social">
          <a href="https://www.facebook.com/profile.php?id=61554435848259" aria-label="Facebook" target="_blank" rel="noopener">f</a>
          <a href="https://www.instagram.com/fighthubbasingstoke" aria-label="Instagram" target="_blank" rel="noopener">ig</a>
        </div>
      </div>
      <div>
        <h4>Quick Links</h4>
        <ul>
          <li><a href="{root}classes.html">Classes</a></li>
          <li><a href="{root}timetable.html">Timetable</a></li>
          <li><a href="{root}gallery.html">Gallery</a></li>
          <li><a href="{root}reviews.html">Reviews</a></li>
          <li><a href="{root}membership.html">Membership</a></li>
          <li><a href="{root}about.html">About</a></li>
          <li><a href="{root}contact.html">Contact</a></li>
          <li><a href="{root}first-class-guide.html">First Class Guide</a></li>
          <li><a href="{root}combat-sports-styles-explained.html">Styles Explained</a></li>
          <li><a href="{root}faq.html">FAQs</a></li>
          <li><a href="{root}blog/">Blog</a></li>
        </ul>
      </div>
      <div>
        <h4>Programmes</h4>
        <ul>
          <li><a href="{root}boxing-basingstoke.html">Boxing in Basingstoke</a></li>
          <li><a href="{root}muay-thai-basingstoke.html">Muay Thai &amp; Kickboxing</a></li>
          <li><a href="{root}k1-basingstoke.html">K1 in Basingstoke</a></li>
          <li><a href="{root}mma-basingstoke.html">MMA Training</a></li>
          <li><a href="{root}classes.html">Kids &amp; Youth Classes</a></li>
          <li><a href="{root}classes.html">BoxFit</a></li>
        </ul>
      </div>
      <div>
        <h4>Visit Us</h4>
        <ul>
          <li>Unit 34, Stroudley Road</li>
          <li>Basingstoke, Hampshire RG24 8UP</li>
          <li><a href="{root}location.html">Get Directions</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>&copy; <span data-year>2026</span> Fight Hub Basingstoke. All rights reserved.</span>
      <span>Boxing, Muay Thai, K1 &amp; MMA Gym, Basingstoke, Hampshire</span>
      <span>Website by <a href="{root}sponsored-by.html" style="color:var(--color-text-muted);">Synapx</a></span>
    </div>
  </div>
</footer>

<script src="{root}js/main.js?v={JS_VERSION}"></script>
</body>
</html>
"""


def card_html(root, post, heading="h3", indent="        "):
    lines = [
        f'<a class="post-card" href="{root}blog/{post["slug"]}/">',
        f'  <div class="post-card__media"><img src="{root}images/{post["image"]}" alt="{esc(post["image_alt"])}" loading="lazy" style="object-position:{post["image_pos"]};"></div>',
        '  <div class="post-card__body">',
        f'    <span class="post-card__meta">{esc(post["category"])} · {post["minutes"]} min read</span>',
        f'    <{heading}>{esc(post["title"])}</{heading}>',
        f'    <p>{esc(post["excerpt"])}</p>',
        '    <span class="card-link">Read article →</span>',
        "  </div>",
        "</a>",
    ]
    return "\n".join(indent + line for line in lines)


def cta_html(root):
    return f"""
  <section class="cta-band">
    <div class="container">
      <h2>Train With Us in Basingstoke</h2>
      <p>Boxing, K1 kickboxing, kids and youth classes and BoxFit — book a free trial and see what Fight Hub is all about.</p>
      <a href="{root}membership.html" class="btn" style="background:#fff;color:var(--color-primary);">Book Free Trial</a>
    </div>
  </section>"""


def publisher():
    return {
        "@type": "Organization",
        "name": ORG_NAME,
        "url": f"{SITE}/",
        "logo": {"@type": "ImageObject", "url": f"{SITE}/images/logo.png"},
    }


def build_post(post, posts):
    root = "../../"
    graph = [
        {
            "@type": "BlogPosting",
            "headline": post["title"],
            "description": post["description"],
            "image": f"{SITE}/images/{post['image']}",
            "datePublished": post["date"],
            "dateModified": post["updated"],
            "author": publisher(),
            "publisher": publisher(),
            "mainEntityOfPage": post["url"],
            "articleSection": post["category"],
            "inLanguage": "en-GB",
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
                {"@type": "ListItem", "position": 3, "name": post["title"], "item": post["url"]},
            ],
        },
    ]
    if post["faqs"]:
        graph.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in post["faqs"]
                ],
            }
        )
    json_ld = {"@context": "https://schema.org", "@graph": graph}

    others = [p for p in posts if p["slug"] != post["slug"]][:3]
    more = ""
    if others:
        cards = "\n".join(card_html(root, p) for p in others)
        more = f"""
  <section class="section section--alt">
    <div class="container">
      <div class="section-head align-left">
        <p class="eyebrow">Keep Reading</p>
        <h2>More From the Blog</h2>
      </div>
      <div class="post-grid">
{cards}
      </div>
    </div>
  </section>"""

    caption = f'\n      <p class="article-caption">{esc(post["caption"])}</p>' if post.get("caption") else ""
    hero_margin = "" if post.get("caption") else ' style="margin-bottom:40px;"'
    body = post["body"].replace("{{root}}", root)

    page = (
        head_html(root, post["seo_title"], post["description"], post["url"], post["image"], json_ld, "article")
        + header_html(root)
        + f"""
<main>
  <article>
    <header class="article-head">
      <div class="article-wrap">
        <p class="breadcrumbs"><a href="{root}index.html">Home</a> / <a href="{root}blog/">Blog</a> / {esc(post["title"])}</p>
        <p class="eyebrow">{esc(post["category"])}</p>
        <h1>{esc(post["title"])}</h1>
        <p class="article-meta"><span>By Fight Hub Basingstoke</span><time datetime="{post["date"]}">{long_date(post["date"])}</time><span>{post["minutes"]} min read</span></p>
      </div>
    </header>
    <div class="article-wrap">
      <figure class="article-hero photo-frame"{hero_margin}><img src="{root}images/{post["image"]}" alt="{esc(post["image_alt"])}" loading="eager" style="object-position:{post["image_pos"]};"></figure>{caption}
      <div class="prose">
{body}
      </div>
    </div>
  </article>
{more}
{cta_html(root)}
</main>
"""
        + footer_html(root)
    )
    out = ROOT / "blog" / post["slug"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)


def build_index(posts):
    root = "../"
    title = "Blog | Boxing, Kickboxing & Fighter Stories | Fight Hub Basingstoke"
    description = (
        "Training advice, beginner guides and fighter stories from Fight Hub Basingstoke — "
        "boxing, K1 kickboxing, Muay Thai and MMA in Basingstoke."
    )
    json_ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "Fight Hub Basingstoke Blog",
        "description": description,
        "url": f"{SITE}/blog/",
        "publisher": publisher(),
        "blogPost": [
            {"@type": "BlogPosting", "headline": p["title"], "url": p["url"], "datePublished": p["date"]}
            for p in posts
        ],
    }
    cards = "\n".join(card_html(root, p, heading="h2") for p in posts)
    page = (
        head_html(root, title, description, f"{SITE}/blog/", "gallery-team-photo.jpg", json_ld)
        + header_html(root)
        + f"""
<main>
  <section class="page-header">
    <div class="container">
      <p class="breadcrumbs"><a href="{root}index.html">Home</a> / Blog</p>
      <p class="eyebrow">Fight Hub Blog</p>
      <h1>Training Advice &amp; Fighter Stories</h1>
      <p>Beginner guides, fitness advice and stories from the boxers and kickboxers training with us in Basingstoke.</p>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <div class="post-grid">
{cards}
      </div>
    </div>
  </section>
{cta_html(root)}
</main>
"""
        + footer_html(root)
    )
    out = ROOT / "blog" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)


def replace_block(path, start, end, new_inner):
    text = path.read_text()
    if start not in text or end not in text:
        raise SystemExit(f"{path.name}: markers {start} / {end} not found")
    before, _, rest = text.partition(start)
    _, _, after = rest.partition(end)
    path.write_text(before + start + "\n" + new_inner + "\n" + end + after)


def build_sitemap(posts):
    newest = max(p["updated"] for p in posts)
    entries = [
        f"  <url>\n    <loc>{SITE}/blog/</loc>\n    <lastmod>{newest}</lastmod>\n    <priority>0.8</priority>\n  </url>"
    ]
    for p in posts:
        entries.append(
            f"  <url>\n    <loc>{p['url']}</loc>\n    <lastmod>{p['updated']}</lastmod>\n    <priority>0.7</priority>\n  </url>"
        )
    replace_block(ROOT / "sitemap.xml", "  <!-- blog:start -->", "  <!-- blog:end -->", "\n".join(entries))


def build_home_teaser(posts):
    cards = "\n".join(card_html("", p) for p in posts[:3])
    inner = f"""  <section class="section">
    <div class="container">
      <div class="section-head">
        <p class="eyebrow">From the Blog</p>
        <h2>Training Advice &amp; Fighter Stories</h2>
      </div>
      <div class="post-grid">
{cards}
      </div>
      <p class="text-center" style="margin-top:28px;"><a href="blog/" class="btn btn-outline">Read the Blog</a></p>
    </div>
  </section>"""
    replace_block(ROOT / "index.html", "  <!-- blog-teaser:start -->", "  <!-- blog-teaser:end -->", inner)


def main():
    posts = load_posts()
    if not posts:
        raise SystemExit("No posts found in _blog/posts/")
    known = {p["slug"] for p in posts}
    for post in posts:
        for slug in re.findall(r"\{\{root\}\}blog/([a-z0-9-]+)/", post["body"]):
            if slug not in known:
                raise SystemExit(f"{post['slug']}: links to a post that does not exist: {slug}")
        for page in re.findall(r"\{\{root\}\}([a-z0-9-]+\.html)", post["body"]):
            if not (ROOT / page).exists():
                raise SystemExit(f"{post['slug']}: links to a page that does not exist: {page}")
        if not (ROOT / "images" / post["image"]).exists():
            raise SystemExit(f"{post['slug']}: image not found: images/{post['image']}")
        build_post(post, posts)
    build_index(posts)
    build_sitemap(posts)
    build_home_teaser(posts)
    print(f"Built {len(posts)} posts:")
    for p in posts:
        print(f"  /blog/{p['slug']}/  ({p['minutes']} min, {len(p['faqs'])} FAQs)")


if __name__ == "__main__":
    main()
