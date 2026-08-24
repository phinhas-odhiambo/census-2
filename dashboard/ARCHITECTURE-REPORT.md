# Hesabu Census dashboard API architecture report

Inspection date: 23 August 2026

## A. Existing API endpoints

Base URL is configured by `NEXT_PUBLIC_API_URL`.

| Method | Endpoint | Confirmed behavior |
| --- | --- | --- |
| GET | `/api/health/` | Backend health check |
| GET | `/api/v1/` | API v1 status (`Hesabu API v1`) |
| POST | `/api/v1/auth/request-otp/` | Requests phone OTP; response may include `debug_otp` in development |
| POST | `/api/v1/auth/verify-otp/` | Returns `{access, refresh, user}` JWT session |
| POST | `/api/v1/auth/firebase/` | Converts an authenticated Firebase bearer token to a JWT session |
| GET | `/api/v1/auth/me/` | Returns the authenticated user |
| GET/POST | `/api/v1/households/` | List/create households; current GET is scoped to `request.user` |
| GET/PATCH | `/api/v1/households/{id}/` | Household detail; current object permission is owner-only |
| POST | `/api/v1/households/{id}/submit/` | Submit a household |
| POST | `/api/v1/households/{id}/location/` | Write/validate a household GPS location |
| GET/POST | `/api/v1/households/{id}/members/` | List/create members; owner-only |
| GET/PATCH | `/api/v1/households/{id}/members/{member_id}/` | Member detail; owner-only |
| POST | `/api/v1/sync/` | Offline sync for household, member, and location operations |
| GET | `/api/schema/` | OpenAPI schema |
| GET | `/api/docs/` | Swagger UI |

## B. Authentication mechanism

DRF is configured with `FirebaseAuthentication` and `PhoneJWTAuthentication` and accepts `Authorization: Bearer <token>`. OTP verification issues SimpleJWT access and refresh tokens. Firebase private credentials remain server-side. The current backend role model only implements `admin` and `enumerator`; the requested finer-grained roles are not yet present.

## C–E. Data structures

Household responses are wrapped in `{status, data}` and expose IDs, household code, owner ID, housing/tenure/income fields, utility booleans, submission status, and created/updated/submitted timestamps. The serializer does not expose `geom`, GPS accuracy, sync flags, or geography labels.

Member responses expose household member ID, household ID, name, relationship, age/date of birth, sex, race, education, marital status, language, employment, occupation, and timestamps.

There is no standalone submission resource. Submission is represented by `Household.submission_status` and `submitted_at`. Offline sync returns per-operation statuses such as `CREATED`, `UPDATED`, `CONFLICT`, `REJECTED`, and `ALREADY_SYNCED`.

## F. Geographic/GPS fields

The database models contain household `geom`, `gps_accuracy_m`, and `location_validation_status`; `HouseholdLocation` contains latitude, longitude, PostGIS geometry, GPS accuracy/status, captured time, source, and validation status. The write endpoint returns a GeoJSON Point and enumeration-area/duplicate validation statuses. No read-only household-location or boundary endpoint currently exists. `EnumerationArea` exists in the model and migrations, but is not exposed by an API route.

County, sub-county, and ward fields are not present in the inspected Django household serializer/model or exposed API.

## G–H. Statistics and exports

No statistics, dashboard aggregation, activity, data-quality, user-monitoring, geography-summary, map-layer, CSV, Excel, report, or export endpoints were found. The Phase 1 dashboard therefore displays only values safely derived from the confirmed authenticated household list and labels unsupported metrics as unavailable.

## I. Missing endpoints required

The backend should add admin-authorized, server-side endpoints for: dashboard KPI aggregates; time-series submission activity; paginated/filterable admin household search; household detail with member count and permitted location/geography; GeoJSON/vector-tile points and boundaries; geography summaries; population aggregates; data quality issues; sync metrics; user/enumerator activity; global search; export job creation/download; and role/permission administration. These should enforce authorization, pagination/filtering, and aggregation in Django/PostGIS rather than passing raw census data to the browser.

## J. Recommended dashboard architecture

The separate `dashboard/` Next.js application uses an Axios service layer, typed response interfaces, session-scoped bearer token handling, TanStack Query-ready service boundaries, and route-level authentication. Phase 1 includes the shell, OTP administrator login, role gate, navigation, API status treatment, and a contract-aware overview. Later phases can add MapLibre and Recharts once the corresponding backend contracts exist. The mobile application and PostgreSQL/PostGIS are not modified or accessed by the browser.
