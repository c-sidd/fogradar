import assert from 'node:assert/strict';
import { test } from 'node:test';
import { SessionApi } from '../src/services/api';
import type { Credentials, Setup } from '../src/types/protocol';
test('session API creates simulation metadata and revokes with bearer credentials', async () => {
  const original = globalThis.fetch;
  const credentials: Credentials = {
    session_id: 'a'.repeat(32),
    token: 'secret',
    expires_at: 2000000000,
    websocket_path: '/ws/v1/vehicles',
  };
  const setup: Setup = {
    baseUrl: 'https://example.test',
    vehicleType: 'truck',
    radius: 1000,
    environment: 'simulation',
  };
  const calls: RequestInit[] = [];
  globalThis.fetch = async (_, options) => {
    calls.push(options!);
    await new Promise((resolve) => setTimeout(resolve, 10));
    assert.equal(options!.signal!.aborted, false);
    return options!.method === 'POST'
      ? new Response(JSON.stringify(credentials), { status: 201 })
      : new Response(null, { status: 204 });
  };
  try {
    const api = new SessionApi();
    assert.deepEqual(await api.create(setup), credentials);
    await api.end(setup.baseUrl, credentials);
    assert.deepEqual(JSON.parse(calls[0].body as string), {
      vehicle_type: 'truck',
      discovery_radius_m: 1000,
      environment: 'simulation',
    });
    assert.deepEqual(calls[1].headers, { Authorization: 'Bearer secret' });
  } finally {
    globalThis.fetch = original;
  }
});
