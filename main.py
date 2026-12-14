import logging
import os
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from docs_glp import documentacao_glp
from glp import consultar_glp, tabela_html
from mercado_glp import ERRO_CONSULTA as ERRO_ANALISE
from mercado_glp import analisar_mercado, mercado_html
from resumo_glp import resumir_regioes, resumo_html
from sessao_glp import COOKIE, ERRO_CONSULTA, SessaoGLP

load_dotenv()


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("fastapi")


API_TOKEN = os.getenv("API_TOKEN", "123")


def common_api_token(api_token: str):

    logger.info("Verificando token de autenticação")

    if api_token != API_TOKEN:
        logger.warning("Token de autenticação inválido")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação inválido",
        )

    logger.info("Token de autenticação válido")
    return {"api_token": api_token}


app = FastAPI(
    title="API Preços de GLP",
    summary="API desenvolvida na disciplina de Construção de APIs para IA",
    version="0.7.1",
    docs_url=None,
    contact={
        "name": "Alexandre Silva dos Santos",
        "url": "https://github.com/alex-info-energy",
        "email": "alesilvasantos@ig.com.br",
    },
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
    dependencies=[Depends(common_api_token)],
)


# A documentação permanece pública, como o Swagger padrão; as operações exigem token.
async def docs(request: Request):
    contexto = SessaoGLP().obter(request.cookies.get(COOKIE), API_TOKEN)
    return documentacao_glp(contexto, request.scope.get("root_path", ""))


app.router.routes.append(Route("/docs", docs))


# Enum expõe as opções como listas de seleção na documentação Swagger.
class MesGLP(str, Enum):
    janeiro = "Janeiro"
    fevereiro = "Fevereiro"
    marco = "Março"
    abril = "Abril"
    maio = "Maio"
    junho = "Junho"
    julho = "Julho"
    agosto = "Agosto"
    setembro = "Setembro"
    outubro = "Outubro"
    novembro = "Novembro"
    dezembro = "Dezembro"


class AnoGLP(int, Enum):
    ano_2022 = 2022
    ano_2023 = 2023
    ano_2024 = 2024
    ano_2025 = 2025
    ano_2026 = 2026


@app.get("///", tags=["Pesquisa de Preços de GLP por REGIÃO"])
def hello_world():
    return {
        "mensagem": "Essa é a API de Preços de GLP. Use POST /glp/v1 para consultar preços e POST /glp/regioes/v1 para médias regionais."
        "Todos os endpoints exigem um token de autenticação válido. Consulte a documentação em /docs para mais informações."
        "Os dados de preços são fornecidos pela Groq a partir de consultas ao Portal Dados Abertos (ANP) e estão sujeitos a alterações."
    }


# Consulta Preço GLP - v1 (substitui Soma - Formato 1 na versão 0.2.0)
# /glp/v1?mes=Janeiro&ano=2026&api_token=TOKEN
@app.post(
    "/glp/v1",
    summary="Consulta Preço GLP",
    description=(
        "Consulta GLP P13 de Janeiro/2022 a Outubro/2026 com apoio da Groq. "
        "Retorna tabela HTML ou JSON reutilizável. O cache guarda o mês completo."
    ),
    tags=["Consulta Preço GLP"],
    response_class=HTMLResponse,
    responses={200: {"content": {"application/json": {}}}},
)
def consulta_preco_glp(
    request: Request,
    mes: Annotated[MesGLP, Query(description="Selecione o mês da consulta.")],
    ano: Annotated[
        AnoGLP,
        Query(description="Selecione o ano. Em 2026, somente janeiro a outubro."),
    ],
    formato: Literal["html", "json"] = "html",
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(100, ge=1, le=1000),
    atualizar: bool = False,
):
    # O serviço mantém a validação conjunta do mês e ano (até outubro/2026).
    dados = consultar_glp(mes.value, ano.value, atualizar)
    inicio = (pagina - 1) * por_pagina
    resposta = {
        **dados,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "paginas": (dados["total"] + por_pagina - 1) // por_pagina,
        "linhas": dados["linhas"][inicio : inicio + por_pagina],
    }
    retorno = (
        HTMLResponse(tabela_html(resposta))
        if formato == "html"
        else JSONResponse(resposta)
    )
    # Só uma consulta concluída autoriza a média. Cache também é uma consulta válida.
    identificador = SessaoGLP().registrar(
        request.cookies.get(COOKIE),
        API_TOKEN,
        f"{ano.value}-{list(MesGLP).index(mes) + 1:02d}",
    )
    retorno.set_cookie(
        COOKIE,
        identificador,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
    retorno.headers["X-GLP-Periodo"] = f"{ano.value}-{list(MesGLP).index(mes) + 1:02d}"
    retorno.headers["Cache-Control"] = "no-store"
    return retorno


# Média de Preços por Região - v1 (substitui Soma - Formato 2 na versão 0.3.0)
@app.post(
    "/glp/regioes/v1",
    summary="Média de Preços por Região",
    description="Gera o resumo regional com apoio da Groq sobre o mês completo já "
    "consultado em POST /glp/v1 neste navegador. Mês e ano são herdados e não podem "
    "ser alterados aqui. Cada coleta válida tem o mesmo peso na média.",
    tags=["Média de Preços por Região"],
    response_class=HTMLResponse,
    responses={200: {"content": {"application/json": {}}}},
)
def media_precos_regiao(
    request: Request,
    formato: Literal["html", "json"] = "html",
):
    contexto = SessaoGLP().obter(request.cookies.get(COOKIE), API_TOKEN)
    if not contexto:
        logger.warning("Média bloqueada: cliente sem consulta de preços anterior")
        raise HTTPException(409, ERRO_CONSULTA)
    if "mes" in request.query_params or "ano" in request.query_params:
        raise HTTPException(
            422,
            "Mês e ano são herdados da consulta de preços e não podem ser alterados.",
        )
    logger.info("Média utiliza o período herdado %s", contexto["periodo"])
    dados = resumir_regioes(contexto["mes"], contexto["ano"])
    headers = {"Cache-Control": "no-store", "X-GLP-Periodo": contexto["periodo"]}
    if formato == "html":
        return HTMLResponse(resumo_html(dados), headers=headers)
    return JSONResponse(dados, headers=headers)


# Análise do Mercado Distribuidor de GLP - v1 (versão 0.7.0)
@app.post(
    "/glp/mercado/v1",
    summary="Análise do Mercado Distribuidor de GLP",
    description="Gera uma nova análise pela Groq sobre o período herdado da consulta de preços. "
    "Informe preço de venda e margem desejada em reais por botijão de 13 kg. "
    "O relatório apresenta um parágrafo por região, com estratégias condicionadas aos custos "
    "e à validação comercial local. Preços pesquisados são de revenda, não de saída da distribuidora.",
    tags=["Análise do Mercado Distribuidor de GLP"],
    response_class=HTMLResponse,
    responses={200: {"content": {"application/json": {}}}},
)
def analise_mercado_distribuidor(
    request: Request,
    preco_venda: Annotated[
        Decimal,
        Query(
            gt=0,
            le=1000000,
            decimal_places=2,
            description="Preço real de venda em R$ por botijão de 13 kg. Ex.: 100.00.",
        ),
    ],
    margem_esperada: Annotated[
        Decimal,
        Query(
            ge=0,
            le=1000000,
            decimal_places=2,
            description="Ganho desejado em R$ por botijão, menor que o preço. Ex.: 20.00 (não é percentual).",
        ),
    ],
    formato: Literal["html", "json"] = "html",
):
    contexto = SessaoGLP().obter(request.cookies.get(COOKIE), API_TOKEN)
    if not contexto:
        logger.warning("Análise comercial bloqueada: consulta de preços prévia ausente")
        raise HTTPException(409, ERRO_ANALISE)
    if "mes" in request.query_params or "ano" in request.query_params:
        raise HTTPException(
            422,
            "Mês e ano são herdados da consulta de preços e não podem ser alterados.",
        )
    # Não registra token nem parâmetros comerciais sensíveis nos logs da aplicação.
    dados = analisar_mercado(
        contexto["mes"], contexto["ano"], preco_venda, margem_esperada
    )
    headers = {"Cache-Control": "no-store", "X-GLP-Periodo": contexto["periodo"]}
    if formato == "html":
        return HTMLResponse(mercado_html(dados), headers=headers)
    return JSONResponse(dados, headers=headers)
