BEGIN;

ALTER TABLE household_locations
    ADD COLUMN IF NOT EXISTS gps_accuracy_status TEXT NOT NULL DEFAULT 'good';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'household_locations_gps_accuracy_status_check'
    ) THEN
        ALTER TABLE household_locations
            ADD CONSTRAINT household_locations_gps_accuracy_status_check
            CHECK (gps_accuracy_status IN ('good', 'fair', 'poor'));
    END IF;
END $$;

UPDATE household_locations
SET gps_accuracy_status = CASE
    WHEN gps_accuracy_m <= 10 THEN 'good'
    WHEN gps_accuracy_m <= 15 THEN 'fair'
    ELSE 'poor'
END
WHERE gps_accuracy_m IS NOT NULL;

CREATE OR REPLACE VIEW household_data_quality AS
SELECT
    h.id AS household_id,
    h.household_code,
    (h.geom IS NULL OR h.gps_accuracy_m IS NULL) AS gps_missing,
    (h.gps_accuracy_m IS NOT NULL AND h.gps_accuracy_m > 15) AS gps_accuracy_poor,
    (h.income_bracket IS NULL OR btrim(h.income_bracket) = '') AS income_missing,
    (h.tenure IS NULL) AS tenure_missing,
    EXISTS (
        SELECT 1 FROM household_members m
        WHERE m.household_id = h.id
          AND (m.name IS NULL OR btrim(m.name) = '' OR m.age IS NULL OR m.age < 0
               OR m.relationship_to_head IS NULL OR btrim(m.relationship_to_head) = ''
               OR m.education_level IS NULL OR btrim(m.education_level) = ''
               OR m.employment_status IS NULL OR btrim(m.employment_status) = '')
    ) AS members_incomplete,
    (
        (h.geom IS NULL OR h.gps_accuracy_m IS NULL)
        OR (h.gps_accuracy_m IS NOT NULL AND h.gps_accuracy_m > 15)
        OR (h.income_bracket IS NULL OR btrim(h.income_bracket) = '')
        OR h.tenure IS NULL
        OR EXISTS (
            SELECT 1 FROM household_members m
            WHERE m.household_id = h.id
              AND (m.name IS NULL OR btrim(m.name) = '' OR m.age IS NULL OR m.age < 0
                   OR m.relationship_to_head IS NULL OR btrim(m.relationship_to_head) = ''
                   OR m.education_level IS NULL OR btrim(m.education_level) = ''
                   OR m.employment_status IS NULL OR btrim(m.employment_status) = '')
        )
    ) AS needs_followup
FROM households h;

CREATE OR REPLACE FUNCTION validate_household_location_accuracy()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.gps_accuracy_m IS NULL OR NEW.gps_accuracy_m <= 0 THEN
        RAISE EXCEPTION 'GPS accuracy must be greater than zero.';
    END IF;

    UPDATE household_locations
    SET gps_accuracy_status = CASE
        WHEN NEW.gps_accuracy_m <= 10 THEN 'good'
        WHEN NEW.gps_accuracy_m <= 15 THEN 'fair'
        ELSE 'poor'
    END
    WHERE id = NEW.id;

    UPDATE households
    SET location_validation_status = 'accepted',
        updated_at = NOW()
    WHERE id = NEW.household_id;

    RETURN NEW;
END;
$$;

COMMIT;
