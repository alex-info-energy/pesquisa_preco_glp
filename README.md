# API Preços de GLP

Aplicação FastAPI para consultar preços de **GLP de 13 kg** e gerar estatísticas por região do Brasil, com apoio da Groq. Histórico de alterações: [CHANGELOG.md](CHANGELOG.md).

## Funcionalidades

| Método e endpoint | Finalidade |
|---|---|
| `POST /glp/v1` | Carrega os preços do mês escolhido, entre **janeiro/2022 e outubro/2026**. |
| `POST /glp/regioes/v1` | Gera média, máximo, mínimo, mediana e desvio padrão populacional por região. |
| `POST /glp/mercado/v1` | Gera nova análise comercial pela Groq, com um parágrafo estratégico por região. |
| `GET /teste` | Verifica se a API responde. |

As operações exigem `api_token`. As consultas GLP retornam tabela HTML por padrão; use `formato=json` para obter dados estruturados.

## Requisitos e instalação

- Python **3.12 ou superior** e [uv](https://docs.astral.sh/uv/getting-started/installation/).
- Chave da API Groq e internet para novas cargas e geração dos resumos.
- Permissão de escrita na pasta do banco local. Não é necessário instalar um servidor de banco de dados.

Na pasta do projeto:

```powershell
uv sync
```

Crie ou ajuste o `.env`, usando [`.env.exemplo`](.env.exemplo) como referência:

```dotenv
API_TOKEN=seu-token
GROQ_API_KEY=sua-chave-groq
GROQ_MODEL=openai/gpt-oss-20b
GLP_DB_PATH=dados/glp.sqlite3
```

As duas últimas configurações são opcionais; os valores acima são os padrões. Preserve as credenciais existentes e não publique o `.env`. Se `API_TOKEN` for omitido, o código utiliza `123`.

Inicie a aplicação:

```powershell
uv run fastapi dev main.py
```

Abra o Swagger em **http://127.0.0.1:8000/docs** para executar as operações.

## Como usar

1. Em **Consulta Preço GLP**, clique em **Try it out**, selecione mês e ano nas listas, informe `api_token` e clique em **Execute**.
2. Após a consulta terminar, execute **Média de Preços por Região** no mesmo navegador. Mês e ano são herdados e exibidos somente para leitura.
3. Para obter estratégias comerciais, execute **Análise do Mercado Distribuidor de GLP**, informando preço de venda e margem desejada em reais.
4. Para analisar outro período, faça uma nova consulta de preços primeiro.

Exemplos de requisições, com parâmetros na URL e sem corpo JSON:

```http
POST /glp/v1?mes=Outubro&ano=2026&api_token=SEU_TOKEN&formato=json
POST /glp/regioes/v1?api_token=SEU_TOKEN&formato=json
```

Clientes como Postman ou Python devem preservar o cookie recebido na primeira chamada. Abas do mesmo navegador compartilham a última consulta; navegadores distintos têm contextos separados. Sem consulta prévia, a média retorna **409**: “Para gerar a média você deve realizar a consulta de preços primeiro.”

Na consulta, `pagina` começa em 1 e `por_pagina` tem padrão 100 e máximo 1.000. A paginação afeta somente a exibição: o mês completo é armazenado e usado no resumo. O Swagger pode exibir o código da resposta HTML; prefira `formato=json` para inspecioná-la nele.

## Dados e cálculos

### Análise do Mercado Distribuidor de GLP

Após executar `/glp/v1`, acesse **Análise do Mercado Distribuidor de GLP** no Swagger, no mesmo navegador. Não é necessário executar o endpoint de médias. O mês e o ano são herdados da última consulta e não podem ser alterados nessa etapa.

Informe `api_token`, `preco_venda` e `margem_esperada`. Preço e margem são valores em **reais por botijão de 13 kg**, com até dois decimais e ponto como separador. O preço deve ser positivo; a margem deve ser não negativa e menor que o preço.

```http
POST /glp/mercado/v1?api_token=SEU_TOKEN&preco_venda=100.00&margem_esperada=20.00&formato=json
```

A aplicação recalcula os indicadores do mês completo, incluindo o recorte das capitais, e solicita uma **nova análise à Groq a cada execução**. O relatório contém um parágrafo para cada região, com propostas comerciais, custos a verificar e riscos. Retorna HTML por padrão ou JSON com as evidências, a cobertura das capitais e a versão do prompt (`versao_prompt`).

A Groq compara o preço informado com média, mediana e extremos e relaciona a dispersão dos preços à margem desejada. Essas comparações orientam propostas de segmentação, diferenciação, logística e descontos condicionados à preservação da margem.

**Exemplo:** preço de R$ 100 e margem desejada de R$ 20 permitem um custo total de, no máximo, R$ 80 para atingir a meta. Esse limite não é um custo medido nem lucro garantido. Os preços ANP são históricos e de revenda; compará-los ao preço da distribuidora exige verificar o canal comercial e as condições de entrega. Custos e demanda não informados precisam de validação local.

Sem consulta prévia, o endpoint retorna `409`; entradas inválidas, `422`; falha na resposta da Groq, `502`; chave ausente ou limite de uso da Groq atingido, `503`. Relatórios incompletos não são publicados. O token e a chave não são enviados à LLM; os parâmetros na URL podem aparecer nos logs de acesso do servidor.

### Fonte e estatísticas

Os dados vêm do [Portal de Dados Abertos](https://dados.gov.br/dados/conjuntos-dados/serie-historica-de-precos-de-combustiveis-e-de-glp). Quando o catálogo estiver indisponível ou não apresentar o recurso mensal, a aplicação consulta a [fonte oficial da ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis). Arquivos semestrais são filtrados pelo mês da coleta.

Os CSVs contêm preço de venda, data da coleta, região, estado, município e dados da revenda. A consulta preserva as colunas e os valores originais, incluindo campos vazios. A resposta identifica a fonte e a data de carregamento.

A LLM acessada pela API Groq auxilia em três etapas:

- **Consulta de preços:** recebe os metadados dos arquivos oficiais encontrados pela aplicação e seleciona o recurso adequado ao mês e ano.
- **Resumo regional:** recebe os nomes das colunas da base carregada e identifica região, preço de venda e unidade de medida.
- **Análise de mercado:** interpreta os indicadores regionais e das capitais junto ao preço e à margem informados, propondo uma estratégia por região com condições financeiras e riscos.

A aplicação valida essas escolhas, baixa os dados e calcula as estatísticas. **Os preços e as estatísticas são obtidos e calculados pelo código**: os valores vêm do CSV oficial, e as contas usam `Decimal`, com arredondamento final para duas casas decimais. Consultas atendidas pelo cache dispensam a Groq; a geração do resumo regional utiliza a Groq novamente.

O resumo cobre Norte, Nordeste, Centro-Oeste, Sudeste e Sul:

- **Média:** soma dos preços dividida pela quantidade de coletas válidas; cada coleta tem peso 1.
- **Máximo e mínimo:** maior e menor preço observado.
- **Mediana:** valor central dos preços ordenados; para quantidade par, média dos dois centrais.
- **Desvio padrão populacional:** dispersão dos preços em relação à média, usando divisor N. Com uma coleta, é zero.

São considerados preços positivos na unidade **R$ / 13 kg**. Registros inválidos são descartados e contabilizados. Regiões sem dados válidos exibem “Sem dados” (`null` no JSON). As estatísticas JSON são strings decimais, como `"114.42"`.

## Armazenamento e atualização

O SQLite em `dados/glp.sqlite3` guarda os meses completos e o contexto das consultas. A pasta `dados/` é ignorada pelo Git. Outros endpoints podem reutilizar a base por `RepositorioGLP().obter("2026-10")`, do módulo `glp.py`.

Por padrão, a consulta reutiliza os dados salvos, sem expiração automática. Use **`atualizar=true`** em `/glp/v1` para baixar novamente; uma falha preserva os dados anteriores. Consultar o cache também habilita o resumo no cliente. Cada geração de resumo ou análise comercial chama a Groq; os relatórios comerciais não têm cache.

## Erros e verificação

| Código | Motivo |
|---|---|
| `401` | Token inválido. |
| `404` | Arquivo ou registros não encontrados na fonte. |
| `409` | Consulta prévia necessária para gerar o resumo ou a análise comercial. |
| `422` | Entrada inválida, período fora do limite ou tentativa de alterar mês/ano na média ou na análise comercial. |
| `502` / `503` / `504` | Falha de integração ou arquivo inválido / chave Groq ausente ou limite de uso atingido / tempo limite da fonte. |

Execute os testes e a verificação de código:

```powershell
uv run python -m unittest discover -s tests -v
uv run ruff check main.py glp.py resumo_glp.py mercado_glp.py sessao_glp.py docs_glp.py tests
```

Os testes simulam os serviços externos e não consomem créditos da Groq.
