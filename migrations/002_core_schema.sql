BEGIN;

CREATE TYPE user_role AS ENUM ('enumerator', 'admin');
CREATE TYPE tenure_type AS ENUM ('owned', 'rented');

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    phone TEXT NOT NULL UNIQUE,
    role user_role NOT NULL DEFAULT 'enumerator',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE SEQUENCE household_code_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

CREATE TABLE households (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_code TEXT NOT NULL UNIQUE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    tenure tenure_type,
    income_bracket TEXT,
    water_access BOOLEAN NOT NULL DEFAULT FALSE,
    electricity_access BOOLEAN NOT NULL DEFAULT FALSE,
    internet_access BOOLEAN NOT NULL DEFAULT FALSE,
    geom GEOGRAPHY(Point, 4326),
    gps_accuracy_m NUMERIC(6,2) CHECK (gps_accuracy_m IS NULL OR gps_accuracy_m > 0),
    photo_url TEXT,
    synced BOOLEAN NOT NULL DEFAULT FALSE,
    field_visit_scheduled BOOLEAN NOT NULL DEFAULT FALSE,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT households_household_code_format CHECK (household_code ~ '^HH-[0-9]{4}-[0-9]{6}$')
);

CREATE TABLE household_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households(id) ON DELETE CASCADE,
    name TEXT,
    relationship_to_head TEXT,
    age SMALLINT CHECK (age IS NULL OR age >= 0),
    date_of_birth DATE,
    race TEXT,
    education_level TEXT,
    marital_status TEXT,
    language TEXT,
    employment_status TEXT,
    occupation TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE admin_boundaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    level TEXT NOT NULL,
    geom GEOGRAPHY(Polygon, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION generate_household_code()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.household_code IS NULL OR btrim(NEW.household_code) = '' THEN
        NEW.household_code := format(
            'HH-%s-%s',
            EXTRACT(YEAR FROM CURRENT_DATE)::int,
            lpad(nextval('household_code_seq')::text, 6, '0')
        );
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_generate_household_code
BEFORE INSERT ON households
FOR EACH ROW
EXECUTE FUNCTION generate_household_code();

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_households_updated_at
BEFORE UPDATE ON households
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_household_members_updated_at
BEFORE UPDATE ON household_members
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

CREATE INDEX idx_households_user_id
    ON households(user_id);

CREATE INDEX idx_households_submitted_at
    ON households(submitted_at);

CREATE INDEX idx_household_members_household_id
    ON household_members(household_id);

CREATE INDEX idx_admin_boundaries_name_level
    ON admin_boundaries(name, level);

COMMIT;
