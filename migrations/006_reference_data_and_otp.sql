BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace WHERE n.nspname = 'public' AND t.typname = 'otp_status') THEN
        CREATE TYPE otp_status AS ENUM ('pending', 'verified', 'expired', 'failed');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace WHERE n.nspname = 'public' AND t.typname = 'validation_status') THEN
        CREATE TYPE validation_status AS ENUM ('pending', 'accepted', 'flagged', 'rejected');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace WHERE n.nspname = 'public' AND t.typname = 'household_submission_status') THEN
        CREATE TYPE household_submission_status AS ENUM ('draft', 'submitted', 'validated', 'flagged', 'rejected', 'synced');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS otp_verifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    phone TEXT NOT NULL,
    otp_hash TEXT NOT NULL,
    otp_expires_at TIMESTAMPTZ NOT NULL,
    status otp_status NOT NULL DEFAULT 'pending',
    attempts SMALLINT NOT NULL DEFAULT 0,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_otp_verifications_user_id
    ON otp_verifications(user_id);

CREATE INDEX IF NOT EXISTS idx_otp_verifications_phone_status
    ON otp_verifications(phone, status, otp_expires_at);

CREATE TABLE IF NOT EXISTS housing_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tenure_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS education_levels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS marital_statuses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS employment_statuses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS relationship_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS languages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE users
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_users_updated_at ON users;
CREATE TRIGGER trg_users_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

ALTER TABLE households
    ADD COLUMN IF NOT EXISTS housing_type TEXT,
    ADD COLUMN IF NOT EXISTS submission_status household_submission_status NOT NULL DEFAULT 'draft',
    ADD COLUMN IF NOT EXISTS last_synced_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS location_validation_status validation_status NOT NULL DEFAULT 'pending';

ALTER TABLE household_members
    ADD COLUMN IF NOT EXISTS sex TEXT,
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 1;

ALTER TABLE admin_boundaries
    ADD COLUMN IF NOT EXISTS parent_id UUID REFERENCES admin_boundaries(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS code TEXT,
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 1;

CREATE INDEX IF NOT EXISTS idx_households_submission_status
    ON households(submission_status, synced, submitted_at);

CREATE INDEX IF NOT EXISTS idx_households_location_validation_status
    ON households(location_validation_status, gps_accuracy_m);

CREATE INDEX IF NOT EXISTS idx_households_deleted_at
    ON households(deleted_at);

CREATE INDEX IF NOT EXISTS idx_household_members_deleted_at
    ON household_members(deleted_at);

INSERT INTO housing_types (code, name, description) VALUES
    ('permanent', 'Permanent', 'Concrete or permanent structure'),
    ('semi_permanent', 'Semi-Permanent', 'Mixed material structure'),
    ('temporary', 'Temporary', 'Temporary structure'),
    ('other', 'Other', 'Other housing type')
ON CONFLICT (code) DO NOTHING;

INSERT INTO tenure_types (code, name, description) VALUES
    ('owned', 'Owned', 'Owned property'),
    ('rented', 'Rented', 'Rented property'),
    ('occupied_free', 'Occupied Free', 'Occupying without rent'),
    ('other', 'Other', 'Other tenure type')
ON CONFLICT (code) DO NOTHING;

INSERT INTO education_levels (code, name) VALUES
    ('none', 'None'),
    ('primary', 'Primary'),
    ('secondary', 'Secondary'),
    ('tertiary', 'Tertiary'),
    ('other', 'Other')
ON CONFLICT (code) DO NOTHING;

INSERT INTO marital_statuses (code, name) VALUES
    ('single', 'Single'),
    ('married', 'Married'),
    ('widowed', 'Widowed'),
    ('divorced', 'Divorced'),
    ('separated', 'Separated')
ON CONFLICT (code) DO NOTHING;

INSERT INTO employment_statuses (code, name) VALUES
    ('employed', 'Employed'),
    ('self_employed', 'Self-Employed'),
    ('unemployed', 'Unemployed'),
    ('student', 'Student'),
    ('retired', 'Retired'),
    ('other', 'Other')
ON CONFLICT (code) DO NOTHING;

INSERT INTO relationship_types (code, name) VALUES
    ('head', 'Head of Household'),
    ('spouse', 'Spouse'),
    ('child', 'Child'),
    ('son', 'Son'),
    ('daughter', 'Daughter'),
    ('parent', 'Parent'),
    ('sibling', 'Sibling'),
    ('grandchild', 'Grandchild'),
    ('other_relative', 'Other Relative'),
    ('non_relative', 'Non-Relative')
ON CONFLICT (code) DO NOTHING;

INSERT INTO languages (code, name) VALUES
    ('en', 'English'),
    ('sw', 'Swahili'),
    ('ki', 'Kikuyu'),
    ('luo', 'Luo'),
    ('kam', 'Kamba'),
    ('kalenjin', 'Kalenjin'),
    ('som', 'Somali'),
    ('other', 'Other')
ON CONFLICT (code) DO NOTHING;

COMMIT;
