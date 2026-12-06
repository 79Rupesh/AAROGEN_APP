#!/bin/sh
set -eu
: "${POSTGRES_MIGRATOR_PASSWORD:?Set the migration role password}"
: "${POSTGRES_APP_PASSWORD:?Set the runtime role password}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv migrator_password POSTGRES_MIGRATOR_PASSWORD
\getenv runtime_password POSTGRES_APP_PASSWORD
\getenv database_name POSTGRES_DB
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;
SELECT 'CREATE ROLE medconnect_migrator' WHERE NOT EXISTS
  (SELECT FROM pg_roles WHERE rolname = 'medconnect_migrator') \gexec
SELECT 'CREATE ROLE medconnect_app_user' WHERE NOT EXISTS
  (SELECT FROM pg_roles WHERE rolname = 'medconnect_app_user') \gexec
ALTER ROLE medconnect_migrator LOGIN PASSWORD :'migrator_password' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
ALTER ROLE medconnect_app_user LOGIN PASSWORD :'runtime_password' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT CONNECT ON DATABASE :"database_name" TO medconnect_migrator, medconnect_app_user;
GRANT ALL ON SCHEMA public TO medconnect_migrator;
GRANT USAGE ON SCHEMA public TO medconnect_app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO medconnect_app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO medconnect_app_user;
SQL
