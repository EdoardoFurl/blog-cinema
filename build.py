#!/usr/bin/env python3
"""
Generatore statico per BLOG CINEMA (Zine Brutalista).
Legge i file Markdown in content/reviews/ e genera il sito in dist/.
Nessuna dipendenza esterna richiesta (solo Python standard library).
"""

from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
CONTENT_DIR = ROOT / "content" / "reviews"
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"

SITE_NAME = "BLOG CINEMA 67 AURA"
SITE_TAGLINE = "Appunti di visione: analisi critica da una parte, quello che resta addosso dall'altra."


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    """Estrae frontmatter YAML semplificato e corpo Markdown."""
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw

    meta: dict[str, str] = {}
    for line in parts[1].strip().splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        meta[key.strip().lower()] = val.strip().strip('"').strip("'")
    return meta, parts[2].strip()


def split_sections(body: str) -> tuple[str, str]:
    """Divide il corpo nelle due sezioni: ## Analisi e ## Cosa resta."""
    classic_lines: list[str] = []
    emotional_lines: list[str] = []
    current = "classic"

    for line in body.splitlines():
        heading = line.strip().lower()
        if heading.startswith("## analisi"):
            current = "classic"
            continue
        if heading.startswith("## cosa resta"):
            current = "emotional"
            continue
        if current == "classic":
            classic_lines.append(line)
        else:
            emotional_lines.append(line)

    return "\n".join(classic_lines).strip(), "\n".join(emotional_lines).strip()


def md_to_html(text: str) -> str:
    """Converte Markdown essenziale (paragrafi, grassetto, corsivo, citazioni) in HTML sicuro."""
    if not text.strip():
        return "<p><em>Sezione in lavorazione.</em></p>"

    blocks = re.split(r"\n\s*\n", text.strip())
    rendered: list[str] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        is_quote = all(ln.startswith(">") for ln in lines)
        clean_lines = [ln.lstrip(">").strip() for ln in lines] if is_quote else lines
        joined = " ".join(clean_lines)
        escaped = html.escape(joined)

        # Inline formatting: **bold** e *italic*
        escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)

        if is_quote:
            rendered.append(f"<blockquote><p>{escaped}</p></blockquote>")
        else:
            rendered.append(f"<p>{escaped}</p>")

    return "\n".join(rendered)


def snap_quarter(value: float) -> float:
    """Arrotonda il voto al quarto più vicino nell'intervallo [0, 10]."""
    clamped = max(0.0, min(10.0, value))
    return round(clamped * 4) / 4


def format_rating(value: float) -> str:
    """Formatta il voto (es. 5.25, 6.75, 9.00)."""
    return f"{value:.2f}"


def render_stars(rating: float, large: bool = False) -> str:
    """Genera 10 stelle SVG con riempimento preciso al quarto (0.25, 0.50, 0.75, 1.00)."""
    stars_svg: list[str] = []
    star_path = (
        "M12 1.8l2.95 6.08 6.7.97-4.85 4.72 1.15 6.68L12 17.1l-5.95 3.15 "
        "1.15-6.68L2.35 8.85l6.7-.97L12 1.8z"
    )

    for idx in range(10):
        fill_fraction = max(0.0, min(1.0, rating - idx))
        pct = int(round(fill_fraction * 4) * 25)
        if pct == 100:
            fill_attr = "#111111"
        elif pct == 0:
            fill_attr = "none"
        else:
            fill_attr = f"url(#star-q-{pct})"

        stars_svg.append(
            f'<svg class="star-svg" viewBox="0 0 24 24" aria-hidden="true">'
            f'<path d="{star_path}" fill="{fill_attr}" stroke="#111111" stroke-width="1.6" '
            f'stroke-linejoin="miter"/>'
            f"</svg>"
        )

    size_cls = " rating-wrap--lg" if large else ""
    formatted = format_rating(rating)
    return (
        f'<div class="rating-wrap{size_cls}" aria-label="Voto {formatted} su 10 stelle">'
        f'<div class="stars-row">{"".join(stars_svg)}</div>'
        f'<span class="rating-num">[ {formatted} / 10 ]</span>'
        f"</div>"
    )


def svg_defs() -> str:
    """Definizioni SVG globali per i quarti di stella (25%, 50%, 75%)."""
    return """
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
    <linearGradient id="star-q-25" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="25%" stop-color="#111111" />
      <stop offset="25%" stop-color="transparent" />
    </linearGradient>
    <linearGradient id="star-q-50" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="50%" stop-color="#111111" />
      <stop offset="50%" stop-color="transparent" />
    </linearGradient>
    <linearGradient id="star-q-75" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="75%" stop-color="#111111" />
      <stop offset="75%" stop-color="transparent" />
    </linearGradient>
  </defs>
</svg>
""".strip()


def layout(
    title: str,
    content: str,
    active_nav: str,
    total_reviews: int,
    base_prefix: str = "",
) -> str:
    """Template HTML principale."""
    nav_items = [
        ("index", f"{base_prefix}index.html", "Indice"),
        ("archivio", f"{base_prefix}archivio.html", "Archivio"),
        ("temi", f"{base_prefix}temi.html", "Percorsi Tematici"),
        ("metodo", f"{base_prefix}metodo.html", "Metodo di Voto"),
    ]
    nav_html = "\n".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{label}</a>'
        for key, href, label in nav_items
    )

    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} — {SITE_NAME}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Space+Grotesk:wght@700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="{base_prefix}styles.css" />
</head>
<body>
  {svg_defs()}
  <div class="container">
    <header class="site-header">
      <div class="header-top">
        <span>EDIZIONE INDIPENDENTE // ARCHIVIO PERSONALE</span>
        <span>{total_reviews} SCHEDE IN CATALOGO</span>
      </div>
      <div class="masthead">
        <a href="{base_prefix}index.html"><h1 class="brand-title">{SITE_NAME}</h1></a>
        <p class="brand-tagline">{SITE_TAGLINE}</p>
      </div>
      <nav class="site-nav" aria-label="Navigazione principale">
        {nav_html}
      </nav>
    </header>

    <main>
      {content}
    </main>

    <footer class="site-footer">
      <span>{SITE_NAME} — SCALA A 10 STELLE IN QUARTI (0.25)</span>
      <span>GENERATO DA MARKDOWN LOCALE</span>
    </footer>
  </div>
  <script src="{base_prefix}app.js"></script>
</body>
</html>
"""


def load_reviews() -> list[dict]:
    """Carica e ordina tutte le recensioni da content/reviews/*.md."""
    reviews: list[dict] = []
    if not CONTENT_DIR.exists():
        return reviews

    for md_file in sorted(CONTENT_DIR.glob("*.md")):
        raw = md_file.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        classic_md, emotional_md = split_sections(body)

        try:
            rating = snap_quarter(float(meta.get("rating", "0")))
        except ValueError:
            rating = 0.0

        themes = [
            t.strip()
            for t in meta.get("themes", "").split(",")
            if t.strip()
        ]

        first_classic = classic_md.split("\n\n")[0].replace("\n", " ").strip()
        first_emotional = emotional_md.split("\n\n")[0].replace("\n", " ").strip()

        reviews.append(
            {
                "slug": md_file.stem,
                "title": meta.get("title", md_file.stem),
                "original_title": meta.get("original_title", ""),
                "director": meta.get("director", "Regia sconosciuta"),
                "year": meta.get("year", "—"),
                "duration": meta.get("duration", "—"),
                "country": meta.get("country", "—"),
                "rating": rating,
                "category": meta.get("category", "Archivio"),
                "themes": themes,
                "where_to_watch": meta.get("where_to_watch", "—"),
                "date": meta.get("date", "2026-01-01"),
                "verdict": meta.get("verdict", ""),
                "spoiler_emotional": meta.get("spoiler_emotional", "false").lower() == "true",
                "classic_html": md_to_html(classic_md),
                "emotional_html": md_to_html(emotional_md),
                "excerpt_classic": first_classic[:210] + ("…" if len(first_classic) > 210 else ""),
                "excerpt_emotional": first_emotional[:210] + ("…" if len(first_emotional) > 210 else ""),
            }
        )

    reviews.sort(key=lambda r: (r["date"], r["slug"]), reverse=True)
    total = len(reviews)
    for i, rev in enumerate(reviews):
        rev["catalog_id"] = f"#{total - i:03d}"
    return reviews


def build_index(reviews: list[dict]) -> str:
    """Costruisce la home page."""
    if not reviews:
        return layout(
            "Home",
            '<div class="page-content"><h1>Nessuna recensione</h1><p>Aggiungi file .md in content/reviews/.</p></div>',
            "index",
            0,
        )

    feat = reviews[0]
    themes_html = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in feat["themes"])

    featured_html = f"""
<div class="section-bar">
  <span>ULTIMA RECENSIONE // {feat["catalog_id"]}</span>
  <span>{html.escape(feat["date"])}</span>
</div>
<section class="featured">
  <div class="featured-left">
    <div>
      <div class="meta-line">
        <span class="tag tag--accent">{html.escape(feat["category"])}</span>
        {themes_html}
      </div>
      <h2 class="featured-title"><a href="recensioni/{feat["slug"]}.html">{html.escape(feat["title"])}</a></h2>
      <p class="featured-director">{html.escape(feat["director"])} · {html.escape(feat["year"])} · {html.escape(feat["duration"])}</p>
    </div>
    <div>
      {render_stars(feat["rating"], large=True)}
    </div>
    <div class="verdict-box">{html.escape(feat["verdict"])}</div>
    <a class="btn" href="recensioni/{feat["slug"]}.html">Leggi scheda completa →</a>
  </div>
  <div class="featured-right">
    <div class="excerpt-block">
      <h3>01 / Analisi classica</h3>
      <p>{html.escape(feat["excerpt_classic"])}</p>
    </div>
    <div class="excerpt-block">
      <h3>02 / Cosa resta (lettura emotiva)</h3>
      <p>{html.escape(feat["excerpt_emotional"])}</p>
    </div>
    <div class="meta-line">
      <span>DOVE VEDERLO: {html.escape(feat["where_to_watch"])}</span>
    </div>
  </div>
</section>
"""

    rows_html = []
    for r in reviews:
        rows_html.append(
            f'<a class="review-row" href="recensioni/{r["slug"]}.html">'
            f'<span class="row-id">{r["catalog_id"]}</span>'
            f'<div><div class="row-title">{html.escape(r["title"])}</div>'
            f'<div class="row-sub">{html.escape(r["verdict"])}</div></div>'
            f'<span class="row-sub">{html.escape(r["director"])} · {html.escape(r["year"])}</span>'
            f'<span><span class="tag">{html.escape(r["category"])}</span></span>'
            f'<span>{render_stars(r["rating"])}</span>'
            f"</a>"
        )

    list_section = f"""
<div class="section-bar">
  <span>INDICE RECENTE</span>
  <a href="archivio.html">FILTRA TUTTO →</a>
</div>
<div class="review-list">
  <div class="review-row review-row--head">
    <span>ID</span>
    <span>Film & Verdetto</span>
    <span>Regia / Anno</span>
    <span>Sezione</span>
    <span>Voto (10★)</span>
  </div>
  {"".join(rows_html)}
</div>
"""
    return layout("Indice", featured_html + list_section, "index", len(reviews))


def build_review_page(rev: dict, reviews: list[dict]) -> str:
    """Costruisce la pagina della singola recensione con Analisi + Cosa resta."""
    themes_html = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in rev["themes"])

    if rev["spoiler_emotional"]:
        emotional_body = f"""
<div class="spoiler-gate">
  <button type="button" class="btn btn--ghost" data-spoiler-toggle>Mostra lettura emotiva (contiene spoiler)</button>
</div>
<div class="prose spoiler-content is-hidden" data-spoiler-content>
  {rev["emotional_html"]}
</div>
"""
    else:
        emotional_body = f'<div class="prose">{rev["emotional_html"]}</div>'

    orig_line = (
        f' · Titolo originale: <em>{html.escape(rev["original_title"])}</em>'
        if rev["original_title"] and rev["original_title"] != rev["title"]
        else ""
    )

    body = f"""
<div class="section-bar">
  <span>SCHEDA {rev["catalog_id"]} // {html.escape(rev["category"])}</span>
  <a href="../index.html">← TORNA ALL'INDICE</a>
</div>

<section class="review-hero">
  <div class="meta-line">
    <span class="tag tag--accent">{html.escape(rev["category"])}</span>
    {themes_html}
  </div>
  <h1 class="review-hero-title">{html.escape(rev["title"])}</h1>
  <p class="featured-director">{html.escape(rev["director"])} ({html.escape(rev["year"])}){orig_line}</p>
</section>

<section class="review-specs">
  <div class="spec-cell">
    <span class="spec-label">Regia</span>
    <span class="spec-val">{html.escape(rev["director"])}</span>
  </div>
  <div class="spec-cell">
    <span class="spec-label">Anno / Paese</span>
    <span class="spec-val">{html.escape(rev["year"])} · {html.escape(rev["country"])}</span>
  </div>
  <div class="spec-cell">
    <span class="spec-label">Durata</span>
    <span class="spec-val">{html.escape(rev["duration"])}</span>
  </div>
  <div class="spec-cell">
    <span class="spec-label">Dove vederlo</span>
    <span class="spec-val">{html.escape(rev["where_to_watch"])}</span>
  </div>
</section>

<section class="review-rating-bar">
  {render_stars(rev["rating"], large=True)}
  <div class="verdict-box">{html.escape(rev["verdict"])}</div>
</section>

<section class="review-columns">
  <article class="register-block register-block--classic">
    <div class="register-header">
      <h2>Analisi Classica</h2>
      <span class="register-num">01 / FORMA &amp; SCRITTURA</span>
    </div>
    <div class="prose">
      {rev["classic_html"]}
    </div>
  </article>

  <article class="register-block register-block--emotional">
    <div class="register-header">
      <h2>Cosa resta</h2>
      <span class="register-num">02 / LETTURA EMOTIVA</span>
    </div>
    {emotional_body}
  </article>
</section>
"""
    return layout(rev["title"], body, "index", len(reviews), base_prefix="../")


def build_archive(reviews: list[dict]) -> str:
    """Costruisce la pagina archivio con filtri client-side."""
    categories = sorted({r["category"] for r in reviews})
    cat_options = "\n".join(
        f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in categories
    )

    rows_html = []
    for r in reviews:
        search_blob = f'{r["title"]} {r["director"]} {" ".join(r["themes"])} {r["year"]}'
        rows_html.append(
            f'<a class="review-row" href="recensioni/{r["slug"]}.html" '
            f'data-review-row data-category="{html.escape(r["category"])}" '
            f'data-rating="{r["rating"]}" data-year="{html.escape(r["year"])}" '
            f'data-date="{html.escape(r["date"])}" data-search="{html.escape(search_blob)}">'
            f'<span class="row-id">{r["catalog_id"]}</span>'
            f'<div><div class="row-title">{html.escape(r["title"])}</div>'
            f'<div class="row-sub">{html.escape(r["verdict"])}</div></div>'
            f'<span class="row-sub">{html.escape(r["director"])} · {html.escape(r["year"])}</span>'
            f'<span><span class="tag">{html.escape(r["category"])}</span></span>'
            f'<span>{render_stars(r["rating"])}</span>'
            f"</a>"
        )

    content = f"""
<div class="section-bar">
  <span>ARCHIVIO COMPLETO</span>
  <span data-archive-count>{len(reviews)} FILM</span>
</div>

<div class="filter-bar">
  <div class="filter-group">
    <label for="filter-search">Cerca</label>
    <input id="filter-search" type="search" placeholder="Titolo, regista, tema…" />
  </div>
  <div class="filter-group">
    <label for="filter-category">Sezione</label>
    <select id="filter-category">
      <option value="all">Tutte</option>
      {cat_options}
    </select>
  </div>
  <div class="filter-group">
    <label for="filter-rating">Voto min.</label>
    <select id="filter-rating">
      <option value="0">Tutti</option>
      <option value="6">6.00+</option>
      <option value="7">7.00+</option>
      <option value="8">8.00+</option>
      <option value="9">9.00+</option>
    </select>
  </div>
  <div class="filter-group">
    <label for="filter-sort">Ordina</label>
    <select id="filter-sort">
      <option value="date-desc">Più recenti</option>
      <option value="rating-desc">Voto più alto</option>
      <option value="rating-asc">Voto più basso</option>
      <option value="year-desc">Anno film</option>
    </select>
  </div>
</div>

<div class="review-list" data-archive-list>
  {"".join(rows_html)}
</div>
"""
    return layout("Archivio", content, "archivio", len(reviews))


def build_themes(reviews: list[dict]) -> str:
    """Raggruppa i film per percorsi tematici emotivi."""
    by_theme: dict[str, list[dict]] = {}
    for r in reviews:
        for t in r["themes"]:
            by_theme.setdefault(t, []).append(r)

    cards = []
    for theme in sorted(by_theme.keys()):
        items = "".join(
            f'<li><a href="recensioni/{r["slug"]}.html">{html.escape(r["title"])} ({html.escape(r["year"])})</a>'
            f'<span class="row-id">[ {format_rating(r["rating"])} ]</span></li>'
            for r in by_theme[theme]
        )
        cards.append(
            f'<section class="theme-card">'
            f'<h2>{html.escape(theme)}</h2>'
            f'<ul class="theme-links">{items}</ul>'
            f"</section>"
        )

    content = f"""
<div class="section-bar">
  <span>PERCORSI TEMATICI</span>
  <span>{len(by_theme)} TEMI ATTIVI</span>
</div>
<div class="themes-grid">
  {"".join(cards)}
</div>
"""
    return layout("Percorsi Tematici", content, "temi", len(reviews))


def build_method(reviews: list[dict]) -> str:
    """Pagina metodo di voto a 10 stelle divise in quarti + struttura doppio registro."""
    content = """
<div class="section-bar">
  <span>MANIFESTO &amp; SCALA DI VALUTAZIONE</span>
  <span>SISTEMA 10 ★ / 0.25</span>
</div>
<div class="page-content">
  <h1>Come leggo i film e come voto</h1>
  <p>
    Ogni scheda di <strong>BLOG CINEMA</strong> è divisa in due parti distinte perché guardare un film
    non è mai un atto solo tecnico né solo emotivo.
  </p>
  <p>
    Nella sezione <strong>01 / Analisi Classica</strong> valuto regia, scrittura, ritmo, messa in scena
    e recitazione. Nella sezione <strong>02 / Cosa resta</strong> tolgo la distanza critica e racconto
    il significato personale che attribuisco al film e perché mi ha lasciato qualcosa.
  </p>

  <h2>La scala in 10 stelle a quarti</h2>
  <p>
    Il voto va da <strong>0.00</strong> a <strong>10.00</strong> con scatti da un quarto di stella
    (<code>0.25</code>, <code>0.50</code>, <code>0.75</code>). I quarti servono a distinguere le sfumature
    senza rinunciare a una lettura immediata.
  </p>

  <table class="scale-table">
    <thead>
      <tr>
        <th>Intervallo</th>
        <th>Significato</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>9.00 – 10.00</td><td>Opere necessarie. Cambiano il modo di guardare o restano per anni.</td></tr>
      <tr><td>8.00 – 8.75</td><td>Film eccellenti, solidi nella forma e forti nell'impronta emotiva.</td></tr>
      <tr><td>7.00 – 7.75</td><td>Buon cinema, consigliato, con qualche limite o calo di tensione.</td></tr>
      <tr><td>5.50 – 6.75</td><td>Interessanti a tratti o risolti a metà; valgono la visione con riserve.</td></tr>
      <tr><td>0.00 – 5.25</td><td>Operazioni mancate, stanche o che non riescono a comunicare nulla.</td></tr>
    </tbody>
  </table>
</div>
"""
    return layout("Metodo di Voto", content, "metodo", len(reviews))


def build() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "recensioni").mkdir(parents=True, exist_ok=True)

    # Copia statici
    for asset in STATIC_DIR.iterdir():
        if asset.is_file():
            shutil.copy2(asset, DIST_DIR / asset.name)

    reviews = load_reviews()

    (DIST_DIR / "index.html").write_text(build_index(reviews), encoding="utf-8")
    (DIST_DIR / "archivio.html").write_text(build_archive(reviews), encoding="utf-8")
    (DIST_DIR / "temi.html").write_text(build_themes(reviews), encoding="utf-8")
    (DIST_DIR / "metodo.html").write_text(build_method(reviews), encoding="utf-8")

    for rev in reviews:
        out_path = DIST_DIR / "recensioni" / f'{rev["slug"]}.html'
        out_path.write_text(build_review_page(rev, reviews), encoding="utf-8")

    print(f"Generato BLOG CINEMA in {DIST_DIR} ({len(reviews)} recensioni).")


if __name__ == "__main__":
    build()
