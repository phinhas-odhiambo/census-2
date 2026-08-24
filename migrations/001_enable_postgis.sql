BEGIN;

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- pgcrypto is the better choice here over uuid-ossp because it is built into
-- modern PostgreSQL releases, is maintained by the core project, and provides
-- gen_random_uuid() without any extra dependency or legacy extension.

SELECT postgis_full_version() AS postgis_version;
SELECT current_database() AS database_name;

COMMIT;
