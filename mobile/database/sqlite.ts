import * as SQLite from 'expo-sqlite';

export const db = SQLite.openDatabaseSync('census.db');

export const initDatabase = async () => {
  try {
    await db.withTransactionAsync(async () => {
      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS sessions (
          id TEXT PRIMARY KEY,
          token TEXT,
          refresh_token TEXT,
          user_json TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
      `);

      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS households (
          id TEXT PRIMARY KEY,
          client_uuid TEXT UNIQUE,
          household_code TEXT,
          housing_type TEXT,
          tenure TEXT,
          income_bracket TEXT,
          water_access INTEGER DEFAULT 0,
          electricity_access INTEGER DEFAULT 0,
          internet_access INTEGER DEFAULT 0,
          submission_status TEXT DEFAULT 'draft',
          synced INTEGER DEFAULT 0,
          created_at TEXT,
          updated_at TEXT
        );
      `);

      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS household_members (
          id TEXT PRIMARY KEY,
          household_client_uuid TEXT,
          client_uuid TEXT UNIQUE,
          name TEXT,
          relationship_to_head TEXT,
          age INTEGER,
          date_of_birth TEXT,
          sex TEXT,
          race TEXT,
          education_level TEXT,
          marital_status TEXT,
          language TEXT,
          employment_status TEXT,
          occupation TEXT,
          version INTEGER DEFAULT 1,
          created_at TEXT,
          updated_at TEXT
        );
      `);

      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS gps_cache (
          id TEXT PRIMARY KEY,
          household_client_uuid TEXT,
          latitude REAL,
          longitude REAL,
          accuracy REAL,
          accuracy_m REAL,
          captured_at TEXT,
          source TEXT,
          gps_status TEXT,
          accuracy_status TEXT,
          created_at TEXT
        );
      `);

      for (const statement of [
        'ALTER TABLE gps_cache ADD COLUMN accuracy_m REAL;',
        'ALTER TABLE gps_cache ADD COLUMN accuracy_status TEXT;',
      ]) {
        try { await db.execAsync(statement); } catch { /* columns already exist */ }
      }

      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS sync_queue (
          id TEXT PRIMARY KEY,
          operation_id TEXT,
          entity TEXT,
          action TEXT,
          client_uuid TEXT,
          payload TEXT,
          status TEXT DEFAULT 'PENDING',
          retry_count INTEGER DEFAULT 0,
          created_at TEXT,
          updated_at TEXT
        );
      `);

      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS drafts (
          id TEXT PRIMARY KEY,
          household_client_uuid TEXT,
          payload TEXT,
          updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
      `);
    });
  } catch (error) {
    console.warn('database init failed', error);
  }
};

export const runDb = async <T>(query: string, params: any[] = []): Promise<T[]> => {
  const result = await db.getAllAsync<T>(query, params);
  return result ?? [];
};

export const executeDb = async (query: string, params: any[] = []) => {
  return db.runAsync(query, params);
};

export const saveDraftState = async (draft: { id?: string; household_client_uuid?: string; payload: string; updated_at?: string }) => {
  const updatedAt = draft.updated_at ?? new Date().toISOString();
  const id = draft.id ?? `draft-${Date.now()}-${Math.random().toString(16).slice(2)}`;

  const existing = await runDb<{ id: string }>(`SELECT id FROM drafts WHERE id = ? LIMIT 1;`, [id]);
  if (existing.length) {
    await executeDb(
      `UPDATE drafts SET household_client_uuid = ?, payload = ?, updated_at = ? WHERE id = ?;`,
      [draft.household_client_uuid ?? null, draft.payload, updatedAt, id],
    );
    return id;
  }

  await executeDb(
    `INSERT INTO drafts (id, household_client_uuid, payload, updated_at) VALUES (?, ?, ?, ?);`,
    [id, draft.household_client_uuid ?? null, draft.payload, updatedAt],
  );
  return id;
};

export const loadDraftState = async (): Promise<{ id: string; household_client_uuid?: string; payload: string; updated_at?: string } | null> => {
  const rows = await runDb<{ id: string; household_client_uuid?: string; payload: string; updated_at?: string }>(
    `SELECT id, household_client_uuid, payload, updated_at FROM drafts ORDER BY updated_at DESC LIMIT 1;`,
  );
  return rows[0] ?? null;
};

export default db;
