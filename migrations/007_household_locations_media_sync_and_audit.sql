BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace WHERE n.nspname = 'public' AND t.typname = 'validation_status') THEN
        CREATE TYPE validation_status AS ENUM ('pending', 'accepted', 'flagged', 'rejected');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS household_locations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL UNIQUE REFERENCES households(id) ON DELETE CASCADE,
    latitude DOUBLE PRECISION NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    geometry GEOMETRY(Point, 4326) NOT NULL,
    gps_accuracy_m NUMERIC(6,2) NOT NULL CHECK (gps_accuracy_m > 0),
    captured_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source TEXT NOT NULL DEFAULT 'gps',
    validation_status validation_status NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_household_locations_household_id
    ON household_locations(household_id);

CREATE INDEX IF NOT EXISTS idx_household_locations_geometry_gist
    ON household_locations USING GIST (geometry);

CREATE INDEX IF NOT EXISTS idx_household_locations_validation_status
    ON household_locations(validation_status, gps_accuracy_m);

CREATE OR REPLACE FUNCTION set_entity_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_household_locations_updated_at ON household_locations;
CREATE TRIGGER trg_household_locations_updated_at
BEFORE UPDATE ON household_locations
FOR EACH ROW
EXECUTE FUNCTION set_entity_updated_at();

CREATE TABLE IF NOT EXISTS household_media (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households(id) ON DELETE CASCADE,
    storage_provider TEXT NOT NULL DEFAULT 's3',
    object_key TEXT NOT NULL,
    file_name TEXT,
    mime_type TEXT,
    file_size_bytes BIGINT,
    status TEXT NOT NULL DEFAULT 'uploaded',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_household_media_household_id
    ON household_media(household_id, created_at DESC);

CREATE TABLE IF NOT EXISTS sync_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID REFERENCES households(id) ON DELETE CASCADE,
    entity_type TEXT NOT NULL,
    entity_id UUID,
    operation_type TEXT NOT NULL CHECK (operation_type IN ('insert','update','delete','sync')),
    payload JSONB,
    sync_status TEXT NOT NULL DEFAULT 'pending' CHECK (sync_status IN ('pending','queued','synced','failed','conflict')),
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    last_error TEXT
);

CREATE INDEX IF NOT EXISTS idx_sync_queue_status_created_at
    ON sync_queue(sync_status, created_at);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type TEXT NOT NULL,
    entity_id UUID,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_entity_type_entity_id
    ON audit_logs(entity_type, entity_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_audit_logs_actor_user_id
    ON audit_logs(actor_user_id, created_at DESC);

CREATE OR REPLACE FUNCTION validate_household_location_accuracy()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.gps_accuracy_m IS NULL OR NEW.gps_accuracy_m <= 0 THEN
        RAISE EXCEPTION 'GPS accuracy must be greater than zero.';
    END IF;

    IF NEW.gps_accuracy_m > 10 THEN
        UPDATE households
        SET location_validation_status = 'flagged',
            submission_status = 'flagged',
            updated_at = NOW()
        WHERE id = NEW.household_id;
    ELSE
        UPDATE households
        SET location_validation_status = 'accepted',
            submission_status = CASE
                WHEN submission_status = 'flagged' THEN 'validated'
                ELSE submission_status
            END,
            updated_at = NOW()
        WHERE id = NEW.household_id;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validate_household_location_accuracy ON household_locations;
CREATE TRIGGER trg_validate_household_location_accuracy
AFTER INSERT OR UPDATE OF geometry, gps_accuracy_m ON household_locations
FOR EACH ROW
EXECUTE FUNCTION validate_household_location_accuracy();

COMMIT;
