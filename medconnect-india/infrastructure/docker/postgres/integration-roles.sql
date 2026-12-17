\set ON_ERROR_STOP on
\getenv reader_password POSTGRES_READER_PASSWORD
\getenv worker_password POSTGRES_WORKER_PASSWORD
DO $$ BEGIN
 IF current_database() <> 'aarogen_auth004_test' THEN RAISE EXCEPTION 'TEST ONLY database required'; END IF;
END $$;
REVOKE ALL ON DATABASE aarogen_auth004_test FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CREATE, CONNECT ON DATABASE aarogen_auth004_test TO medconnect_migrator;
GRANT CONNECT ON DATABASE aarogen_auth004_test TO medconnect_app_user;
CREATE ROLE aarogen_auth_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD :'reader_password';
CREATE ROLE aarogen_notification_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD :'worker_password';
ALTER ROLE aarogen_auth_reader SET default_transaction_read_only=on;
GRANT CONNECT ON DATABASE aarogen_auth004_test TO aarogen_auth_reader, aarogen_notification_worker;
