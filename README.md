# EmpressRadar V1.0

Aplicação local em Python + Flask + SQLite + HTML/CSS/JavaScript.

## Requisitos

- Python 3.10 ou superior recomendado.
- Uma Maps Demo Key válida para prototipagem com Places API (New).

## Instalação

Na pasta raiz do projeto:

```bash
python -m venv .venv
source .venv/bin/activate       # Linux/macOS
# .venv\\Scripts\\activate      # Windows PowerShell
pip install -r requirements.txt
cp .env.example .env
```

Edite `.env` e coloque sua chave em `GOOGLE_MAPS_API_KEY`.

## Executar

Na raiz do projeto:

```bash
python py/main.py
```

Abra `http://127.0.0.1:5000` no navegador. Para encerrar, use `Ctrl+C` no terminal.

## Endpoints locais

- `GET /api/health` — status do servidor e banco.
- `POST /api/search` — busca no Google Places. JSON: `cidade`, `estado`, `nicho`, `limite` (1–20), `exigir_telefone`.
- `GET /api/leads` — lista registros locais.
- `POST /api/leads` — salva um `place_id`.
- `PATCH /api/leads/<place_id>` — altera `status_prospeccao` e/ou `anotacoes`.
- `DELETE /api/leads/<place_id>` — remove um registro local.
- `GET /api/places/<place_id>` — consulta detalhes atuais no Google sob demanda.

## Dados e políticas do Google Places

O SQLite persiste o `place_id` e os dados próprios de acompanhamento inseridos pelo usuário (status e anotações). Não persiste nome, endereço, telefone, nota, contagem de avaliações ou outros conteúdos retornados pelo Google. A tela de pesquisa usa os dados da resposta atual; os detalhes de um lead salvo são consultados novamente sob demanda.

A interface atribui o conteúdo ao Google Maps. Revise as políticas e os termos do Google Maps Platform antes de qualquer uso além de prototipagem local.

## Segurança

- O servidor escuta somente em `127.0.0.1`; não o exponha à rede pública.
- A chave fica no `.env`, no lado Python, nunca no HTML ou JavaScript.
- A Demo Key tem cotas e é destinada a testes/prototipagem, não a produção.
- Não compartilhe o `.env` ou o banco com informações privadas.
