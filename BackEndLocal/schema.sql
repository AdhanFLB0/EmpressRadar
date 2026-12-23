-- =========================================================
-- EMPRESS RADAR - DATABASE STRUCTURE V1.0
-- SGBD: SQLite 3
-- Persistimos o Place ID e os dados próprios de acompanhamento.
-- Não armazene aqui conteúdo retornado pelo Google Places,
-- como nome, endereço, telefone, nota ou quantidade de avaliações.
-- =========================================================

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY,
    place_id TEXT NOT NULL UNIQUE,
    status_prospeccao TEXT NOT NULL DEFAULT 'NOVO',
    anotacoes TEXT NOT NULL DEFAULT '',
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (
        status_prospeccao IN (
            'NOVO',
            'CONTATO_PENDENTE',
            'CONTATADO',
            'RESPONDEU',
            'INTERESSADO',
            'DESCARTADO'
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_leads_status
    ON leads (status_prospeccao);

CREATE INDEX IF NOT EXISTS idx_leads_criado
    ON leads (criado_em);

CREATE INDEX IF NOT EXISTS idx_leads_atualizado
    ON leads (atualizado_em);
