BEGIN;

CREATE ROLE hesabu_enumerator NOLOGIN;
CREATE ROLE hesabu_dashboard NOLOGIN;

GRANT USAGE ON SCHEMA public TO hesabu_enumerator, hesabu_dashboard;
GRANT SELECT, INSERT, UPDATE ON TABLE households TO hesabu_enumerator;
GRANT SELECT, INSERT, UPDATE ON TABLE household_members TO hesabu_enumerator;
GRANT SELECT ON TABLE household_data_quality TO hesabu_dashboard;
GRANT SELECT ON TABLE household_dashboard_totals TO hesabu_dashboard;
GRANT SELECT ON TABLE household_dashboard_tenure_split TO hesabu_dashboard;
GRANT SELECT ON TABLE household_dashboard_utility_access TO hesabu_dashboard;
GRANT SELECT ON TABLE household_dashboard_education_distribution TO hesabu_dashboard;
GRANT SELECT ON TABLE household_dashboard_employment_distribution TO hesabu_dashboard;

REVOKE ALL ON TABLE households, household_members, users, admin_boundaries FROM PUBLIC;
REVOKE ALL ON TABLE household_dashboard_totals, household_dashboard_tenure_split, household_dashboard_utility_access, household_dashboard_education_distribution, household_dashboard_employment_distribution, household_data_quality FROM PUBLIC;

ALTER TABLE households ENABLE ROW LEVEL SECURITY;
ALTER TABLE household_members ENABLE ROW LEVEL SECURITY;

CREATE POLICY households_select_own
ON households
FOR SELECT
USING (
    current_user = 'hesabu_enumerator'
    AND user_id = current_setting('app.current_user_id', true)::uuid
);

CREATE POLICY households_insert_own
ON households
FOR INSERT
WITH CHECK (
    current_user = 'hesabu_enumerator'
    AND user_id = current_setting('app.current_user_id', true)::uuid
);

CREATE POLICY households_update_own
ON households
FOR UPDATE
USING (
    current_user = 'hesabu_enumerator'
    AND user_id = current_setting('app.current_user_id', true)::uuid
)
WITH CHECK (
    current_user = 'hesabu_enumerator'
    AND user_id = current_setting('app.current_user_id', true)::uuid
);

CREATE POLICY household_members_select_own
ON household_members
FOR SELECT
USING (
    current_user = 'hesabu_enumerator'
    AND EXISTS (
        SELECT 1
        FROM households h
        WHERE h.id = household_members.household_id
          AND h.user_id = current_setting('app.current_user_id', true)::uuid
    )
);

CREATE POLICY household_members_insert_own
ON household_members
FOR INSERT
WITH CHECK (
    current_user = 'hesabu_enumerator'
    AND EXISTS (
        SELECT 1
        FROM households h
        WHERE h.id = household_members.household_id
          AND h.user_id = current_setting('app.current_user_id', true)::uuid
    )
);

CREATE POLICY household_members_update_own
ON household_members
FOR UPDATE
USING (
    current_user = 'hesabu_enumerator'
    AND EXISTS (
        SELECT 1
        FROM households h
        WHERE h.id = household_members.household_id
          AND h.user_id = current_setting('app.current_user_id', true)::uuid
    )
)
WITH CHECK (
    current_user = 'hesabu_enumerator'
    AND EXISTS (
        SELECT 1
        FROM households h
        WHERE h.id = household_members.household_id
          AND h.user_id = current_setting('app.current_user_id', true)::uuid
    )
);

COMMIT;
