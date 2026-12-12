import logging
import os
from enum import Enum

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from groq import Groq
from pydantic import BaseModel

load_dotenv()


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("fastapi")


API_TOKEN = os.getenv("API_TOKEN", "123")


def common_api_token(api_token: str):

    logger.info(f"Verificando token de autenticação: {api_token}")

    if api_token != API_TOKEN:
        logger.warning(f"Token de autenticação inválido: {api_token}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação inválido",
        )

    logger.info(f"Token de autenticação válido: {api_token}")
    return {"api_token": api_token}


app = FastAPI(
    title="API da aula",
    summary="API desenvolvida na disciplina de Construção de APIs para IA",
    version="0.1",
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


class HistoriaInput(BaseModel):
    tema: str


class HistoriaOutput(BaseModel):
    historia: str


@app.get("/teste")
def hello_world():
    return {"mensagem": "Hello World"}


# Soma - Formato 1
# http://localhost:8000/soma/v1/4/3
@app.post(
    "/soma/v1/{numero1}/{numero2}",
    response_model=Resultado,
    summary="Soma de dois números",
    description="Esta rota realiza a soma de dois números inteiros passados como parâmetros na URL.",
    tags=["Operações Matemáticas"],
    status_code=status.HTTP_200_OK,
    deprecated=True,
)
def soma(numero1: int, numero2: int):
    logger.info(f"Realizando soma: {numero1} + {numero2}")

    total = numero1 + numero2
    logger.info(f"Resultado da soma: {total}")

    return {"resultado": total}


# Soma - Formato 2
# http://localhost:8000/soma/v2?numero1=3&numero2=3
@app.post("/soma/v2", tags=["Operações Matemáticas"], status_code=status.HTTP_200_OK)
def soma_formato2(numero1: int, numero2: int) -> Resultado:

    logger.info(f"Realizando soma: {numero1} + {numero2}")

    total = numero1 + numero2
    logger.info(f"Resultado da soma: {total}")

    return {"resultado": total}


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
