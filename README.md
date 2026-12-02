# soneh.com.br

Vitrine da marca SONEH. O site é gerado a partir de `projetos.json` e do `docs/diario.json` de cada projeto, e se republica sozinho no GitHub Pages.

## Como se atualiza sozinho

1. Você atualiza o `docs/diario.json` no repositório do projeto (ex.: `soneh-sense`).
2. A cada 3 horas, o GitHub Actions deste repositório roda `build.py`, lê o diário de cada projeto e publica o site.
3. Para publicar na hora: aba **Actions → Publicar site → Run workflow**, ou instale `extras/avisar-site-soneh.yml` no repositório do projeto.

Se um diário não puder ser lido, o build usa a última cópia em `data/cache/` e mostra um aviso amarelo no Actions.

## Adicionar um projeto

Acrescente um bloco em `projetos.json` → `projetos`:

```json
{
  "slug": "jarvis",
  "nome": "SONEH JARVIS",
  "frase": "Uma frase curta.",
  "resumo": "Duas linhas sobre o projeto.",
  "fase": "Em desenvolvimento",
  "site": "",
  "repo": "sempreperto/NOME-DO-REPO",
  "branch": "main",
  "dados": "docs/diario.json"
}
```

O repositório precisa ser **público** (o build lê o arquivo pelo raw.githubusercontent.com) e o `diario.json` segue o mesmo formato do SONEH Sense: `status`, `equipamentos`, `entradas`.

## Testar no computador

```bash
python3 build.py --local sense=../soneh-sense/docs/diario.json
python3 -m http.server -d _site 8000   # abre http://localhost:8000
```

## Publicação (primeira vez)

### 1. GitHub
1. Crie o repositório público `sempreperto/soneh-site` e envie estes arquivos.
2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
3. Aba **Actions → Publicar site → Run workflow**. Confira em `https://sempreperto.github.io/soneh-site/` (só a página 404 depende do domínio final).
4. **Settings → Pages → Custom domain:** `soneh.com.br`.
5. Recomendado: em **Settings (do perfil) → Pages → Add a domain**, verifique `soneh.com.br` (cria um TXT no DNS). Isso impede que outra conta use o domínio.

### 2. DNS no cPanel da HostGator (Zone Editor → soneh.com.br)
Antes de mexer, exporte ou anote a zona atual.

| Tipo | Nome | Valor |
|---|---|---|
| A | soneh.com.br | 185.199.108.153 |
| A | soneh.com.br | 185.199.109.153 |
| A | soneh.com.br | 185.199.110.153 |
| A | soneh.com.br | 185.199.111.153 |
| CNAME | www | sempreperto.github.io |

- Apague o registro **A** antigo de `soneh.com.br` (o IP da HostGator) e o CNAME/A antigo de `www`.
- **Não mexa** em `sense`, `MX`, `mail`, `autodiscover`, SPF/DKIM (TXT) — o e-mail continua na HostGator.
- Depois que o DNS propagar (minutos a algumas horas), marque **Enforce HTTPS** em Settings → Pages.

### 3. WordPress antigo
Faça um backup completo no cPanel antes. O WordPress fica parado na HostGator; só cancele a hospedagem depois de decidir o que fazer com o e-mail.
