# noticiais
"""Gera index.html com as últimas notícias das fontes abaixo. Uso: python noticias.py"""
import gzip
import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

# Para adicionar ou tirar uma fonte, edite esta lista: ("Nome exibido", "endereço do feed")
FONTES = [
    ("GZH", "https://news.google.com/rss/search?q=site:gauchazh.clicrbs.com.br+when:2d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ("ge RS", "https://ge.globo.com/rss/ge/rs/"),
    ("Motorsport F1", "https://motorsport.uol.com.br/rss/f1/news/"),
    ("g1 Carros", "https://g1.globo.com/rss/g1/carros/"),
    ("g1 Economia", "https://g1.globo.com/rss/g1/economia/"),
    ("Sky Sports Chelsea", "https://www.skysports.com/rss/11668"),
    ("ConJur", "https://www.conjur.com.br/feed/"),
    ("Migalhas", "https://www.migalhas.com.br/news-sitemap.xml"),
]
POR_FONTE = 15  # máximo de notícias de cada fonte
DIAS = 2        # ignora notícias mais antigas que isso

BRT = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        dados = r.read()
    return gzip.decompress(dados) if dados[:2] == b"\x1f\x8b" else dados


def nome(el):
    return el.tag.rsplit("}", 1)[-1]


def data(txt):
    txt = (txt or "").strip()
    for conv in (parsedate_to_datetime, lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))):
        try:
            d = conv(txt)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return None


def noticias(fonte):
    rotulo, url = fonte
    lista = []
    for el in ET.fromstring(baixar(url)).iter():
        if nome(el) not in ("item", "entry", "url"):
            continue
        c = {}
        for filho in el.iter():
            c.setdefault(nome(filho), filho)
        titulo = html.unescape(c["title"].text or "") if "title" in c else ""
        titulo = re.sub(r"<[^>]+>|\s+", " ", titulo).strip()
        if "news.google.com" in url:
            titulo = titulo.rsplit(" - ", 1)[0]
        link = next(((c[k].text or c[k].get("href") or "").strip() for k in ("link", "loc") if k in c), "")
        quando = next((data(c[k].text) for k in ("pubDate", "publication_date", "published", "updated", "date", "lastmod") if k in c), None)
        if titulo and link and quando:
            lista.append((quando, titulo, link, rotulo))
    lista.sort(reverse=True)
    return lista[:POR_FONTE]


def tentar(fonte):
    try:
        return noticias(fonte)
    except Exception as e:
        print(f"{fonte[0]}: falhou ({e})")
        return None


def rotulo_dia(d, hoje):
    if d == hoje:
        return "Hoje"
    if d == hoje - timedelta(days=1):
        return "Ontem"
    return f"{d.day} de {MESES[d.month - 1]}"


def main():
    agora = datetime.now(BRT)
    limite = agora - timedelta(days=DIAS)
    todas, falhas, vistos = [], [], set()
    with ThreadPoolExecutor(8) as ex:
        for fonte, res in zip(FONTES, ex.map(tentar, FONTES)):
            if res is None:
                falhas.append(fonte[0])
                continue
            print(f"{fonte[0]}: {len(res)}")
            for n in res:
                if n[0] >= limite and n[2] not in vistos:
                    vistos.add(n[2])
                    todas.append(n)

    todas.sort(reverse=True)
    partes, dia = [], None
    for quando, titulo, link, rotulo in todas:
        q = quando.astimezone(BRT)
        if q.date() != dia:
            dia = q.date()
            partes.append(("</ol>" if partes else "") + f"<h2>{rotulo_dia(dia, agora.date())}</h2><ol>")
        partes.append(f'<li><a href="{html.escape(link)}" target="_blank" rel="noopener">{html.escape(titulo)}</a>'
                      f"<span>{html.escape(rotulo)} · {q:%H:%M}</span></li>")
    if partes:
        partes.append("</ol>")
    rodape = f'<p class="rodape">Sem resposta nesta atualização: {", ".join(falhas)}</p>' if falhas else ""

    pagina = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="1800">
<title>O mínimo que você precisa saber</title>
<style>
:root{{--tx:#111;--mu:#8a8a8a;--li:#e6e6e6;--bg:#fff}}
@media (prefers-color-scheme:dark){{:root{{--tx:#e8e8e8;--li:#262626;--bg:#121212}}}}
body{{margin:0;background:var(--bg);color:var(--tx);font:19px/1.4 "Times New Roman",Times,serif}}
main{{max-width:640px;margin:0 auto;padding:56px 16px 80px}}
h1,h2{{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;font-weight:600}}
h1{{font-size:24px;letter-spacing:-.02em;margin:0}}
.at{{color:var(--mu);font-size:15px;margin:6px 0 0}}
h2{{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--mu);margin:48px 0 4px}}
ol{{list-style:none;margin:0;padding:0}}
li{{padding:12px 0;border-bottom:1px solid var(--li)}}
a{{color:inherit;text-decoration:none}}
a:hover{{text-decoration:underline}}
a:visited{{color:var(--mu)}}
li span{{display:block;color:var(--mu);font-size:15px;margin-top:3px}}
.rodape{{color:var(--mu);font-size:14px;margin-top:40px}}
</style>
</head>
<body>
<main>
<h1>O mínimo que você precisa saber</h1>
<p class="at">Atualizado em {agora.day} de {MESES[agora.month - 1]}, às {agora:%H:%M}</p>
{"".join(partes)}
{rodape}
</main>
</body>
</html>
"""
    Path(__file__).with_name("index.html").write_text(pagina, encoding="utf-8")


if __name__ == "__main__":
    main()
