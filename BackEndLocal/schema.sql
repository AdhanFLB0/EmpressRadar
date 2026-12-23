-- =========================================================
-- EMPRESS RADAR V2.0 - SQLITE 3
-- Persistência apenas de Place IDs e dados próprios do CRM.
-- Não persistir conteúdo retornado pelo Google Places.
-- =========================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY,
    place_id TEXT NOT NULL UNIQUE,
    status_prospeccao TEXT NOT NULL DEFAULT 'NOVO'
        CHECK (status_prospeccao IN (
            'NOVO', 'CONTATO_PENDENTE', 'CONTATADO',
            'RESPONDEU', 'INTERESSADO', 'DESCARTADO'
        )),
    anotacoes TEXT NOT NULL DEFAULT '',
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS lead_profiles (
    id INTEGER PRIMARY KEY,
    lead_id INTEGER NOT NULL UNIQUE,
    empresa TEXT NOT NULL,
    contato TEXT NOT NULL DEFAULT '',
    telefone TEXT NOT NULL DEFAULT '',
    whatsapp TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    website TEXT NOT NULL DEFAULT '',
    endereco TEXT NOT NULL DEFAULT '',
    cidade TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT '',
    servico TEXT NOT NULL DEFAULT '',
    presenca_digital TEXT NOT NULL DEFAULT 'NAO_VERIFICADO'
        CHECK (presenca_digital IN ('NAO_VERIFICADO', 'SITE_PROPRIO', 'SEM_SITE_PROPRIO', 'REDES_SOCIAIS')),
    remetente TEXT NOT NULL DEFAULT '',
    fonte_informacao TEXT NOT NULL,
    confirmado_independentemente INTEGER NOT NULL DEFAULT 0
        CHECK (confirmado_independentemente IN (0, 1)),
    autorizado_para_contato INTEGER NOT NULL DEFAULT 0
        CHECK (autorizado_para_contato IN (0, 1)),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lead_activities (
    id INTEGER PRIMARY KEY,
    lead_id INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    descricao TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS message_templates (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL UNIQUE,
    canal TEXT NOT NULL DEFAULT 'GERAL'
        CHECK (canal IN ('GERAL', 'EMAIL', 'WHATSAPP')),
    assunto TEXT NOT NULL DEFAULT '',
    corpo TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contract_drafts (
    id INTEGER PRIMARY KEY,
    lead_id INTEGER,
    file_name TEXT NOT NULL UNIQUE,
    contratante TEXT NOT NULL,
    objeto TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status_prospeccao);
CREATE INDEX IF NOT EXISTS idx_leads_criado ON leads(criado_em);
CREATE INDEX IF NOT EXISTS idx_profiles_lead ON lead_profiles(lead_id);
CREATE INDEX IF NOT EXISTS idx_activities_lead_date ON lead_activities(lead_id, criado_em);
CREATE INDEX IF NOT EXISTS idx_templates_canal ON message_templates(canal);

-- Modelos iniciais apenas se ainda não existirem. São rascunhos editáveis.
INSERT OR IGNORE INTO message_templates (nome, canal, assunto, corpo)
VALUES (
    'Apresentação inicial',
    'GERAL',
    'Apresentação - {{empresa}}',
    'Olá, {{contato}}! Meu nome é {{remetente}}.' || char(10) || char(10) || 'Estou entrando em contato porque trabalho com {{servico}} e gostaria de entender se esse tipo de solução faz sentido para {{empresa}}.' || char(10) || char(10) || 'Se for conveniente, posso explicar melhor. Caso não tenha interesse, sem problemas.' || char(10) || char(10) || 'Obrigado(a)!'
);

INSERT OR IGNORE INTO message_templates (nome, canal, assunto, corpo)
VALUES (
    'Retorno breve',
    'WHATSAPP',
    '',
    'Olá, {{contato}}! Aqui é {{remetente}}. Estou retomando nosso contato sobre {{servico}} para {{empresa}}. Se preferir não receber novas mensagens, é só me avisar. Obrigado(a)!'
);
