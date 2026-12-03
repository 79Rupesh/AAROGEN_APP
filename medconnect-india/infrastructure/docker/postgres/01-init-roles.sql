-- MedConnect India - PostgreSQL Database & Role Initialization Script
-- Executed on container first-time initialization (/docker-entrypoint-initdb.d/)

-- 1. Install cryptographic & UUID extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 2. Create Dedicated DDL Migration Role (Runs schema migrations & DDL)
DO
$do$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'medconnect_migrator') THEN
      CREATE ROLE medconnect_migrator WITH LOGIN PASSWORD 'migrator_secure_pw_2026' CREATEDB;
      RAISE NOTICE 'Role medconnect_migrator created successfully.';
   ELSE
      RAISE NOTICE 'Role medconnect_migrator already exists.';
   END IF;
END
$do$;

-- 3. Create Restricted Application Runtime User (DML ONLY, Strict RLS enforcement)
DO
$do$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'medconnect_app_user') THEN
      CREATE ROLE medconnect_app_user WITH LOGIN PASSWORD 'app_user_secure_pw_2026' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
      RAISE NOTICE 'Role medconnect_app_user created with NOSUPERUSER and NOBYPASSRLS.';
   ELSE
      ALTER ROLE medconnect_app_user WITH NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
      RAISE NOTICE 'Role medconnect_app_user updated with NOSUPERUSER and NOBYPASSRLS.';
   END IF;
END
$do$;

-- 4. Grant schema and connection permissions
GRANT CONNECT ON DATABASE medconnect_db TO medconnect_migrator;
GRANT CONNECT ON DATABASE medconnect_db TO medconnect_app_user;

GRANT ALL ON SCHEMA public TO medconnect_migrator;
GRANT USAGE ON SCHEMA public TO medconnect_app_user;

-- 5. Configure default privileges for future tables created by the migration role
ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public
   GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO medconnect_app_user;

ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_migrator IN SCHEMA public
   GRANT USAGE, SELECT ON SEQUENCES TO medconnect_app_user;

ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_admin IN SCHEMA public
   GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO medconnect_app_user;

ALTER DEFAULT PRIVILEGES FOR ROLE medconnect_admin IN SCHEMA public
   GRANT USAGE, SELECT ON SEQUENCES TO medconnect_app_user;
