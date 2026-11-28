-- Esquema do Olho no Busão para Postgres/Supabase (gerado de app/models.py).
-- Opcional: a API cria tudo sozinha na subida (app/db.py:init_db). Use no SQL Editor se preferir criar antes.
CREATE TYPE canal AS ENUM ('whatsapp', 'web');
CREATE TYPE tipodenuncia AS ENUM ('passou_direto', 'demora', 'nao_passou', 'desvio', 'velocidade', 'lotacao', 'conservacao', 'conduta', 'outro');
CREATE TYPE statusdenuncia AS ENUM ('recebida', 'verificando', 'aguardando_decisao', 'procedente', 'improcedente', 'arquivada');
CREATE TYPE decisaohumana AS ENUM ('aceitou', 'rejeitou', 'ajustou');
CREATE TYPE resultadogps AS ENUM ('confirmada', 'sem_evidencia', 'inconclusiva', 'nao_verificavel');
CREATE TYPE recomendacao AS ENUM ('procedente', 'improcedente', 'inconclusiva');
CREATE TABLE denuncia (
	id SERIAL NOT NULL, 
	protocolo VARCHAR NOT NULL, 
	criada_em TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	canal canal NOT NULL, 
	tipo tipodenuncia NOT NULL, 
	descricao VARCHAR NOT NULL, 
	servico VARCHAR NOT NULL, 
	id_veiculo VARCHAR, 
	ocorrido_em TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	latitude FLOAT, 
	longitude FLOAT, 
	stop_id VARCHAR, 
	stop_name VARCHAR, 
	status statusdenuncia NOT NULL, 
	demonstracao BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_denuncia_ocorrido_em ON denuncia (ocorrido_em);
CREATE UNIQUE INDEX ix_denuncia_protocolo ON denuncia (protocolo);
CREATE INDEX ix_denuncia_tipo ON denuncia (tipo);
CREATE INDEX ix_denuncia_id_veiculo ON denuncia (id_veiculo);
CREATE INDEX ix_denuncia_criada_em ON denuncia (criada_em);
CREATE INDEX ix_denuncia_servico ON denuncia (servico);
CREATE INDEX ix_denuncia_status ON denuncia (status);
CREATE TABLE decisao (
	id SERIAL NOT NULL, 
	denuncia_id INTEGER NOT NULL, 
	decisao_humana decisaohumana NOT NULL, 
	resultado_final statusdenuncia NOT NULL, 
	operador VARCHAR NOT NULL, 
	observacao VARCHAR NOT NULL, 
	decidido_em TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(denuncia_id) REFERENCES denuncia (id)
);
CREATE INDEX ix_decisao_denuncia_id ON decisao (denuncia_id);
CREATE TABLE verificacao (
	id SERIAL NOT NULL, 
	denuncia_id INTEGER NOT NULL, 
	criada_em TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	resultado_gps resultadogps NOT NULL, 
	evidencia VARCHAR NOT NULL, 
	modelo_detector VARCHAR NOT NULL, 
	confianca_detector FLOAT NOT NULL, 
	modelo_triagem VARCHAR, 
	confianca_triagem FLOAT, 
	recomendacao recomendacao, 
	justificativa VARCHAR, 
	PRIMARY KEY (id), 
	FOREIGN KEY(denuncia_id) REFERENCES denuncia (id)
);
CREATE INDEX ix_verificacao_denuncia_id ON verificacao (denuncia_id);
ALTER TABLE denuncia ENABLE ROW LEVEL SECURITY;
ALTER TABLE verificacao ENABLE ROW LEVEL SECURITY;
ALTER TABLE decisao ENABLE ROW LEVEL SECURITY;
