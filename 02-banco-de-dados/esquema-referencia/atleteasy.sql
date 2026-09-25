CREATE DATABASE IF NOT EXISTS AtletEasy CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE AtletEasy;

CREATE TABLE IF NOT EXISTS cadatleta (
    idAtleta INT UNSIGNED NOT NULL AUTO_INCREMENT,
    Nome VARCHAR(100) NOT NULL,
    Sobrenome VARCHAR(100) NOT NULL,
    CPF CHAR(11) NOT NULL,
    DataDeNascimento DATE NOT NULL,
    CEP CHAR(8) NOT NULL,
    Endereco VARCHAR(255) NOT NULL,
    NumeroEndereco VARCHAR(20) NOT NULL,
    Complemento VARCHAR(100) NULL,
    Usuario VARCHAR(80) NOT NULL,
    Senha VARCHAR(255) NOT NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (idAtleta),
    CONSTRAINT uq_cadatleta_cpf UNIQUE (CPF),
    CONSTRAINT uq_cadatleta_usuario UNIQUE (Usuario)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS infoatleta (
    idAtleta INT UNSIGNED NOT NULL,
    NumeroCamisa SMALLINT UNSIGNED NULL,
    Posicao VARCHAR(80) NOT NULL DEFAULT '',
    Altura DECIMAL(4, 2) NULL,
    Peso DECIMAL(5, 2) NULL,
    Experiencia DECIMAL(4, 1) NULL,
    SobreMim VARCHAR(1000) NULL,
    Velocidade TINYINT UNSIGNED NOT NULL DEFAULT 0,
    Tecnica TINYINT UNSIGNED NOT NULL DEFAULT 0,
    VisaoDeJogo TINYINT UNSIGNED NOT NULL DEFAULT 0,
    Gols INT UNSIGNED NOT NULL DEFAULT 0,
    Assistencias INT UNSIGNED NOT NULL DEFAULT 0,
    Cartoes INT UNSIGNED NOT NULL DEFAULT 0,
    atletaAvaliacao DECIMAL(3, 1) NOT NULL DEFAULT 0.0,
    PRIMARY KEY (idAtleta),
    CONSTRAINT fk_infoatleta_atleta FOREIGN KEY (idAtleta)
        REFERENCES cadatleta (idAtleta) ON DELETE CASCADE,
    CONSTRAINT chk_infoatleta_numero_camisa CHECK (NumeroCamisa IS NULL OR NumeroCamisa <= 99),
    CONSTRAINT chk_infoatleta_altura CHECK (Altura IS NULL OR (Altura >= 0.50 AND Altura <= 2.50)),
    CONSTRAINT chk_infoatleta_peso CHECK (Peso IS NULL OR (Peso >= 20.00 AND Peso <= 250.00)),
    CONSTRAINT chk_infoatleta_experiencia CHECK (Experiencia IS NULL OR (Experiencia >= 0.0 AND Experiencia <= 60.0)),
    CONSTRAINT chk_infoatleta_velocidade CHECK (Velocidade <= 5),
    CONSTRAINT chk_infoatleta_tecnica CHECK (Tecnica <= 5),
    CONSTRAINT chk_infoatleta_visao CHECK (VisaoDeJogo <= 5),
    CONSTRAINT chk_infoatleta_avaliacao CHECK (atletaAvaliacao >= 0.0 AND atletaAvaliacao <= 5.0)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS cadclube (
    idClube INT UNSIGNED NOT NULL AUTO_INCREMENT,
    Usuario VARCHAR(80) NOT NULL,
    Senha VARCHAR(255) NOT NULL,
    NomeClube VARCHAR(100) NOT NULL,
    Endereco VARCHAR(255) NOT NULL,
    CNPJ CHAR(14) NOT NULL,
    CEP CHAR(8) NOT NULL,
    NumeroEndereco VARCHAR(20) NOT NULL,
    Complemento VARCHAR(100) NULL,
    nome_fantasia VARCHAR(100) NOT NULL,
    inscricao_estadual VARCHAR(30) NOT NULL,
    tipo_usuario VARCHAR(20) NOT NULL DEFAULT 'clube',
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (idClube),
    CONSTRAINT uq_cadclube_cnpj UNIQUE (CNPJ),
    CONSTRAINT uq_cadclube_usuario UNIQUE (Usuario),
    CONSTRAINT chk_cadclube_tipo CHECK (tipo_usuario = 'clube')
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS peneira (
    idPeneira INT UNSIGNED NOT NULL AUTO_INCREMENT,
    idClube INT UNSIGNED NOT NULL,
    esportePeneira VARCHAR(80) NOT NULL,
    `Local` VARCHAR(255) NOT NULL,
    DataInicio DATE NOT NULL,
    Horario TIME NOT NULL,
    QuantidadeMaxima SMALLINT UNSIGNED NOT NULL,
    status TINYINT UNSIGNED NOT NULL DEFAULT 1,
    CEP CHAR(8) NOT NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (idPeneira),
    KEY idx_peneira_clube_data (idClube, DataInicio, Horario),
    KEY idx_peneira_status_data (status, DataInicio),
    CONSTRAINT fk_peneira_clube FOREIGN KEY (idClube)
        REFERENCES cadclube (idClube) ON DELETE RESTRICT,
    CONSTRAINT chk_peneira_vagas CHECK (QuantidadeMaxima BETWEEN 1 AND 500),
    CONSTRAINT chk_peneira_status CHECK (status IN (0, 1))
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS inscricoes (
    idInscricao INT UNSIGNED NOT NULL AUTO_INCREMENT,
    idAtleta INT UNSIGNED NOT NULL,
    idPeneira INT UNSIGNED NOT NULL,
    dataInscricao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (idInscricao),
    UNIQUE KEY uq_inscricao_atleta_peneira (idAtleta, idPeneira),
    KEY idx_inscricao_peneira (idPeneira),
    KEY idx_inscricao_atleta (idAtleta),
    CONSTRAINT fk_inscricao_atleta FOREIGN KEY (idAtleta)
        REFERENCES cadatleta (idAtleta) ON DELETE CASCADE,
    CONSTRAINT fk_inscricao_peneira FOREIGN KEY (idPeneira)
        REFERENCES peneira (idPeneira) ON DELETE CASCADE
) ENGINE = InnoDB;
