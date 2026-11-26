-- scripts/setup_database.sql
-- One-time bootstrap. Tables are created by Alembic migrations, not here.
-- Replace app_db / app_db_test with the values from your .env.

-- ---------------------------------------------------------------
-- 1. Development database
-- ---------------------------------------------------------------
\connect app_db

-- Case-insensitive text: emails compare equal regardless of case,
-- replacing manual casefold() checks in application code.
CREATE EXTENSION IF NOT EXISTS citext;

-- Trigram indexes for fast "search foods by name" (ILIKE '%chick%').
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ---------------------------------------------------------------
-- 2. Test database (so tests never touch development data)
-- ---------------------------------------------------------------
SELECT 'CREATE DATABASE app_db_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'app_db_test')
\gexec

\connect app_db_test

-- Case-insensitive text: emails compare equal regardless of case,
-- replacing manual casefold() checks in application code.
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
-- B-tree GiST indexes for complex queries involving multiple columns.
CREATE EXTENSION IF NOT EXISTS btree_gist;