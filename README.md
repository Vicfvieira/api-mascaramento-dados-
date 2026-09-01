# API de Mascaramento e Anonimização de Dados (LGPD / GDPR)

[![CI](https://github.com/Vicfvieira/api-mascaramento-dados-/actions/workflows/ci.yml/badge.svg)](https://github.com/Vicfvieira/api-mascaramento-dados-/actions/workflows/ci.yml)

API RESTful **stateless** para mascaramento, pseudoanonimização e anonimização de dados
sensíveis (PII — *Personally Identifiable Information*), construída com **Python + FastAPI**.

O objetivo é oferecer um serviço centralizado para o qual microserviços e aplicações possam
enviar payloads com dados sensíveis de clientes/usuários e receber de volta a versão
mascarada, antes de salvar em logs, ambientes de staging/dev ou compartilhar com terceiros —
apoiando a conformidade com a **LGPD** (Lei Geral de Proteção de Dados) e o **GDPR**.

## Sumário

- [Arquitetura](#arquitetura)
- [Regras de mascaramento](#regras-de-mascaramento)
- [Endpoints](#endpoints)
- [Instalação e execução](#instalação-e-execução)
- [Exemplos de requisição](#exemplos-de-requisição)
- [Segurança e performance](#segurança-e-performance)
- [Considerações de produção](#considerações-de-produção)
- [Testes](#testes)

## Arquitetura

Arquitetura em camadas (*Layered Architecture*), sem persistência de dados:

```mermaid
flowchart LR
    Client[Cliente / Microserviço] -->|POST JSON ou texto| API[FastAPI App]

    subgraph API_Layer [Camada de API]
        API --> RateLimit[Rate Limiter - slowapi]
        RateLimit --> Router[API Router v1]
        Router --> HealthEP[GET /health]
        Router --> JsonEP[POST /api/v1/mask/json]
        Router --> TextEP[POST /api/v1/mask/text]
    end

    subgraph Core [Core - Masking Engine]
        JsonEP --> Engine[engine.mask_json]
        TextEP --> Scanner[text_scanner.mask_text]
        Engine --> Strategies[strategies.py CPF, CNPJ, EMAIL,<br/>PHONE, CREDIT_CARD, NAME, HASH]
        Scanner --> Strategies
    end

    Strategies -->|dados mascarados| API
    API -->|Resposta JSON| Client

    style Core fill:#1f2937,color:#fff
    style API_Layer fill:#111827,color:#fff
```

Estrutura de pastas:

```
app/
├── main.py                    # bootstrap do FastAPI, middlewares e error handlers
├── core/
│   ├── config.py               # configurações via variáveis de ambiente (Pydantic Settings)
│   ├── errors.py                # handlers padronizados de erro (400/422/429/500)
│   ├── rate_limit.py            # instância do Limiter (slowapi)
│   └── masking/
│       ├── enums.py             # enum MaskingRule
│       ├── strategies.py        # algoritmos puros de mascaramento por tipo de dado
│       ├── engine.py             # aplica regras a um objeto JSON
│       └── text_scanner.py      # detecta e mascara PII em texto livre (log anonymizer)
├── schemas/                    # DTOs Pydantic (request/response/erro)
│   ├── health.py
│   ├── mask.py
│   └── errors.py                # ProblemDetail (RFC 7807)
└── api/v1/
    ├── router.py
    └── endpoints/
        ├── health.py
        └── mask.py
tests/                          # testes unitários e de integração (pytest)
```

## Regras de mascaramento

| Regra          | Exemplo de entrada             | Exemplo de saída            |
|-----------------|--------------------------------|------------------------------|
| `CPF`           | `123.456.789-00`               | `***.456.789-**`             |
| `CNPJ`          | `12.345.678/0001-99`           | `**.345.678/0001-**`         |
| `EMAIL`         | `maria@teste.com`              | `m***a@teste.com`            |
| `PHONE`         | `+55 (11) 99999-8888`          | `+55 (11) *****-8888`        |
| `CREDIT_CARD`   | `4532 1178 9012 3456`          | `4532 **** **** 3456`        |
| `NAME`          | `Carlos Eduardo de Souza`      | `C***** E****** d* S****`    |
| `HASH`          | `usr-98213` (identificador)    | `hash:9f1c...` (SHA-256+salt)|

Regras de nome/e-mail preservam o primeiro caractere de cada palavra/parte local para manter
legibilidade em logs, sem expor o dado original. `HASH` aplica SHA-256 unidirecional com salt
configurável (`MASK_API_HASH_SALT`) — útil para pseudoanonimizar identificadores únicos mantendo
a correlação entre eventos sem expor o valor real.

> O endpoint `/api/v1/mask/text` usa detecção heurística baseada em regex (CPF/CNPJ com
> pontuação, e-mails, telefones, cartões agrupados em blocos de 4 dígitos e nomes próprios
> — duas ou mais palavras consecutivas em Title Case). Para garantir 100% de acerto em campos
> conhecidos, prefira sempre `/api/v1/mask/json`.

## Endpoints

### `GET /health`
Health check simples, sem autenticação.

```json
{ "status": "UP", "timestamp": "2026-08-03T15:48:00Z" }
```

### `POST /api/v1/mask/json`
Mascara um objeto JSON dinâmico, dado um mapeamento `campo -> regra`.

Campos presentes em `data` mas ausentes em `rules` são retornados sem alteração
(passthrough). Campos referenciados em `rules` mas ausentes em `data`, com valor nulo, com
tipo não suportado (lista/objeto) ou em formato inválido para a regra (ex.: CPF com menos de
11 dígitos), geram `422 Unprocessable Entity` no formato RFC 7807 com o detalhe do(s)
campo(s) com falha.

### `POST /api/v1/mask/json/batch`
Aplica a mesma lógica de `/mask/json` a uma **lista** de objetos `{"data": ..., "rules": ...}`,
reaproveitando a mesma engine de mascaramento, e retorna a lista de resultados na mesma ordem
da requisição. Um item inválido (payload malformado ou valor que falha em uma regra) **não
derruba o lote inteiro**: a resposta continua `200 OK` e o erro daquele item é reportado
individualmente, com `status: "error"` e a lista de `errors` por campo; os demais itens são
processados normalmente com `status: "success"`.

```json
{
  "results": [
    { "index": 0, "status": "success", "masked_data": { "cpf": "***.456.789-**" } },
    {
      "index": 1,
      "status": "error",
      "detail": "Falha ao mascarar um ou mais campos.",
      "errors": [{ "field": "cpf", "message": "CPF deve conter 11 dígitos numéricos." }]
    }
  ]
}
```

### `POST /api/v1/mask/text`
Anonimiza dados sensíveis encontrados em texto livre (ex.: linhas de log), preservando o
restante do texto.

Documentação interativa (Swagger/OpenAPI) disponível em `/docs` e `/redoc` após subir a API.

## Instalação e execução

### Local (Python 3.11+)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env               # ajuste MASK_API_HASH_SALT em produção

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

A API estará disponível em `http://localhost:8000` (docs em `http://localhost:8000/docs`).

### Docker

```bash
docker compose up --build
```

Ou manualmente:

```bash
docker build -t api-mascaramento-dados .
docker run --rm -p 8000:8000 \
  -e MASK_API_HASH_SALT=troque-este-valor-em-producao \
  api-mascaramento-dados
```

## Exemplos de requisição

### Health check

```bash
curl -s http://localhost:8000/health
```

### Mascarar objeto JSON

```bash
curl -s -X POST http://localhost:8000/api/v1/mask/json \
  -H "Content-Type: application/json" \
  -d '{
        "data": {
          "nome": "Maria Oliveira",
          "cpf": "12345678900",
          "email": "maria@teste.com",
          "telefone": "11988887777",
          "cartao": "4111111111111111"
        },
        "rules": {
          "cpf": "CPF",
          "email": "EMAIL",
          "telefone": "PHONE",
          "cartao": "CREDIT_CARD",
          "nome": "NAME"
        }
      }'
```

Resposta:

```json
{
  "status": "success",
  "masked_data": {
    "nome": "M**** O*******",
    "cpf": "***.456.789-**",
    "email": "m***a@teste.com",
    "telefone": "+55 (11) *****-7777",
    "cartao": "4111 **** **** 1111"
  }
}
```

### Mascarar texto livre (log anonymizer)

```bash
curl -s -X POST http://localhost:8000/api/v1/mask/text \
  -H "Content-Type: application/json" \
  -d '{
        "text": "O cliente João Silva do CPF 123.456.789-00 e email joao@email.com solicitou suporte."
      }'
```

Resposta:

```json
{
  "masked_text": "O cliente J*** S**** do CPF ***.456.789-** e email j***@email.com solicitou suporte."
}
```

### Exemplo de erro (RFC 7807)

```bash
curl -s -X POST http://localhost:8000/api/v1/mask/json \
  -H "Content-Type: application/json" \
  -d '{"data": {"cpf": "123"}, "rules": {"cpf": "CPF"}}'
```

```json
{
  "type": "about:blank",
  "title": "Erro de validação",
  "status": 422,
  "detail": "Falha ao mascarar um ou mais campos.",
  "instance": "/api/v1/mask/json",
  "errors": [
    { "field": "cpf", "message": "CPF deve conter 11 dígitos numéricos." }
  ]
}
```

## Segurança e performance

- **Stateless / sem persistência:** a API não grava dados recebidos em banco de dados,
  filas ou logs de aplicação.
- **Rate limiting:** limite configurável por IP (padrão `100/minute`, via
  `MASK_API_RATE_LIMIT`), implementado com [`slowapi`](https://github.com/laurents/slowapi).
  Excedentes recebem `429 Too Many Requests`.
- **Tratamento global de exceções (RFC 7807):** toda resposta de erro — validação de
  schema (422), regra de negócio (422), rota inexistente (404), rate limit (429) ou falha
  inesperada (500) — é normalizada pelos handlers em `app/core/errors.py` no formato
  [Problem Details for HTTP APIs (RFC 7807)](https://www.rfc-editor.org/rfc/rfc7807), servida
  com `Content-Type: application/problem+json`:
  ```json
  {
    "type": "about:blank",
    "title": "Erro de validação",
    "status": 422,
    "detail": "...",
    "instance": "/api/v1/mask/json",
    "errors": [{ "field": "cpf", "message": "..." }]
  }
  ```
- **Validação na borda:** todo payload é validado por schemas Pydantic (tipos, campos
  obrigatórios, dicionários não vazios) antes de alcançar a lógica de mascaramento; valores
  nulos, vazios ou de tipo não suportado são rejeitados no core com mensagens específicas por
  campo.
- **Injeção de dependência:** o salt usado pela regra `HASH` é resolvido via
  `Depends(get_settings)` nos endpoints, não lido de uma configuração global oculta — o que
  permite sobrescrevê-lo em testes com `app.dependency_overrides` sem tocar variáveis de
  ambiente.

## Considerações de produção

Esta API foi construída como um serviço stateless de transformação de dados; por design,
seus endpoints são **públicos** (sem autenticação) e não emitem nenhum log próprio além do
que a infraestrutura de execução (ex.: logs de acesso do servidor ASGI) já produzir. Isso é
adequado para uma demonstração, mas duas lacunas precisariam ser fechadas antes de expor este
serviço em um ambiente de produção real:

- **Autenticação entre serviços.** Hoje qualquer cliente com acesso de rede ao serviço pode
  chamar `/api/v1/mask/*` sem se identificar. Em produção, o acesso deveria ser restrito a
  chamadores confiáveis — por exemplo, **API key** (um header como `X-API-Key`, validado
  contra um segredo por serviço consumidor) para integrações simples entre times, ou
  **mTLS** entre serviços internos quando o ambiente já possui uma malha de certificados
  (service mesh), o que evita a distribuição e rotação manual de chaves compartilhadas.
- **Auditoria de chamadas.** Para investigar incidentes e demonstrar conformidade (quem
  mascarou o quê e quando), seria necessário registrar metadados de cada requisição —
  identidade do chamador, timestamp, endpoint, quais regras foram aplicadas e o resultado
  (sucesso ou erro) — **sem jamais logar o valor original do dado sensível nem o valor já
  mascarado**, já que ambos podem viabilizar reidentificação. Esse log de auditoria deveria
  viver separado dos logs de aplicação padrão, com retenção e controle de acesso próprios.

Nenhuma dessas duas mudanças foi implementada nesta versão; ficam registradas aqui como os
próximos passos necessários para promover este serviço a produção.

## Qualidade de código

Tipagem estrita (mypy `--strict`), lint e formatação são obrigatórios em `app/` e `tests/`:

```bash
pip install -r requirements-dev.txt

make lint        # ruff check
make format      # black + ruff --fix
make typecheck    # mypy --strict
make test         # pytest -v
make check        # lint + typecheck + test
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest -v
```

A suíte cobre, para cada estratégia de mascaramento e os dois endpoints:
- *happy path* (exemplos oficiais desta especificação);
- *edge cases*: valores `None`, vazios, apenas espaços, listas/objetos aninhados e formatos
  inválidos;
- formato RFC 7807 das respostas de erro (`tests/test_error_format.py`), incluindo o
  `429 Too Many Requests` do rate limiter;
- injeção de dependência do salt de `HASH` via `app.dependency_overrides`
  (`tests/test_dependency_injection.py`).

## Status

Projeto educacional em evolução, com foco em boas práticas de proteção de dados pessoais.
