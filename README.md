# API de aula com FastAPI

API didática para consulta de preços de GLP, operações matemáticas e geração de histórias com a API da Groq. Versão 0.4.0; alterações em [CHANGELOG.md](CHANGELOG.md).

## Requisitos

- Python 3.12 ou superior
- [uv](https://docs.astral.sh/uv/getting-started/installation/) para instalar e sincronizar as dependências

## Instalação e configuração

Na pasta do projeto, instale as dependências:

```powershell
uv sync
```

Crie um arquivo `.env` na raiz do projeto:

```dotenv
API_TOKEN=escolha-um-token
GROQ_API_KEY=sua-chave-da-groq
```

`API_TOKEN` protege as rotas e, se omitido, o código usa `123`. `GROQ_API_KEY` é necessária para gerar histórias e carregar novas consultas GLP. Opcionalmente configure `GROQ_MODEL` (padrão `openai/gpt-oss-20b`) e `GLP_DB_PATH` (padrão `dados/glp.sqlite3`). Mantenha suas chaves privadas: `.env` é ignorado pelo Git e não deve ser enviado ao repositório.

## Iniciar a aplicação

```powershell
uv run fastapi dev main.py
```

O servidor de desenvolvimento fica disponível em <http://127.0.0.1:8000>. A documentação interativa do Swagger está em <http://127.0.0.1:8000/docs> e a documentação alternativa em <http://127.0.0.1:8000/redoc>.

## Autenticação

Todas as rotas da API exigem o parâmetro de consulta `api_token`. Use o valor configurado em `API_TOKEN`; por exemplo:

```text
http://127.0.0.1:8000/teste?api_token=escolha-um-token
```

Um token incorreto retorna `401 Unauthorized`. Os logs de autenticação não registram o token. O parâmetro na URL mantém o padrão didático existente; URLs ainda podem aparecer no histórico do navegador e nos logs de acesso do servidor.

## Funcionalidades

| Método | Rota | Entrada | Descrição |
|---|---|---|---|
| `GET` | `/teste` | — | Retorna uma mensagem de teste. |
| `GET` | `/glp/v1` | `mes`, `ano`, `api_token` na consulta | Consulta Preço GLP; substitui Soma - Formato 1. |
| `GET` | `/glp/regioes/v1` | `api_token` e `formato`; cookie da consulta | Média regional com mês e ano herdados da última consulta. |
| `POST` | `/soma/v3` | JSON com `numero1` e `numero2` | Soma com corpo JSON. |
| `POST` | `/divisao/v1` | JSON com `numero1` e `numero2` | Divide os números; divisor zero retorna `400 Bad Request`. |
| `POST` | `/operacao_matematica/v1` | JSON com os números e consulta `operacao` | Executa soma, subtração, multiplicação ou divisão. |
| `POST` | `/gerar_historia/v1` | JSON com `tema` | Gera uma história usando a Groq. |

As operações matemáticas recebem números inteiros e retornam `{"resultado": ...}`. Para `/operacao_matematica/v1`, `operacao` aceita `soma`, `subtracao`, `multiplicacao` ou `divisao`. A rota de histórias retorna `{"historia": ...}`.

## Exemplos

### Consulta Preço GLP

Abra `/docs`, selecione **Consulta Preço GLP**, clique em **Try it out**, escolha `mes` e `ano` nas listas e preencha `api_token`. Os Enum oferecem os doze meses por extenso e os anos de 2022 a 2026. Na URL, use o nome exatamente como na lista (por exemplo, `Janeiro` ou `Março`). O intervalo inclusivo é janeiro/2022 a outubro/2026: novembro e dezembro continuam disponíveis para os anos anteriores, mas retornam 422 quando combinados com 2026.

Para visualizar a tabela renderizada, abra no navegador, substituindo `SEU_TOKEN` pelo token já configurado:

```text
http://127.0.0.1:8000/glp/v1?mes=Janeiro&ano=2026&api_token=SEU_TOKEN
```

O Swagger pode mostrar o código HTML da resposta. Use `formato=json` para inspecionar os dados diretamente nele. `pagina` começa em 1; `por_pagina` tem padrão 100 e máximo 1.000. Para percorrer a tabela, altere `pagina` na URL até o número de páginas informado no JSON. Todos os registros do mês ficam armazenados, independentemente da paginação.

```http
GET /glp/v1?mes=Outubro&ano=2026&formato=json&pagina=1&por_pagina=100&api_token=SEU_TOKEN
```

A resposta JSON inclui `colunas`, `linhas`, `total`, `paginas`, `periodo`, `recurso`, `catalogo_utilizado`, `carregado_em` (UTC) e `cache`. Os valores originais são strings: preços mantêm vírgula decimal, CNPJ e CEP mantêm sua formatação e campos vazios permanecem vazios.

O serviço consulta o [catálogo solicitado](https://dados.gov.br/dados/conjuntos-dados/serie-historica-de-precos-de-combustiveis-e-de-glp), procurando `GLP P13 - MES/ANO`. Se o catálogo não estiver acessível ou não tiver o recurso mensal, consulta os links publicados pela [ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis). Na validação de desenvolvimento, a API do catálogo retornou HTTP 401; essa alternativa é identificada em `catalogo_utilizado`. Para períodos sem arquivo mensal, como 2022, o arquivo semestral é filtrado por data da coleta. Nunca se presumem URLs de arquivos.

A Groq recebe somente os metadados dos candidatos oficiais e seleciona um índice validado. O código baixa e lê o CSV: a LLM não gera nem altera preços. O mês e o produto também são conferidos nos registros. Uma consulta em cache não chama a Groq nem a fonte novamente; use `atualizar=true` para recarregar. O cache não expira automaticamente e uma falha de atualização preserva a versão anterior.

Erros: `401` token inválido; `422` entrada inválida; `404` recurso ou registros ausentes; `502` falha da fonte, CSV ou Groq; `503` chave Groq ausente para uma nova carga; `504` tempo limite da fonte. A disponibilidade de um arquivo depende da publicação oficial.

### Média de Preços por Região

Execute `/glp/v1` primeiro e, no mesmo navegador, selecione **Média de Preços por Região** em `/docs`. Mês e ano aparecem preenchidos e somente para leitura, herdados da última consulta concluída com sucesso. Informe o mesmo token. Para mudar o período, faça uma nova consulta de preços. Exemplo para abrir a média no mesmo navegador:

```text
http://127.0.0.1:8000/glp/regioes/v1?api_token=SEU_TOKEN
```

Acrescente `formato=json` para obter a tabela estruturada, incluindo `mes` e `ano` herdados. O título é **TABELA RESUMO DE PREÇOS - Outubro/2026**, quando esse foi o último mês consultado, com Norte, Nordeste, Centro-Oeste, Sudeste e Sul. A média lê todos os registros do mês no SQLite, sem paginação ou novo download.

Sem consulta anterior nesse cliente (ou se a base foi removida), retorna `409` com a mensagem exata: **Para gerar a média você deve realizar a consulta de preços primeiro.** A existência de dados carregados por outro navegador não autoriza o resumo. Enviar `mes` ou `ano` à rota da média retorna `422`; o servidor não aceita alteração do período por essa rota.

O contexto é mantido no SQLite por um identificador aleatório em cookie `HttpOnly`, vinculado ao token da API. Navegadores distintos têm contextos separados; abas do mesmo navegador compartilham a última consulta. Clientes Python/Postman/curl devem preservar o cookie recebido de `/glp/v1`. Ao perder o cookie, é necessário consultar novamente. Consultas atendidas pelo cache também contam; consultas que falham não autorizam nem modificam o período anterior. A documentação Swagger personalizada atualiza os campos após a consulta e recupera o contexto ao recarregar `/docs`.

A Groq recebe apenas os nomes das colunas e identifica região, preço de venda e unidade. A seleção é validada; as médias são calculadas pelo código com `Decimal`: soma dos preços de venda dividida pela quantidade de coletas válidas da região. Cada observação tem peso 1, inclusive coletas da mesma revenda em datas diferentes. Não é uma média de médias estaduais nem uma ponderação por população ou vendas.

São aceitos preços positivos no formato decimal brasileiro e unidade `R$ / 13 kg`. Registros inválidos são descartados e contabilizados; regiões sem coletas válidas aparecem como **Sem dados** (média `null` no JSON). Os valores são arredondados somente ao final para dois decimais, com meio centavo arredondado para cima. No JSON, `media` é uma string decimal com ponto, preservando centavos.

O resultado informa a fonte e a data de carregamento da base. Para atualizar os preços, use `atualizar=true` em `/glp/v1` e gere o resumo novamente. Cada resumo chama a Groq; chave ausente retorna `503`, e falha ou seleção inválida retorna `502`. A antiga rota `/soma/v2` foi removida; a soma por JSON permanece em `/soma/v3`.

### Reutilização por outros endpoints

O módulo `glp.py` separa aquisição, validação, persistência e apresentação. Outros endpoints podem chamar o serviço completo ou ler o cache sem acesso externo:

```python
from glp import consultar_glp, RepositorioGLP

dados = consultar_glp("Janeiro", 2026)  # mês completo; carrega se necessário
armazenados = RepositorioGLP().obter("2026-01")  # dict ou None
```

O banco SQLite fica em `dados/`, ignorado pelo Git. Cada período é gravado em uma transação, junto com sua origem e data de carga. As rotas atuais são síncronas, executadas pelo FastAPI em seu pool de threads.

### Testes

```powershell
uv run python -m unittest discover -s tests -v
uv run ruff check main.py glp.py resumo_glp.py sessao_glp.py docs_glp.py tests
```

Os testes automatizados simulam serviços externos e não consomem créditos Groq. Cobrem limites de período, autenticação, CSV, seleção de recurso, cache, paginação, escape HTML, médias regionais, arredondamento, exclusões e compatibilidade da soma v3.

### Demais funcionalidades

Soma usando corpo JSON:

```http
POST /soma/v3?api_token=escolha-um-token
Content-Type: application/json

{"numero1": 4, "numero2": 3}
```

Operação matemática:

```http
POST /operacao_matematica/v1?operacao=multiplicacao&api_token=escolha-um-token
Content-Type: application/json

{"numero1": 4, "numero2": 3}
```

Geração de história:

```http
POST /gerar_historia/v1?api_token=escolha-um-token
Content-Type: application/json

{"tema": "uma viagem pelo espaço"}
```

Também é possível executar esses exemplos pela interface `/docs`, preenchendo o token e os parâmetros de cada rota.
