BEGIN;

CREATE OR REPLACE FUNCTION set_entity_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

CREATE TABLE IF NOT EXISTS administrative_boundary_levels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO administrative_boundary_levels (code, name) VALUES
    ('country', 'Country'),
    ('county', 'County'),
    ('sub_county', 'Sub-County'),
    ('ward', 'Ward'),
    ('enumeration_area', 'Enumeration Area')
ON CONFLICT (code) DO NOTHING;

ALTER TABLE admin_boundaries
    ADD COLUMN IF NOT EXISTS level_code TEXT,
    ADD COLUMN IF NOT EXISTS boundary_code TEXT,
    ADD COLUMN IF NOT EXISTS parent_boundary_id UUID REFERENCES admin_boundaries(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS enumeration_areas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    boundary_id UUID REFERENCES admin_boundaries(id) ON DELETE SET NULL,
    geom GEOMETRY(Polygon, 4326) NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'archived')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_enumeration_areas_geom_gist
    ON enumeration_areas USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_enumeration_areas_boundary_id
    ON enumeration_areas(boundary_id);

DROP TRIGGER IF EXISTS trg_enumeration_areas_updated_at ON enumeration_areas;
CREATE TRIGGER trg_enumeration_areas_updated_at
BEFORE UPDATE ON enumeration_areas
FOR EACH ROW
EXECUTE FUNCTION set_entity_updated_at();

DROP VIEW IF EXISTS household_map_features;
CREATE VIEW household_map_features AS
SELECT
    h.id AS household_id,
    h.household_code,
    h.submission_status,
    l.latitude,
    l.longitude,
    l.gps_accuracy_m,
    ST_AsGeoJSON(l.geometry)::jsonb AS geojson
FROM households h
JOIN household_locations l ON l.household_id = h.id
WHERE h.deleted_at IS NULL;

DROP MATERIALIZED VIEW IF EXISTS dashboard_household_summary;
CREATE MATERIALIZED VIEW dashboard_household_summary AS
SELECT
    COUNT(*) AS total_households,
    COUNT(*) FILTER (WHERE submission_status IN ('submitted','validated','flagged','synced')) AS total_enumerated_households,
    COUNT(DISTINCT m.id) AS total_household_members,
    COUNT(*) FILTER (WHERE tenure = 'owned') AS households_owned,
    COUNT(*) FILTER (WHERE tenure = 'rented') AS households_rented,
    ROUND(AVG(CASE WHEN m.id IS NOT NULL THEN 1 ELSE 0 END), 2) AS average_household_size,
    ROUND(100.0 * AVG(CASE WHEN water_access THEN 1.0 ELSE 0.0 END), 2) AS water_access_pct,
    ROUND(100.0 * AVG(CASE WHEN electricity_access THEN 1.0 ELSE 0.0 END), 2) AS electricity_access_pct,
    ROUND(100.0 * AVG(CASE WHEN internet_access THEN 1.0 ELSE 0.0 END), 2) AS internet_access_pct
FROM households h
LEFT JOIN household_members m ON m.household_id = h.id
WHERE h.deleted_at IS NULL;

COMMIT;
