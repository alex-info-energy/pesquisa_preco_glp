from fastapi import FastAPI, status, HTTPException, Header, Depends
from pydantic import BaseModel


API_TOKEN = "123"


def common_api_token(api_token: str):

    if api_token != API_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação inválido",
        )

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
    resultado: int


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
    total = numero1 + numero2
    return {"resultado": total}


# Soma - Formato 2
# http://localhost:8000/soma/v2?numero1=3&numero2=3
@app.post("/soma/v2", tags=["Operações Matemáticas"], status_code=status.HTTP_200_OK)
def soma_formato2(numero1: int, numero2: int) -> Resultado:
    total = numero1 + numero2
    return {"resultado": total}


# Soma - Formato 3
@app.post(
    "/soma/v3",
    response_model=Resultado,
    tags=["Operações Matemáticas"],
    status_code=status.HTTP_200_OK,
)
def soma_formato3(numeros: Numeros):

    total = numeros.numero1 + numeros.numero2
    return {"resultado": total}


@app.post(
    "/divisao",
    tags=["Operações Matemáticas"],
    status_code=status.HTTP_200_OK,
    response_model=Resultado,
)
def divisao(numeros: Numeros):

    if numeros.numero2 == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é permitido realizar divisão por zero",
        )

    return {"resultado": numeros.numero1 / numeros.numero2}
