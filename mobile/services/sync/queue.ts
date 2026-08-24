import { Alert } from 'react-native';
import api from '../api/client';
import { executeDb, runDb } from '../../database/sqlite';
import { SyncQueueItem } from '../../types';

const createLocalId = () => {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }

  return `local-${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

export const enqueueSyncItem = async (item: Omit<SyncQueueItem, 'id' | 'status' | 'retry_count' | 'created_at' | 'updated_at'>) => {
  const id = createLocalId();
  const createdAt = new Date().toISOString();

  await executeDb(
    `INSERT INTO sync_queue (id, operation_id, entity, action, client_uuid, payload, status, retry_count, created_at, updated_at)
     VALUES (?, ?, ?, ?, ?, ?, 'PENDING', 0, ?, ?);`,
    [id, item.operation_id, item.entity, item.action, item.client_uuid, JSON.stringify(item.payload), createdAt, createdAt],
  );
};

export const getPendingSyncItems = async (): Promise<SyncQueueItem[]> =>
  (await runDb<SyncQueueItem>(`SELECT * FROM sync_queue WHERE status IN ('PENDING','FAILED') ORDER BY created_at ASC;`)).map((row) => ({
    ...row,
    payload: typeof row.payload === 'string' ? JSON.parse(row.payload) : row.payload,
  }));

export const markSyncStatus = async (id: string, status: SyncQueueItem['status'], retryCount?: number) => {
  const updatedAt = new Date().toISOString();
  await executeDb(
    `UPDATE sync_queue SET status = ?, retry_count = COALESCE(?, retry_count), updated_at = ? WHERE id = ?;`,
    [status, retryCount ?? null, updatedAt, id],
  );
};

export const flushSyncQueue = async () => {
  const items = await getPendingSyncItems();
  if (!items.length) return [] as { id: string; status: string; serverId?: string | null }[];

  const results: { id: string; status: string; serverId?: string | null }[] = [];

  for (const item of items) {
    try {
      await markSyncStatus(item.id!, 'SYNCING');
      const response = await api.post('/api/v1/sync/', {
        device_id: 'mobile-device',
        client_timestamp: new Date().toISOString(),
        operations: [{
          operation_id: item.operation_id,
          entity: item.entity,
          action: item.action,
          client_uuid: item.client_uuid,
          version: 1,
          data: item.payload,
        }],
      });

      const result = response.data?.results?.[0];
      if (result?.status === 'CREATED' || result?.status === 'UPDATED' || result?.status === 'ALREADY_SYNCED') {
        await markSyncStatus(item.id!, 'SYNCED', item.retry_count);
        results.push({ id: item.id!, status: 'SYNCED', serverId: result.server_id });
      } else if (result?.status === 'CONFLICT') {
        await markSyncStatus(item.id!, 'CONFLICT', item.retry_count + 1);
        results.push({ id: item.id!, status: 'CONFLICT' });
        Alert.alert('Needs attention', 'This household has information that needs review before it can be synchronized.');
      } else {
        await markSyncStatus(item.id!, 'FAILED', item.retry_count + 1);
        results.push({ id: item.id!, status: 'FAILED' });
      }
    } catch (error) {
      await markSyncStatus(item.id!, 'FAILED', item.retry_count + 1);
      results.push({ id: item.id!, status: 'FAILED' });
    }
  }

  return results;
};
