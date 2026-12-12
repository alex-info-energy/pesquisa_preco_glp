# API de aula com FastAPI

API didática para operações matemáticas e geração de histórias com a API da Groq.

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

`API_TOKEN` protege as rotas e, se omitido, o código usa `123`. `GROQ_API_KEY` é necessária apenas para gerar histórias. Mantenha suas chaves privadas: `.env` é ignorado pelo Git e não deve ser enviado ao repositório.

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

Um token incorreto retorna `401 Unauthorized`. Esta autenticação é didática: o token é enviado na URL e registrado nos logs da aplicação; não a utilize assim em produção.

## Funcionalidades

| Método | Rota | Entrada | Descrição |
|---|---|---|---|
| `GET` | `/teste` | — | Retorna uma mensagem de teste. |
| `POST` | `/soma/v1/{numero1}/{numero2}` | Números na URL | Soma no formato antigo; marcada como obsoleta. |
| `POST` | `/soma/v2` | `numero1` e `numero2` na consulta | Soma com parâmetros de consulta. |
| `POST` | `/soma/v3` | JSON com `numero1` e `numero2` | Soma com corpo JSON. |
| `POST` | `/divisao/v1` | JSON com `numero1` e `numero2` | Divide os números; divisor zero retorna `400 Bad Request`. |
| `POST` | `/operacao_matematica/v1` | JSON com os números e consulta `operacao` | Executa soma, subtração, multiplicação ou divisão. |
| `POST` | `/gerar_historia/v1` | JSON com `tema` | Gera uma história usando a Groq. |

As operações matemáticas recebem números inteiros e retornam `{"resultado": ...}`. Para `/operacao_matematica/v1`, `operacao` aceita `soma`, `subtracao`, `multiplicacao` ou `divisao`. A rota de histórias retorna `{"historia": ...}`.

## Exemplos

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
