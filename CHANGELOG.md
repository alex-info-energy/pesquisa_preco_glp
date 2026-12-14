# Histórico de versões

## 0.7.1 — 13/12/2026

- Revisa o prompt comercial para comparar, em cada região e no recorte das capitais, dispersão dos preços, preço informado e margem esperada em reais.
- Orienta estratégias condicionadas ao posicionamento do preço e ao limite de custo necessário para manter a margem; não trata dispersão como custo nem margem como verba para desconto.
- Explicita tratamento de margem zero, desvio zero, poucas observações e diferenças de canal comercial.
- Identifica o prompt como versão 1.1.0 nos logs e no campo `versao_prompt` do relatório JSON.

## 0.7.0 — 13/12/2026

- Adiciona `POST /glp/mercado/v1`, Análise do Mercado Distribuidor de GLP, com preço de venda e margem desejada em reais por botijão.
- Herda o período da consulta anterior no mesmo cliente e faz uma nova chamada Groq a cada análise.
- Recalcula estatísticas do mês completo e do recorte de capitais identificadas por município e UF, sem misturar preços de revenda com preços de distribuição.
- Publica um parágrafo por região em HTML/JSON, com evidências, limitações, fonte, identificador e data da análise.
- Calcula preço menos margem como limite de custo para a meta, não como custo real; valida valores e estrutura da resposta LLM.
- Mantém logs sem parâmetros comerciais e testes sem consumo de créditos Groq.

## 0.6.0 — 12/12/2026

- Acrescenta valor máximo, valor mínimo, mediana e desvio padrão populacional ao resumo regional HTML e JSON.
- Calcula todas as estatísticas sobre as mesmas coletas válidas, com Decimal e arredondamento somente no resultado final.
- Mantém valores nulos para regiões sem dados e desvio zero para uma única coleta.

## 0.5.0 — 12/12/2026

- Remove os endpoints dos grupos Operações Matemáticas e IA, seus modelos e imports exclusivos.
- Mantém consulta GLP, média regional, sessão e integração Groq utilizada pelo GLP.
- Atualiza documentação e testes para as rotas GLP atualmente configuradas como POST.

## 0.4.0 — 12/12/2026

- Atualiza o título da API e da aba do Swagger para `API preço do GLP`.
- Exige consulta de preços bem-sucedida no mesmo cliente antes da média; sem consulta, retorna 409 com a mensagem solicitada.
- Retira mês e ano dos parâmetros da média e herda o último período consultado; tentativas de alteração retornam 422.
- Exibe mês e ano somente para leitura no Swagger e na tabela HTML; inclui os campos no JSON.
- Persiste contexto por cookie aleatório e token no SQLite, isolando navegadores e preservando o período anterior em falhas.
- Adiciona testes de sequência, isolamento, falhas, contexto herdado e documentação.

## 0.3.0 — 12/12/2026

- Substitui `POST /soma/v2` por `GET /glp/regioes/v1` (Média de Preços por Região).
- Usa mês e ano em Enum e autenticação existente; consulta somente o mês já persistido pelo endpoint GLP.
- Groq identifica as colunas; o código valida a seleção e calcula as médias com Decimal.
- Retorna tabela HTML ou JSON com cinco regiões, contagens, exclusões e origem da base.
- Cada coleta válida tem peso 1; arredondamento final para centavos. Regiões sem dados retornam média nula.

## 0.2.1 — 12/12/2026

- Mês e ano de `GET /glp/v1` passam a usar Enum, com listas de seleção no Swagger.
- Mantém o intervalo janeiro/2022 a outubro/2026; novembro e dezembro de 2026 retornam 422.
- Na entrada HTTP, os nomes dos meses devem corresponder às opções da lista (por exemplo, `Março`).

## 0.2.0 — 12/12/2026

- Substitui `POST /soma/v1/{numero1}/{numero2}` por `GET /glp/v1` (Consulta Preço GLP).
- Aceita mês por extenso e ano, de janeiro/2022 a outubro/2026, com o token existente.
- Consulta metadados do Portal de Dados Abertos; usa a página oficial da ANP como alternativa quando necessário.
- Usa Groq para selecionar um recurso entre links oficiais previamente filtrados.
- Filtra o mês e o produto no CSV, preservando colunas e valores originais.
- Disponibiliza tabela HTML e JSON paginados; persiste o mês completo em SQLite para reutilização.
- Adiciona logs, testes e tratamento de erros de integração; remove tokens dos logs de autenticação.
- Mantém as demais rotas da versão 0.1.0.

## 0.1.0

- Operações matemáticas e geração de histórias com Groq.
