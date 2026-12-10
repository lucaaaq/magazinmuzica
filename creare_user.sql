CREATE USER luca_muzica WITH ENCRYPTED PASSWORD 'muzica_pass_2026';

CREATE DATABASE magazin_muzica_db
    WITH OWNER = luca_muzica
    ENCODING = 'UTF8';

GRANT ALL PRIVILEGES ON DATABASE magazin_muzica_db TO luca_muzica;

\connect magazin_muzica_db

CREATE SCHEMA IF NOT EXISTS django AUTHORIZATION luca_muzica;
GRANT ALL ON SCHEMA django TO luca_muzica;
GRANT ALL ON SCHEMA public TO luca_muzica;
