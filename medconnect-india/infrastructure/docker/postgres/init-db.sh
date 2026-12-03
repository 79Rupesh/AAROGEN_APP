#!/bin/sh
set -e

# Idempotent database initialization entrypoint
echo "=== Initializing MedConnect India PostgreSQL Roles & Extensions ==="

MIGRATOR_PW="${POSTGRES_MIGRATOR_PASSWORD:-migrator_secure_pw_2026}"
APP_USER_PW="${POSTGRES_APP_PASSWORD:-app_user_secure_pw_2026}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
    CREATE EXTENSION IF NOT EXISTS pgcrypto;

    DO \$\$
    BEGIN
       IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'medconnect_migrator') THEN
          CREATE ROLE medconnect_migrator WITH LOGIN PASSWORD '$MIGRATOR_PW' CREATEDB;
       ELSE
          ALTER ROLE medconnect_migrator WITH PASSWORD '$MIGRATOR_PW';
       END IF;

       IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'medconnect_app_user') THEN
          CREATE ROLE medconnect_app_user WITH LOGIN PASSWORD '$APP_USER_PW' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
       ELSE
          ALTER ROLE medconnect_app_user WITH PASSWORD '$APP_USER_PW' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
       END IF;
    END
    \$\$;

    GRANT CONNECT ON DATABASE "$POSTGRES_DB" TO medconnect_migrator;
    GRANT CONNECT ON DATABASE "$POSTGRES_DB" TO medconnect_app_user;

    GRANT ALL ON SCHEMA public TO medconnect_migrator;
    GRANT USAGE ON SCHEMA public TO medconnect_app_user;

    ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public
       GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO medconnect_app_user;

    ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public
       GRANT USAGE, SELECT ON SEQUENCES TO medconnect_app_user;
EOSQL

echo "[OK] PostgreSQL roles and permissions configured successfully."
