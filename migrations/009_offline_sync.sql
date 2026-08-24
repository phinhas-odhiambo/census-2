BEGIN;

ALTER TABLE households
    ADD COLUMN IF NOT EXISTS client_uuid UUID;

ALTER TABLE household_members
    ADD COLUMN IF NOT EXISTS client_uuid UUID;

ALTER TABLE household_locations
    ADD COLUMN IF NOT EXISTS client_uuid UUID,
    ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 1;

CREATE UNIQUE INDEX IF NOT EXISTS ux_households_client_uuid
    ON households(client_uuid)
    WHERE client_uuid IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS ux_household_members_client_uuid
    ON household_members(client_uuid)
    WHERE client_uuid IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS ux_household_locations_client_uuid
    ON household_locations(client_uuid)
    WHERE client_uuid IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_households_client_uuid
    ON households(client_uuid);

CREATE INDEX IF NOT EXISTS idx_household_members_client_uuid
    ON household_members(client_uuid);

CREATE INDEX IF NOT EXISTS idx_household_locations_client_uuid
    ON household_locations(client_uuid);

CREATE INDEX IF NOT EXISTS idx_household_locations_version
    ON household_locations(version);

COMMIT;
