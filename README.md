# EmpressRadar V2.0 — Business Suite

Aplicação local em Python + Flask + SQLite + HTML/CSS/JavaScript. A V2 mantém a separação de pastas da V1 e adiciona busca expandida, CRM com dados próprios, modelos de mensagens, geração de minutas DOCX e exportação CSV/XLSX. Não utiliza IA generativa.

## Requisitos

- Python 3.10 ou superior.
- Uma Maps Demo Key para prototipagem com Places API (New), ou uma chave própria com a Places API habilitada.
- A Demo Key é destinada apenas a teste/prototipagem; a documentação atual informa 100 requisições por dia para cada API compatível, sujeito a alterações.

## Instalação (Linux/macOS)

Na raiz de `EmpressRadar_V2.0`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edite `.env` e coloque sua chave em `GOOGLE_MAPS_API_KEY`.

## Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edite `.env` com sua chave.

## Executar

```bash
python py/main.py
```

Abra `http://127.0.0.1:5000`. O servidor escuta somente em localhost. Use `Ctrl+C` no terminal para encerrar.

## O que há na V2

- **Localizador expandido:** até cinco termos por pesquisa, paginação do Places e teto local de dez requisições por execução. Limite padrão de páginas configurável pela interface.
- **CRM local:** Place IDs, status, anotações, atividades e perfis comerciais próprios.
- **Mensagens:** CRUD de modelos e geração de rascunhos com placeholders `{{empresa}}`, `{{contato}}`, `{{remetente}}`, `{{servico}}`, `{{telefone}}`, `{{email}}`, `{{cidade}}`, `{{estado}}`.
- **Contratos:** geração de minutas editáveis em DOCX.
- **Exportação:** CSV e XLSX com registros próprios do CRM.

## Estrutura

```text
EmpressRadar_V2.0/
├── py/
│   ├── main.py
│   ├── ConectorAPI.py
│   ├── buscador.py
│   ├── ExpansorLocalizador.py
│   ├── GeradorMensagens.py
│   ├── GeradorContratos.py
│   └── Exportador.py
├── BackEndLocal/
│   ├── Servidor.py
│   ├── ConectorBanco.py
│   ├── Dao.py
│   └── schema.sql
├── FrontEnd/
│   ├── index.html
│   ├── styles.css
│   └── scripts.js
├── generated/contracts/
└── tests/
```

## API local

- `GET /api/health` — estado do servidor e banco.
- `POST /api/search` — busca expandida. JSON: `cidade`, `estado`, `nichos` (lista ou texto separado por vírgulas), `limite_por_pagina` (1–20), `paginas_por_termo` (1–3).
- `GET /api/leads` — lista CRM.
- `POST /api/leads` — salva somente um `place_id`.
- `PATCH /api/leads/<place_id>` — altera status/anotações próprias.
- `DELETE /api/leads/<place_id>` — remove lead e dados próprios vinculados.
- `PUT /api/leads/<place_id>/profile` — cria/atualiza perfil comercial inserido pelo usuário e confirmado independentemente.
- `GET/POST /api/leads/<place_id>/activities` — lista/adiciona atividades.
- `GET/POST /api/message-templates` — lista/cria modelos.
- `PATCH/DELETE /api/message-templates/<id>` — edita/remove modelos.
- `POST /api/messages/render` — gera rascunho para perfil confirmado e autorizado para contato.
- `GET /api/contracts` — lista minutas.
- `POST /api/contracts/generate` — gera minuta DOCX a partir de dados fornecidos pelas partes.
- `GET /api/contracts/<id>/download` — baixa documento gerado.
- `GET /api/export/leads.csv` e `/api/export/leads.xlsx` — exporta dados próprios do CRM.
- `GET /api/places/<place_id>` — consulta detalhes atuais no Google sob demanda, sem persistir resposta.

## Migração da V1 para V2

A tabela `leads` mantém as colunas e os status da V1. Na primeira inicialização da V2, o `schema.sql` cria apenas as tabelas e índices adicionais (`lead_profiles`, `lead_activities`, `message_templates` e `contract_drafts`) com `CREATE TABLE IF NOT EXISTS`, sem apagar os Place IDs já existentes. **Mesmo assim, faça uma cópia de segurança do arquivo `BackEndLocal/empress_radar.db` antes de abrir o banco da V1 com a V2.**

## Políticas do Google Places — leia antes de usar

Os resultados de Places são exibidos na pesquisa para consulta atual e não são enviados ao DAO. O SQLite guarda apenas `place_id` e informações próprias inseridas pelo usuário. Nomes, telefones, endereços, avaliações, sites e outros campos retornados pelo Google não são persistidos nem exportados. A interface mantém atribuição visível do Google Maps e diferencia a área de conteúdo Google. Não use essa coleta para copiar, exportar, indexar ou montar uma base comercial com conteúdo do Google Maps. A V2 não automatiza a classificação de empresas como “sem site” com base na ausência de `websiteUri`; o campo retornado é apenas exibido na consulta atual. A presença digital deve ser verificada independentemente e registrada manualmente no CRM. Antes de distribuir ou oferecer a aplicação a terceiros, implemente Termos de Uso e Política de Privacidade publicamente acessíveis que atendam às exigências da plataforma.

Links oficiais:

- https://developers.google.com/maps/documentation/places/web-service/policies
- https://developers.google.com/maps/documentation/places/web-service/text-search
- https://developers.google.com/maps/demo-key

## Dados próprios, mensagens e LGPD

A busca não filtra nem classifica empresas com base em site, telefone, avaliação ou outro conteúdo Google. O perfil comercial só pode ser salvo quando o usuário confirma que as informações vieram diretamente da empresa ou de fonte independente e descreve a fonte. O status de presença digital é um campo manual, confirmado independentemente, e não é inferido automaticamente a partir de resultados do Google. A geração de mensagens exige que o usuário marque que verificou uma autorização ou base apropriada para contato. O programa apenas gera rascunhos; não envia mensagens automaticamente. Siga as regras aplicáveis de privacidade e comunicações comerciais, registre a origem dos dados e respeite pedidos para não receber contato.

## Minutas de contrato

O gerador cria DOCX preliminar, não aconselhamento jurídico. Revise os dados, cláusulas e capacidade das partes com um adulto responsável e profissional qualificado antes de usar ou assinar. O modelo não substitui um contrato preparado/revisado por profissional.

## Testes

```bash
python -m unittest discover -s tests -v
```

Os testes usam banco temporário e dados fictícios; não chamam o Google Places.

## Segurança e limites

- Não publique ou compartilhe `.env`, chave API, banco ou documentos gerados.
- Não exponha o servidor à rede pública; ele escuta apenas em `127.0.0.1`.
- A Demo Key tem cotas diárias e é apenas para prototipagem.
- A busca expandida limita uma execução a dez requisições da Places API. Isso não aumenta a franquia diária.
- Faça backup de `BackEndLocal/empress_radar.db` antes de atualizações.

## Correção do seletor de empresas em Mensagens

O seletor da área de Mensagens lista todos os leads salvos no CRM, inclusive aqueles que ainda não possuem perfil comercial próprio. Para leads incompletos, a interface mostra o estado do cadastro e oferece o botão **Cadastrar perfil no CRM**. A geração de rascunhos permanece bloqueada até que o perfil seja preenchido com dados fornecidos diretamente pela empresa ou confirmados por fonte independente, e que o usuário confirme a autorização ou outra base apropriada para contato.

Ao salvar um novo lead no Localizador, a lista do CRM e o seletor de Mensagens são atualizados. Ao abrir a tela de Mensagens, o sistema consulta novamente a lista de leads para evitar opções desatualizadas.
