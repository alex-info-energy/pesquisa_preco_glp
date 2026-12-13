import logging
import os
from enum import Enum
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from groq import Groq
from pydantic import BaseModel
from starlette.routing import Route

from docs_glp import documentacao_glp
from glp import consultar_glp, tabela_html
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
    title="API da aula",
    summary="API desenvolvida na disciplina de Construção de APIs para IA",
    version="0.4.0",
    docs_url=None,
    contact={
        "name": "Rogério Rodrigues Carvalho",
        "url": "https://github.com/rogerior/",
        "email": "rogerior@ufg.br",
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


class Numeros(BaseModel):
    numero1: int
    numero2: int


class Resultado(BaseModel):
    resultado: float


class TipoOperacao(str, Enum):
    soma = "soma"
    subtracao = "subtracao"
    multiplicacao = "multiplicacao"
    divisao = "divisao"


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


class HistoriaInput(BaseModel):
    tema: str


class HistoriaOutput(BaseModel):
    historia: str


@app.get("/teste")
def hello_world():
    return {"mensagem": "Hello World"}


# Consulta Preço GLP - v1 (substitui Soma - Formato 1 na versão 0.2.0)
# /glp/v1?mes=Janeiro&ano=2026&api_token=TOKEN
@app.get(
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
@app.get(
    "/glp/regioes/v1",
    summary="Média de Preços por Região",
    description="Gera o resumo regional com apoio da Groq sobre o mês completo já "
    "consultado em GET /glp/v1 neste navegador. Mês e ano são herdados e não podem "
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


# Soma - Formato 3
@app.post(
    "/soma/v3",
    response_model=Resultado,
    tags=["Operações Matemáticas"],
    status_code=status.HTTP_200_OK,
)
def soma_formato3(numeros: Numeros):
    logger.info(f"Realizando soma: {numeros.numero1} + {numeros.numero2}")

    total = numeros.numero1 + numeros.numero2
    logger.info(f"Resultado da soma: {total}")

    return {"resultado": total}


@app.post(
    "/divisao/v1",
    tags=["Operações Matemáticas"],
    status_code=status.HTTP_200_OK,
    response_model=Resultado,
)
def divisao(numeros: Numeros):
    logger.info(f"Realizando divisão: {numeros.numero1} / {numeros.numero2}")

    if numeros.numero2 == 0:
        logger.error("Tentativa de divisão por zero")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é permitido realizar divisão por zero",
        )

    total = numeros.numero1 / numeros.numero2

    logger.info(f"Resultado da divisão: {total}")
    return {"resultado": total}


@app.post(
    "/operacao_matematica/v1",
    tags=["Operações Matemáticas"],
    status_code=status.HTTP_200_OK,
    response_model=Resultado,
)
def operacao_matematica(numeros: Numeros, operacao: TipoOperacao):
    logger.info(
        f"Realizando operação: {operacao} com os números {numeros.numero1} e {numeros.numero2}"
    )

    if operacao == TipoOperacao.soma:
        resultado = numeros.numero1 + numeros.numero2

    elif operacao == TipoOperacao.subtracao:
        resultado = numeros.numero1 - numeros.numero2

    elif operacao == TipoOperacao.multiplicacao:
        resultado = numeros.numero1 * numeros.numero2

    elif operacao == TipoOperacao.divisao:
        resultado = numeros.numero1 / numeros.numero2

    logger.info(f"Resultado da operação {operacao}: {resultado}")
    return {"resultado": resultado}


@app.post(
    "/gerar_historia/v1",
    tags=["IA"],
    status_code=status.HTTP_200_OK,
    response_model=HistoriaOutput,
)
def gerar_historia(historia: HistoriaInput):

    logger.info(f"Gerando história com o tema: {historia.tema}")

    # Montar o prompt
    prompt = f"Escreva uma história sobre o tema: {historia.tema}"

    # Fazer requisição para o GROQ, enviando o prompt
    logger.info(f"Enviando prompt para o GROQ: {prompt}")
    client = Groq(
        api_key=os.environ.get("GROQ_API_KEY"),
    )

    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model="openai/gpt-oss-20b",
    )
    logger.info("Prompt executado com sucesso no GROQ")

    # Pegar a resposta do GROQ (a história gerada)
    # Retornar a história para o usuário
    historia = chat_completion.choices[0].message.content
    logger.info(f"História gerada (primeiros 50 caracteres): {historia[:50]}...")

    return {"historia": historia}
