BEGIN;

CREATE INDEX idx_households_geom_gist
    ON households USING GIST (geom);

CREATE INDEX idx_admin_boundaries_geom_gist
    ON admin_boundaries USING GIST (geom);

-- Spatial example: households within 250 metres of a point.
-- SELECT id, household_code
-- FROM households
-- WHERE geom && ST_GeogFromText('POINT(36.8219 -1.2921)')
--   AND ST_DWithin(geom, ST_GeogFromText('POINT(36.8219 -1.2921)'), 250);
--
-- Spatial example: point-in-polygon lookup for a household location.
-- SELECT a.id, a.name, a.level
-- FROM admin_boundaries a
-- WHERE ST_Contains(a.geom::geometry, ST_GeogFromText('POINT(36.8219 -1.2921)')::geometry);

CREATE VIEW household_data_quality AS
SELECT
    h.id AS household_id,
    h.household_code,
    (
        h.geom IS NULL OR h.gps_accuracy_m IS NULL
    ) AS gps_missing,
    (
        h.gps_accuracy_m IS NOT NULL AND h.gps_accuracy_m > 15
    ) AS gps_accuracy_poor,
    (
        h.income_bracket IS NULL OR btrim(h.income_bracket) = ''
    ) AS income_missing,
    (
        h.tenure IS NULL
    ) AS tenure_missing,
    EXISTS (
        SELECT 1
        FROM household_members m
        WHERE m.household_id = h.id
          AND (
              m.name IS NULL OR btrim(m.name) = '' OR
              m.age IS NULL OR m.age < 0 OR
              m.relationship_to_head IS NULL OR btrim(m.relationship_to_head) = '' OR
              m.education_level IS NULL OR btrim(m.education_level) = '' OR
              m.employment_status IS NULL OR btrim(m.employment_status) = ''
          )
    ) AS members_incomplete,
    (
        (
            h.geom IS NULL OR h.gps_accuracy_m IS NULL
        ) OR (
            h.gps_accuracy_m IS NOT NULL AND h.gps_accuracy_m > 15
        ) OR (
            h.income_bracket IS NULL OR btrim(h.income_bracket) = ''
        ) OR (
            h.tenure IS NULL
        ) OR EXISTS (
            SELECT 1
            FROM household_members m
            WHERE m.household_id = h.id
              AND (
                  m.name IS NULL OR btrim(m.name) = '' OR
                  m.age IS NULL OR m.age < 0 OR
                  m.relationship_to_head IS NULL OR btrim(m.relationship_to_head) = '' OR
                  m.education_level IS NULL OR btrim(m.education_level) = '' OR
                  m.employment_status IS NULL OR btrim(m.employment_status) = ''
              )
        )
    ) AS needs_followup
FROM households h;

CREATE VIEW household_dashboard_totals AS
SELECT
    COUNT(*) AS total_households,
    COALESCE(SUM(member_count), 0) AS total_population,
    ROUND(COALESCE(AVG(member_count), 0), 2) AS avg_household_size
FROM (
    SELECT
        h.id,
        COUNT(m.id) AS member_count
    FROM households h
    LEFT JOIN household_members m ON m.household_id = h.id
    GROUP BY h.id
) household_sizes;

CREATE VIEW household_dashboard_tenure_split AS
SELECT
    tenure,
    COUNT(*) AS household_count
FROM households
GROUP BY tenure
ORDER BY tenure;

CREATE VIEW household_dashboard_utility_access AS
SELECT
    ROUND(100.0 * AVG(CASE WHEN water_access THEN 1.0 ELSE 0.0 END), 2) AS water_access_pct,
    ROUND(100.0 * AVG(CASE WHEN electricity_access THEN 1.0 ELSE 0.0 END), 2) AS electricity_access_pct,
    ROUND(100.0 * AVG(CASE WHEN internet_access THEN 1.0 ELSE 0.0 END), 2) AS internet_access_pct
FROM households;

CREATE VIEW household_dashboard_education_distribution AS
SELECT
    education_level,
    COUNT(*) AS member_count
FROM household_members
WHERE education_level IS NOT NULL AND btrim(education_level) <> ''
GROUP BY education_level
ORDER BY member_count DESC, education_level;

CREATE VIEW household_dashboard_employment_distribution AS
SELECT
    employment_status,
    COUNT(*) AS member_count
FROM household_members
WHERE employment_status IS NOT NULL AND btrim(employment_status) <> ''
GROUP BY employment_status
ORDER BY member_count DESC, employment_status;

CREATE OR REPLACE FUNCTION notify_household_change()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM pg_notify(
        'household_submitted',
        json_build_object(
            'id', NEW.id::text,
            'household_code', NEW.household_code,
            'user_id', NEW.user_id::text,
            'submitted_at', NEW.submitted_at::text
        )::text
    );

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_household_change_event
AFTER INSERT OR UPDATE ON households
FOR EACH ROW
EXECUTE FUNCTION notify_household_change();

COMMIT;
