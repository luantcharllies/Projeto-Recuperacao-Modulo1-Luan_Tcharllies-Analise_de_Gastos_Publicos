


DROP TABLE IF EXISTS raw_trecho CASCADE;
DROP TABLE IF EXISTS raw_pagamento CASCADE;
DROP TABLE IF EXISTS raw_passagem CASCADE;
DROP TABLE IF EXISTS raw_viagem CASCADE;


CREATE TABLE raw_viagem (
    identificador_processo_viagem VARCHAR(100),
    numero_proposta_pcdp VARCHAR(100),
    situacao VARCHAR(100),
    viagem_urgente VARCHAR(50),
    justificativa_urgencia_viagem VARCHAR(4000),
    codigo_orgao_superior VARCHAR(50),
    nome_orgao_superior VARCHAR(255),
    codigo_orgao_solicitante VARCHAR(50),
    nome_orgao_solicitante VARCHAR(255),
    cpf_viajante VARCHAR(50),
    nome VARCHAR(255),
    cargo VARCHAR(255),
    funcao VARCHAR(255),
    descricao_funcao VARCHAR(255),
    periodo_data_inicio VARCHAR(50),
    periodo_data_fim VARCHAR(50),
    destinos VARCHAR(4000),
    motivo VARCHAR(4000),
    valor_diarias VARCHAR(50),
    valor_passagens VARCHAR(50),
    valor_devolucao VARCHAR(50),
    valor_outros_gastos VARCHAR(50)
);

CREATE TABLE raw_passagem (
    identificador_processo_viagem VARCHAR(100),
    numero_proposta_pcdp VARCHAR(100),
    meio_transporte VARCHAR(100),
    pais_origem_ida VARCHAR(100),
    uf_origem_ida VARCHAR(50),
    cidade_origem_ida VARCHAR(150),
    pais_destino_ida VARCHAR(100),
    uf_destino_ida VARCHAR(50),
    cidade_destino_ida VARCHAR(150),
    pais_origem_volta VARCHAR(100),
    uf_origem_volta VARCHAR(50),
    cidade_origem_volta VARCHAR(150),
    pais_destino_volta VARCHAR(100),
    uf_destino_volta VARCHAR(50),
    cidade_destino_volta VARCHAR(150),
    valor_passagem VARCHAR(50),
    taxa_servico VARCHAR(50),
    data_emissao_compra VARCHAR(50),
    hora_emissao_compra VARCHAR(50)
);

CREATE TABLE raw_pagamento (
    identificador_processo_viagem VARCHAR(100),
    numero_proposta_pcdp VARCHAR(100),
    codigo_orgao_superior VARCHAR(50),
    nome_orgao_superior VARCHAR(255),
    codigo_orgao_pagador VARCHAR(50),
    nome_orgao_pagador VARCHAR(255),
    codigo_unidade_gestora_pagadora VARCHAR(50),
    nome_unidade_gestora_pagadora VARCHAR(255),
    tipo_pagamento VARCHAR(100),
    valor VARCHAR(50)
);

CREATE TABLE raw_trecho (
    identificador_processo_viagem VARCHAR(100),
    numero_proposta_pcdp VARCHAR(100),
    sequencia_trecho VARCHAR(50),
    origem_data VARCHAR(50),
    origem_pais VARCHAR(100),
    origem_uf VARCHAR(50),
    origem_cidade VARCHAR(150),
    destino_data VARCHAR(50),
    destino_pais VARCHAR(100),
    destino_uf VARCHAR(50),
    destino_cidade VARCHAR(150),
    meio_transporte VARCHAR(100),
    numero_diarias VARCHAR(50),
    missao VARCHAR(100)
);

DROP TABLE IF EXISTS silver_trecho CASCADE;
DROP TABLE IF EXISTS silver_pagamento CASCADE;
DROP TABLE IF EXISTS silver_passagem CASCADE;
DROP TABLE IF EXISTS silver_viagem CASCADE;

CREATE TABLE silver_viagem (
    id_viagem VARCHAR(20) PRIMARY KEY,
    num_proposta VARCHAR(20),
    situacao VARCHAR(50),
    viagem_urgente VARCHAR(5),
    cod_orgao_superior VARCHAR(20),
    nome_orgao_superior VARCHAR(255) NOT NULL,
    nome_viajante VARCHAR(255),
    cargo VARCHAR(255),
    data_inicio DATE,
    data_fim DATE,
    destinos VARCHAR(4000),
    motivo VARCHAR(4000),
    valor_diarias DECIMAL(10, 2) CHECK (valor_diarias >= 0),
    valor_passagens DECIMAL(10, 2),
    valor_devolucao DECIMAL(10, 2),
    valor_outros_gastos DECIMAL(10, 2),
    valor_total DECIMAL(12, 2),
    duracao_dias INT
);

CREATE TABLE silver_passagem (
    id_passagem SERIAL PRIMARY KEY,
    id_viagem VARCHAR(20) NOT NULL REFERENCES silver_viagem(id_viagem),
    meio_transporte VARCHAR(50),
    pais_origem_ida VARCHAR(60),
    uf_origem_ida VARCHAR(40),
    cidade_origem_ida VARCHAR(80),
    pais_destino_ida VARCHAR(60),
    uf_destino_ida VARCHAR(40),
    cidade_destino_ida VARCHAR(80),
    valor_passagem DECIMAL(10, 2) CHECK (valor_passagem >= 0),
    taxa_servico DECIMAL(10, 2) CHECK (taxa_servico >= 0),
    data_emissao DATE
);

CREATE TABLE silver_pagamento (
    id_pagamento SERIAL PRIMARY KEY,
    id_viagem VARCHAR(20) NOT NULL REFERENCES silver_viagem(id_viagem),
    num_proposta VARCHAR(20),
    nome_orgao_pagador VARCHAR(255),
    nome_ug_pagadora VARCHAR(255),
    tipo_pagamento VARCHAR(50) NOT NULL,
    valor DECIMAL(10, 2) CHECK (valor >= 0)
);

CREATE TABLE silver_trecho (
    id_trecho SERIAL PRIMARY KEY,
    id_viagem VARCHAR(20) NOT NULL REFERENCES silver_viagem(id_viagem),
    sequencia_trecho INT,
    origem_data DATE,
    origem_uf VARCHAR(40),
    origem_cidade VARCHAR(80),
    destino_data DATE,
    destino_uf VARCHAR(40),
    destino_cidade VARCHAR(80),
    meio_transporte VARCHAR(50),
    numero_diarias DECIMAL(10, 2) CHECK (numero_diarias >= 0),
    CONSTRAINT uq_silver_trecho_viagem_seq UNIQUE (id_viagem, sequencia_trecho)
);