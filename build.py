#!/usr/bin/env python3
"""Gera o site soneh.com.br a partir de projetos.json e do diario.json de cada projeto.

Uso:
  python3 build.py                              # busca os dados no GitHub
  python3 build.py --local sense=../soneh-sense/docs/diario.json   # teste offline

Só usa a biblioteca padrão do Python. Saída em _site/.
"""
import argparse, datetime as dt, html, json, os, shutil, sys, urllib.request
from pathlib import Path
from urllib.parse import urljoin

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "_site"
CACHE = RAIZ / "data" / "cache"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
e = html.escape


# ---------- dados ----------
def baixar(url, token=None):
    req = urllib.request.Request(url, headers={"User-Agent": "soneh-site-build"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def aviso(msg):
    # aparece como alerta amarelo no log do GitHub Actions
    print(f"::warning::{msg}" if os.getenv("GITHUB_ACTIONS") else f"AVISO: {msg}", file=sys.stderr)


def carregar_projeto(p, locais, token):
    slug = p["slug"]
    if slug in locais:
        dados = json.loads(Path(locais[slug]).read_text(encoding="utf-8"))
    else:
        url = f"https://raw.githubusercontent.com/{p['repo']}/{p.get('branch', 'main')}/{p['dados']}"
        try:
            dados = baixar(url)
            CACHE.mkdir(parents=True, exist_ok=True)
            (CACHE / f"{slug}.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as ex:
            cache = CACHE / f"{slug}.json"
            if not cache.exists():
                raise SystemExit(f"Não consegui ler {url} ({ex}) e não há cópia em {cache}.")
            aviso(f"{slug}: usando cópia guardada, falha ao ler {url} ({ex})")
            dados = json.loads(cache.read_text(encoding="utf-8"))
    # data do último envio ao repositório (opcional)
    p["ultimo_push"] = None
    if slug not in locais:
        try:
            info = baixar(f"https://api.github.com/repos/{p['repo']}", token)
            p["ultimo_push"] = info.get("pushed_at", "")[:10] or None
        except Exception as ex:
            aviso(f"{slug}: sem data do GitHub ({ex})")
    p["status"] = dados.get("status", [])
    p["equipamentos"] = dados.get("equipamentos", [])
    base = p.get("site", "").rstrip("/") + "/"
    entradas = []
    for i, ent in enumerate(dados.get("entradas", [])):
        ent = dict(ent)
        if ent.get("foto") and not ent["foto"].startswith("http"):
            ent["foto"] = urljoin(base, ent["foto"])
        ent["projeto"] = p
        ent["_ordem"] = i
        entradas.append(ent)
    entradas.sort(key=lambda x: (x.get("data", ""), -x["_ordem"]), reverse=True)
    for i, ent in enumerate(entradas):
        ent["ancora"] = f"{ent.get('data','')}-{i}"
    p["entradas"] = entradas
    datas = [x.get("data", "") for x in entradas] + [p["ultimo_push"] or ""]
    p["atualizado"] = max(datas) if any(datas) else None
    return p


# ---------- helpers de HTML ----------
def data_br(iso):
    try:
        d = dt.date.fromisoformat(iso[:10])
        return f"{d.day} {MESES[d.month - 1]} {d.year}"
    except Exception:
        return e(iso or "")


def classe_estado(estado):
    s = (estado or "").lower()
    if any(k in s for k in ("pronto", "funcionando", "estável", "estavel", "em teste", "testando")):
        return "t-ok"
    if any(k in s for k in ("próxima", "proxima", "planejad", "em breve")):
        return "t-prox"
    if "pesquisa" in s or "estudo" in s:
        return "t-pesq"
    return "t-neutro"


LOGO = ('<svg width="30" height="30" viewBox="0 0 32 32" fill="none" aria-hidden="true">'
        '<rect x="1.5" y="1.5" width="29" height="29" rx="9" stroke="#3DDC97" stroke-width="2"/>'
        '<path d="M10 21.5 16 10.5 22 21.5Z" stroke="#3DDC97" stroke-width="1.6" stroke-linejoin="round" opacity=".55"/>'
        '<circle cx="16" cy="10.5" r="2.6" fill="#3DDC97"/><circle cx="10" cy="21.5" r="2.6" fill="#3DDC97"/>'
        '<circle cx="22" cy="21.5" r="2.6" fill="#3DDC97"/></svg>')


def pagina(marca, titulo, descricao, corpo, prefixo, caminho, og_img=None):
    url = marca["dominio"].rstrip("/") + caminho
    og = f'<meta property="og:image" content="{e(og_img)}">' if og_img else ""
    contato = rodape_links(marca)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:url" content="{e(url)}">
{og}
<link rel="alternate" type="application/rss+xml" title="Diário SONEH" href="{prefixo}feed.xml">
<link rel="icon" href="{prefixo}assets/icone.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefixo}assets/estilo.css">
</head>
<body>
<header class="topo"><div class="wrap">
<a class="logo" href="{prefixo}">{LOGO}<span>SONEH</span></a>
<nav><a href="{prefixo}#projetos">Projetos</a><a href="{prefixo}#novidades">Novidades</a><a href="{prefixo}#sobre">Sobre</a><a href="{prefixo}#contato">Contato</a></nav>
</div></header>
<main>
{corpo}
</main>
<footer><div class="wrap">
<span>© {dt.date.today().year} SONEH · Feito no {e(marca.get('local','Brasil').split(',')[0])}</span>
<span class="links">{contato}<a href="{prefixo}feed.xml">RSS</a></span>
</div></footer>
</body>
</html>
"""


def rodape_links(m):
    out = []
    if m.get("github"):
        out.append(f'<a href="{e(m["github"])}">GitHub</a>')
    if m.get("linkedin"):
        out.append(f'<a href="{e(m["linkedin"])}">LinkedIn</a>')
    if m.get("email"):
        out.append(f'<a href="mailto:{e(m["email"])}">E-mail</a>')
    return "".join(out)


def cartao_entrada(ent, prefixo, mostrar_projeto=True, foto=True):
    p = ent["projeto"]
    link = f'{prefixo}projetos/{p["slug"]}/#{ent["ancora"]}'
    tags = "".join(f"<span>{e(t)}</span>" for t in ent.get("tags", []))
    proj = f'<a class="proj" href="{prefixo}projetos/{p["slug"]}/">{e(p["nome"])}</a>' if mostrar_projeto else ""
    img = (f'<img src="{e(ent["foto"])}" alt="{e(ent.get("titulo",""))}" loading="lazy">'
           if foto and ent.get("foto") else "")
    return f"""<article class="entrada" id="{e(ent['ancora'])}">
<time datetime="{e(ent.get('data',''))}">{data_br(ent.get('data',''))}</time>
<div>{proj}<h3><a href="{link}">{e(ent.get('titulo',''))}</a></h3>
<p>{e(ent.get('texto',''))}</p>{img}
<div class="tags">{tags}</div></div>
</article>"""


# ---------- páginas ----------
def home(marca, projetos):
    pref = ""
    cards = []
    for p in projetos:
        chips = "".join(f'<li><span class="tag {classe_estado(s.get("estado"))}">{e(s.get("estado",""))}</span>{e(s.get("nome",""))}</li>'
                        for s in p["status"][:4])
        ult = f'<p class="meta">Atualizado em {data_br(p["atualizado"])}</p>' if p.get("atualizado") else ""
        cards.append(f"""<a class="projeto" href="projetos/{p['slug']}/">
<div class="projeto-topo"><span class="pill">{e(p.get('fase',''))}</span>{ult}</div>
<h3>{e(p['nome'])}</h3>
<p class="frase">{e(p.get('frase',''))}</p>
<p>{e(p.get('resumo',''))}</p>
<ul class="estados">{chips}</ul>
<span class="mais">Ver projeto →</span>
</a>""")
    todas = sorted((x for p in projetos for x in p["entradas"]), key=lambda x: x.get("data", ""), reverse=True)[:6]
    novidades = "\n".join(cartao_entrada(x, pref, foto=False) for x in todas) or "<p>Nenhuma novidade ainda.</p>"
    n_proj, n_ent = len(projetos), sum(len(p["entradas"]) for p in projetos)
    contato = []
    if marca.get("github"):
        contato.append(f'<a class="btn s" href="{e(marca["github"])}">GitHub</a>')
    if marca.get("linkedin"):
        contato.append(f'<a class="btn s" href="{e(marca["linkedin"])}">LinkedIn</a>')
    if marca.get("email"):
        contato.append(f'<a class="btn p" href="mailto:{e(marca["email"])}">{e(marca["email"])}</a>')
    corpo = f"""
<section class="hero"><div class="wrap">
<span class="pill">Laboratório brasileiro · {e(marca.get('local',''))}</span>
<h1>{e(marca['frase']).replace(', construídos', ',<br><span class="acc">construídos').replace('público.', 'público.</span>')}</h1>
<p class="lead">{e(marca['descricao'])}</p>
<div class="btns"><a class="btn p" href="#projetos">Ver projetos</a><a class="btn s" href="#novidades">Últimas do laboratório</a></div>
<dl class="numeros"><div><dt>{n_proj}</dt><dd>{'projeto aberto' if n_proj == 1 else 'projetos abertos'}</dd></div>
<div><dt>{n_ent}</dt><dd>{'registro no diário' if n_ent == 1 else 'registros no diário'}</dd></div>
<div><dt>100%</dt><dd>processamento local</dd></div></dl>
</div></section>

<section id="projetos" class="alt"><div class="wrap">
<h2>Projetos</h2>
<div class="grade">{''.join(cards)}</div>
<p class="nota">Novos projetos entram aqui conforme forem abertos.</p>
</div></section>

<section id="novidades"><div class="wrap">
<h2>Últimas do laboratório</h2>
<div class="diario">{novidades}</div>
</div></section>

<section id="sobre" class="alt"><div class="wrap">
<h2>Como a SONEH trabalha</h2>
<div class="grade tres">
<div class="card"><h3>Local primeiro</h3><p>O processamento acontece no próprio dispositivo ou no servidor da casa. Nada depende de nuvem para funcionar.</p></div>
<div class="card"><h3>Estado real</h3><p>Cada capacidade aparece com o estado em que está: pesquisa, próxima fase ou em teste. Nada aqui é promessa de produto pronto.</p></div>
<div class="card"><h3>Código aberto e documentado</h3><p>Firmware, integrações e diário ficam no GitHub. O site lê o diário de cada projeto e se atualiza sozinho.</p></div>
</div>
</div></section>

<section id="contato"><div class="wrap contato">
<div><h2>Contato</h2><p class="lead">Quer acompanhar, testar um protótipo ou conversar sobre um projeto? Fale com {e(marca.get('autor','a SONEH'))}.</p></div>
<div class="btns">{''.join(contato)}</div>
</div></section>
"""
    return pagina(marca, f"{marca['nome']} — {marca['frase']}", marca["descricao"], corpo, pref, "/")


def pagina_projeto(marca, p):
    pref = "../../"
    estados = "".join(f'<div class="card"><span class="tag {classe_estado(s.get("estado"))}">{e(s.get("estado",""))}</span>'
                      f'<h3>{e(s.get("nome",""))}</h3><p>{e(s.get("texto",""))}</p></div>' for s in p["status"])
    equip = "".join(f'<li><span class="num">{e(str(q.get("qtd","")))}×</span> <strong>{e(q.get("nome",""))}</strong>'
                    f'<span class="mut"> — {e(q.get("papel",""))}</span></li>' for q in p["equipamentos"])
    diario = "\n".join(cartao_entrada(x, pref, mostrar_projeto=False) for x in p["entradas"]) or "<p>Diário vazio.</p>"
    botoes = []
    if p.get("site"):
        botoes.append(f'<a class="btn p" href="{e(p["site"])}">Site do projeto</a>')
    if p.get("repo"):
        botoes.append(f'<a class="btn s" href="https://github.com/{e(p["repo"])}">Código no GitHub</a>')
    ult = f' · atualizado em {data_br(p["atualizado"])}' if p.get("atualizado") else ""
    foto = next((x["foto"] for x in p["entradas"] if x.get("foto")), None)
    corpo = f"""
<section class="hero proj-hero"><div class="wrap">
<p class="migalha"><a href="{pref}#projetos">Projetos</a> / {e(p['nome'])}</p>
<span class="pill">{e(p.get('fase',''))}{ult}</span>
<h1>{e(p['nome'])}</h1>
<p class="frase grande">{e(p.get('frase',''))}</p>
<p class="lead">{e(p.get('resumo',''))}</p>
<div class="btns">{''.join(botoes)}</div>
</div></section>
{f'<section class="alt"><div class="wrap"><h2>O que ele detecta hoje</h2><div class="grade">{estados}</div></div></section>' if estados else ''}
{f'<section><div class="wrap"><h2>Equipamentos</h2><ul class="equip">{equip}</ul></div></section>' if equip else ''}
<section id="diario" class="alt"><div class="wrap">
<h2>Diário de construção</h2>
<div class="diario">{diario}</div>
</div></section>
"""
    return pagina(marca, f"{p['nome']} — {p.get('frase','')}", p.get("resumo", ""), corpo, pref,
                  f"/projetos/{p['slug']}/", foto)


def feed(marca, projetos):
    base = marca["dominio"].rstrip("/")
    itens = sorted((x for p in projetos for x in p["entradas"]), key=lambda x: x.get("data", ""), reverse=True)[:30]
    def rfc(d):
        try:
            return dt.datetime.fromisoformat(d[:10]).strftime("%a, %d %b %Y 12:00:00 -0300")
        except Exception:
            return ""
    xs = []
    for x in itens:
        link = f"{base}/projetos/{x['projeto']['slug']}/#{x['ancora']}"
        xs.append(f"<item><title>{e(x['projeto']['nome'] + ': ' + x.get('titulo',''))}</title><link>{e(link)}</link>"
                  f"<guid isPermaLink=\"false\">{e(x['projeto']['slug'] + ':' + x.get('data','') + ':' + x.get('titulo',''))}</guid>"
                  f"<pubDate>{rfc(x.get('data',''))}</pubDate><description>{e(x.get('texto',''))}</description></item>")
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Diário SONEH</title>'
            f"<link>{base}/</link><description>{e(marca['descricao'])}</description><language>pt-BR</language>"
            + "".join(xs) + "</channel></rss>\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="append", default=[], help="slug=caminho/do/diario.json (teste offline)")
    args = ap.parse_args()
    locais = dict(x.split("=", 1) for x in args.local)
    cfg = json.loads((RAIZ / "projetos.json").read_text(encoding="utf-8"))
    marca = cfg["marca"]
    token = os.getenv("GITHUB_TOKEN")
    projetos = [carregar_projeto(dict(p), locais, token) for p in cfg["projetos"]]

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(RAIZ / "static", SAIDA)
    (SAIDA / "index.html").write_text(home(marca, projetos), encoding="utf-8")
    for p in projetos:
        d = SAIDA / "projetos" / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina_projeto(marca, p), encoding="utf-8")
    (SAIDA / "feed.xml").write_text(feed(marca, projetos), encoding="utf-8")
    base = marca["dominio"].rstrip("/")
    urls = [f"{base}/"] + [f"{base}/projetos/{p['slug']}/" for p in projetos]
    (SAIDA / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                       + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>\n", encoding="utf-8")
    (SAIDA / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    (SAIDA / "CNAME").write_text(base.split("://", 1)[1] + "\n", encoding="utf-8")
    (SAIDA / ".nojekyll").write_text("", encoding="utf-8")
    (SAIDA / "404.html").write_text(pagina(marca, "Página não encontrada — SONEH", "Página não encontrada.",
        '<section class="hero"><div class="wrap"><h1>Página não encontrada.</h1>'
        '<p class="lead">O endereço pode ter mudado com o site novo.</p>'
        '<div class="btns"><a class="btn p" href="/">Ir para o início</a></div></div></section>', "/", "/404.html"),
        encoding="utf-8")
    print(f"OK: {len(projetos)} projeto(s), {sum(len(p['entradas']) for p in projetos)} registro(s) → {SAIDA}")


if __name__ == "__main__":
    main()
