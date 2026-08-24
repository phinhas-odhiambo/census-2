BEGIN;

INSERT INTO users (id, phone, role, created_at) VALUES
    ('11111111-1111-4111-8111-111111111111', '+254700000001', 'enumerator', NOW()),
    ('22222222-2222-4222-8222-222222222222', '+254700000002', 'enumerator', NOW()),
    ('33333333-3333-4333-8333-333333333333', '+254700000003', 'enumerator', NOW()),
    ('44444444-4444-4444-8444-444444444444', '+254700000004', 'admin', NOW())
ON CONFLICT (phone) DO NOTHING;

INSERT INTO households (
    id,
    user_id,
    tenure,
    income_bracket,
    water_access,
    electricity_access,
    internet_access,
    geom,
    gps_accuracy_m,
    photo_url,
    synced,
    field_visit_scheduled,
    submitted_at,
    created_at,
    updated_at
) VALUES
    ('a1111111-1111-4111-8111-111111111111', '11111111-1111-4111-8111-111111111111', 'owned', '5000-10000', TRUE, TRUE, TRUE, ST_GeogFromText('POINT(36.821900 -1.292100)'), 3.20, 'https://example.com/photos/hh-1.jpg', TRUE, FALSE, '2026-08-04T08:15:00Z', NOW(), NOW()),
    ('a2222222-2222-4222-8222-222222222222', '11111111-1111-4111-8111-111111111111', 'rented', '2000-5000', TRUE, TRUE, FALSE, ST_GeogFromText('POINT(36.823500 -1.295500)'), 7.40, 'https://example.com/photos/hh-2.jpg', FALSE, FALSE, '2026-08-04T09:10:00Z', NOW(), NOW()),
    ('a3333333-3333-4333-8333-333333333333', '11111111-1111-4111-8111-111111111111', 'owned', NULL, TRUE, FALSE, FALSE, ST_GeogFromText('POINT(36.818200 -1.287500)'), 12.80, NULL, TRUE, TRUE, '2026-08-05T07:30:00Z', NOW(), NOW()),
    ('a4444444-4444-4444-8444-444444444444', '22222222-2222-4222-8222-222222222222', 'rented', '10000-20000', FALSE, TRUE, TRUE, ST_GeogFromText('POINT(36.810500 -1.289900)'), 4.10, 'https://example.com/photos/hh-4.jpg', TRUE, FALSE, '2026-08-05T11:45:00Z', NOW(), NOW()),
    ('a5555555-5555-4555-8555-555555555555', '22222222-2222-4222-8222-222222222222', 'owned', '1000-2000', TRUE, TRUE, FALSE, ST_GeogFromText('POINT(36.816000 -1.300300)'), 18.90, NULL, FALSE, FALSE, '2026-08-06T10:00:00Z', NOW(), NOW()),
    ('a6666666-6666-4666-8666-666666666666', '22222222-2222-4222-8222-222222222222', 'owned', '2000-5000', TRUE, TRUE, TRUE, ST_GeogFromText('POINT(36.804400 -1.299100)'), 2.10, 'https://example.com/photos/hh-6.jpg', TRUE, FALSE, '2026-08-06T14:20:00Z', NOW(), NOW()),
    ('a7777777-7777-4777-8777-777777777777', '33333333-3333-4333-8333-333333333333', 'rented', NULL, FALSE, FALSE, FALSE, ST_GeogFromText('POINT(36.831200 -1.282900)'), 9.55, 'https://example.com/photos/hh-7.jpg', FALSE, TRUE, '2026-08-07T06:55:00Z', NOW(), NOW()),
    ('a8888888-8888-4888-8888-888888888888', '33333333-3333-4333-8333-333333333333', 'owned', '2000-5000', TRUE, TRUE, TRUE, ST_GeogFromText('POINT(36.834600 -1.289800)'), 4.75, NULL, TRUE, FALSE, '2026-08-07T09:30:00Z', NOW(), NOW()),
    ('a9999999-9999-4999-8999-999999999999', '33333333-3333-4333-8333-333333333333', 'rented', '5000-10000', TRUE, FALSE, FALSE, ST_GeogFromText('POINT(36.800900 -1.291700)'), 25.40, 'https://example.com/photos/hh-9.jpg', TRUE, FALSE, '2026-08-08T08:10:00Z', NOW(), NOW()),
    ('b1111111-1111-4111-8111-111111111112', '11111111-1111-4111-8111-111111111111', 'owned', '10000-20000', TRUE, TRUE, TRUE, ST_GeogFromText('POINT(36.828500 -1.304000)'), 2.90, 'https://example.com/photos/hh-10.jpg', TRUE, FALSE, '2026-08-08T12:00:00Z', NOW(), NOW()),
    ('b2222222-2222-4222-8222-222222222223', '22222222-2222-4222-8222-222222222222', 'rented', '2000-5000', TRUE, TRUE, FALSE, NULL, 11.80, NULL, FALSE, FALSE, '2026-08-09T07:15:00Z', NOW(), NOW()),
    ('b3333333-3333-4333-8333-333333333334', '22222222-2222-4222-8222-222222222222', 'owned', '5000-10000', TRUE, TRUE, TRUE, ST_GeogFromText('POINT(36.822100 -1.278600)'), 5.60, 'https://example.com/photos/hh-12.jpg', TRUE, FALSE, '2026-08-09T10:20:00Z', NOW(), NOW()),
    ('b4444444-4444-4444-8444-444444444445', '33333333-3333-4333-8333-333333333333', 'rented', '1000-2000', FALSE, FALSE, FALSE, ST_GeogFromText('POINT(36.812800 -1.298500)'), 3.85, 'https://example.com/photos/hh-13.jpg', FALSE, TRUE, '2026-08-09T13:05:00Z', NOW(), NOW()),
    ('b5555555-5555-4555-8555-555555555556', '33333333-3333-4333-8333-333333333333', 'owned', '2000-5000', TRUE, TRUE, TRUE, ST_GeogFromText('POINT(36.806700 -1.286600)'), 6.20, NULL, TRUE, TRUE, '2026-08-10T15:25:00Z', NOW(), NOW()),
    ('b6666666-6666-4666-8666-666666666667', '11111111-1111-4111-8111-111111111111', 'rented', '5000-10000', TRUE, TRUE, FALSE, ST_GeogFromText('POINT(36.829500 -1.288400)'), 13.60, 'https://example.com/photos/hh-15.jpg', TRUE, FALSE, '2026-08-10T16:35:00Z', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO household_members (
    id,
    household_id,
    name,
    relationship_to_head,
    age,
    date_of_birth,
    race,
    education_level,
    marital_status,
    language,
    employment_status,
    occupation,
    created_at,
    updated_at
) VALUES
    ('c1111111-1111-4111-8111-111111111111', 'a1111111-1111-4111-8111-111111111111', 'Achieng Wanjiku', 'head', 42, '1984-02-14', 'Kikuyu', 'secondary', 'married', 'Kiswahili', 'employed', 'Teacher', NOW(), NOW()),
    ('c1111111-1111-4111-8111-111111111112', 'a1111111-1111-4111-8111-111111111111', 'Otieno Wanjiku', 'son', 19, '2007-06-06', 'Luo', 'secondary', 'single', 'English', 'student', 'Student', NOW(), NOW()),
    ('c1111111-1111-4111-8111-111111111113', 'a1111111-1111-4111-8111-111111111111', 'Mariam Wanjiku', 'spouse', 36, '1990-08-21', 'Kalenjin', 'primary', 'married', 'Kiswahili', 'self-employed', 'Trader', NOW(), NOW()),
    ('c2222222-2222-4222-8222-222222222222', 'a2222222-2222-4222-8222-222222222222', 'Njeri Kamau', 'head', 31, '1995-05-09', 'Kikuyu', 'tertiary', 'married', 'Kiswahili', 'employed', 'Nurse', NOW(), NOW()),
    ('c2222222-2222-4222-8222-222222222223', 'a2222222-2222-4222-8222-222222222222', NULL, 'daughter', 8, '2018-12-12', 'Kikuyu', 'primary', 'single', 'Kiswahili', 'student', 'Student', NOW(), NOW()),
    ('c3333333-3333-4333-8333-333333333333', 'a3333333-3333-4333-8333-333333333333', 'Peter Ndegwa', 'head', 48, '1978-04-02', 'Kikuyu', 'secondary', 'married', 'English', 'employed', 'Driver', NOW(), NOW()),
    ('c3333333-3333-4333-8333-333333333334', 'a3333333-3333-4333-8333-333333333333', 'Jane Ndegwa', 'spouse', 44, '1982-11-27', 'Embu', NULL, 'widowed', 'Kiswahili', NULL, 'Housewife', NOW(), NOW()),
    ('c4444444-4444-4444-8444-444444444444', 'a4444444-4444-4444-8444-444444444444', 'Daniel Mutua', 'head', 35, '1991-07-10', 'Kamba', 'secondary', 'single', 'Kiswahili', 'employed', 'Electrician', NOW(), NOW()),
    ('c4444444-4444-4444-8444-444444444445', 'a4444444-4444-4444-8444-444444444444', 'Grace Wambui', 'daughter', 13, '2013-09-18', 'Kikuyu', 'primary', 'single', 'English', 'student', 'Student', NOW(), NOW()),
    ('c5555555-5555-4555-8555-555555555555', 'a5555555-5555-4555-8555-555555555555', 'Samuel Ouma', 'head', 57, '1969-01-25', 'Luo', 'primary', 'married', 'Kiswahili', 'retired', 'Farmer', NOW(), NOW()),
    ('c5555555-5555-4555-8555-555555555556', 'a5555555-5555-4555-8555-555555555555', 'Beatrice Ouma', 'spouse', 50, '1976-05-11', 'Luo', 'secondary', 'married', 'Dholuo', 'unemployed', 'None', NOW(), NOW()),
    ('c6666666-6666-4666-8666-666666666666', 'a6666666-6666-4666-8666-666666666666', 'Mary Atieno', 'head', 29, '1997-03-04', 'Luo', 'tertiary', 'single', 'English', 'employed', 'Software Engineer', NOW(), NOW()),
    ('c6666666-6666-4666-8666-666666666667', 'a6666666-6666-4666-8666-666666666666', 'Faith Atieno', 'sister', 11, '2015-07-14', 'Luo', 'primary', 'single', 'Kiswahili', 'student', 'Student', NOW(), NOW()),
    ('c7777777-7777-4777-8777-777777777777', 'a7777777-7777-4777-8777-777777777777', 'Moses Kibet', 'head', 46, '1980-02-03', 'Kalenjin', 'secondary', 'married', 'Kiswahili', NULL, 'Mechanic', NOW(), NOW()),
    ('c7777777-7777-4777-8777-777777777778', 'a7777777-7777-4777-8777-777777777777', 'Sarah Kibet', 'spouse', 39, '1987-12-09', 'Kalenjin', 'primary', 'married', 'Kiswahili', 'self-employed', 'Retail', NOW(), NOW()),
    ('c8888888-8888-4888-8888-888888888888', 'a8888888-8888-4888-8888-888888888888', 'Irene Mugo', 'head', 41, '1985-01-21', 'Kikuyu', 'tertiary', 'married', 'English', 'employed', 'Accountant', NOW(), NOW()),
    ('c8888888-8888-4888-8888-888888888889', 'a8888888-8888-4888-8888-888888888888', 'Kevin Mugo', 'son', 17, '2009-10-30', 'Kikuyu', 'secondary', 'single', 'English', 'student', 'Student', NOW(), NOW()),
    ('c9999999-9999-4999-8999-999999999999', 'a9999999-9999-4999-8999-999999999999', 'David Mwangi', 'head', 52, '1974-08-10', 'Kikuyu', 'primary', 'married', 'Kiswahili', 'employed', 'Farmer', NOW(), NOW()),
    ('c9999999-9999-4999-8999-999999999910', 'a9999999-9999-4999-8999-999999999999', 'Lucy Mwangi', 'spouse', 45, '1981-02-15', 'Kikuyu', 'secondary', 'married', 'Kiswahili', 'unemployed', 'None', NOW(), NOW()),
    ('d1111111-1111-4111-8111-111111111111', 'b1111111-1111-4111-8111-111111111112', 'Joseph Muthoni', 'head', 38, '1988-04-13', 'Kikuyu', 'tertiary', 'married', 'English', 'employed', 'Architect', NOW(), NOW()),
    ('d1111111-1111-4111-8111-111111111112', 'b1111111-1111-4111-8111-111111111112', 'Hellen Muthoni', 'spouse', 34, '1992-03-19', 'Kikuyu', 'secondary', 'married', 'Kiswahili', 'employed', 'Designer', NOW(), NOW()),
    ('d1111111-1111-4111-8111-111111111113', 'b1111111-1111-4111-8111-111111111112', 'Esther Muthoni', 'daughter', 10, '2016-11-26', 'Kikuyu', 'primary', 'single', 'Kiswahili', 'student', 'Student', NOW(), NOW()),
    ('d2222222-2222-4222-8222-222222222222', 'b2222222-2222-4222-8222-222222222223', 'Musa Ali', 'head', 63, '1963-06-02', 'Somali', 'primary', 'married', 'Swahili', 'retired', 'Watchman', NOW(), NOW()),
    ('d2222222-2222-4222-8222-222222222223', 'b2222222-2222-4222-8222-222222222223', NULL, 'daughter', 16, '2010-07-26', 'Somali', 'secondary', 'single', 'Swahili', 'student', 'Student', NOW(), NOW()),
    ('d3333333-3333-4333-8333-333333333333', 'b3333333-3333-4333-8333-333333333334', 'Grace Nduta', 'head', 27, '1999-12-28', 'Kikuyu', 'secondary', 'single', 'Kiswahili', 'employed', 'Receptionist', NOW(), NOW()),
    ('d3333333-3333-4333-8333-333333333334', 'b3333333-3333-4333-8333-333333333334', 'Baby Nduta', 'child', 2, '2024-05-01', 'Kikuyu', 'none', 'single', 'Kiswahili', 'student', 'Child', NOW(), NOW()),
    ('d4444444-4444-4444-8444-444444444444', 'b4444444-4444-4444-8444-444444444445', 'Abdullahi Yusuf', 'head', 54, '1972-09-14', 'Somali', 'primary', 'married', 'Somali', 'self-employed', 'Businessman', NOW(), NOW()),
    ('d4444444-4444-4444-8444-444444444445', 'b4444444-4444-4444-8444-444444444445', 'Amina Yusuf', 'spouse', 50, '1976-11-30', 'Somali', 'none', 'married', 'Somali', 'unemployed', 'Housewife', NOW(), NOW()),
    ('d5555555-5555-4555-8555-555555555555', 'b5555555-5555-4555-8555-555555555556', 'Maina Karanja', 'head', 33, '1993-04-05', 'Kikuyu', 'secondary', 'single', 'English', 'employed', 'Logistics Officer', NOW(), NOW()),
    ('d5555555-5555-4555-8555-555555555556', 'b5555555-5555-4555-8555-555555555556', 'Ruth Karanja', 'sister', 9, '2017-08-16', 'Kikuyu', 'primary', 'single', 'Kiswahili', 'student', 'Student', NOW(), NOW()),
    ('d6666666-6666-4666-8666-666666666666', 'b6666666-6666-4666-8666-666666666667', 'Philip Odhiambo', 'head', 41, '1985-10-19', 'Luo', 'tertiary', 'married', 'English', 'employed', 'Lawyer', NOW(), NOW()),
    ('d6666666-6666-4666-8666-666666666667', 'b6666666-6666-4666-8666-666666666667', 'Nancy Odhiambo', 'spouse', 37, '1989-02-12', 'Luo', 'secondary', 'married', 'Kiswahili', 'employed', 'Teacher', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

COMMIT;
