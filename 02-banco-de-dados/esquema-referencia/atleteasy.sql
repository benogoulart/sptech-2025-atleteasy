CREATE DATABASE AtletEasy;

USE AtletEasy;

-- Tabela de usuários (Login)
CREATE TABLE Usuarios (
    id INT PRIMARY KperfisEY AUTO_INCREMENT,
    nome VARCHAR(255) NOT NULL,
    sobrenome VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    senha VARCHAR(255) NOT NULL,
    tipo ENUM('Jogador', 'Clube', 'Olheiro') NOT NULL,
    data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de jogadores
CREATE TABLE Jogadores (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(255) NOT NULL,peneiras
    sobrenome VARCHAR(255) NOT NULL,
    cpf VARCHAR(14) NOT NULL,
    email VARCHAR(255) NOT NULL,
    data_nascimento DATE NOT NULL,
    cep VARCHAR(10) NOT NULL,
    endereco VARCHAR(255) NOT NULL,
    numero VARCHAR(10) NOT NULL,
    complemento VARCHAR(255),
    responsavel_nome VARCHAR(255),
    responsavel_cpf VARCHAR(14),
    FOREIGN KEY (id) REFERENCES Usuarios (id)
);

-- Tabela de clubes e olheiros
CREATE TABLE Clubes_Olheiros (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(255) NOT NULL,
    sobrenome VARCHAR(255) NOT NULL,
    cnpj VARCHAR(18) NOT NULL,
    email VARCHAR(255) NOT NULL,
    cpf VARCHAR(14) NOT NULL,
    cep VARCHAR(10) NOT NULL,
    endereco VARCHAR(255) NOT NULL,
    numero VARCHAR(10) NOT NULL,
    complemento VARCHAR(255),
    FOREIGN KEY (id) REFERENCES Usuarios (id)
);

-- Tabela de peneiras
CREATE TABLE Peneiras (
    id INT PRIMARY KEY AUTO_INCREMENT,
    esporte VARCHAR(255) NOT NULL,
    clube VARCHAR(255) NOT NULL,
    nome_peneira VARCHAR(255) NOT NULL,
    endereco VARCHAR(255) NOT NULL,
    data_hora DATETIME NOT NULL,
    quantidade_pessoas INT NOT NULL,
    criador_id INT NOT NULL,
    FOREIGN KEY (criador_id) REFERENCES Clubes_Olheiros (id)
);

-- Tabela de inscrições em peneiras
CREATE TABLE `Inscrições` (
    id INT PRIMARY KEY AUTO_INCREMENT,
    peneira_id INT NOT NULL,
    jogador_id INT NOT NULL,
    FOREIGN KEY (peneira_id) REFERENCES Peneiras (id),
    FOREIGN KEY (jogador_id) REFERENCES Jogadores (id)
);

-- Tabela de pagamentos
CREATE TABLE Pagamentos (
    id INT PRIMARY KEY AUTO_INCREMENT,
    jogador_id INT NOT NULL,
    tipo_pagamento VARCHAR(255) NOT NULL,
    data_pagamento DATETIME NOT NULL,
    FOREIGN KEY (jogador_id) REFERENCES Jogadores (id)
);

-- Tabela de suporte
CREATE TABLE Suporte (
    id INT PRIMARY KEY AUTO_INCREMENT,
    jogador_id INT NOT NULL,
    mensagem TEXT NOT NULL,
    data_mensagem DATETIME NOT NULL,
    FOREIGN KEY (jogador_id) REFERENCES Jogadores (id)
);

-- Tabela de perfis
CREATE TABLE Perfis (
    id INT PRIMARY KEY AUTO_INCREMENT,
    jogador_id INT NOT NULL,
    foto BLOB,
    biografia TEXT,
    FOREIGN KEY (jogador_id) REFERENCES Jogadores (id)
);

-- Trigger para verificar idade
DELIMITER //
CREATE TRIGGER verificar_idade
BEFORE INSERT ON Jogadores
FOR EACH ROW
BEGIN
    IF (YEAR(CURDATE()) - YEAR(NEW.data_nascimento) < 18) THEN
        IF (NEW.responsavel_nome IS NULL OR NEW.responsavel_cpf IS NULL) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'É necessário preencher as informações dos responsáveis para jogadores menores de 18 anos';
        END IF;
    END IF;
END;
//
DELIMITER ;

-- Procedure para login
DELIMITER //
CREATE PROCEDURE login(IN user_email VARCHAR(255), IN user_senha VARCHAR(255))
BEGIN
    SELECT * FROM Usuarios WHERE email = user_email AND senha = user_senha;
END;
//
DELIMITER ;
