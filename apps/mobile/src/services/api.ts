import { Credentials, Setup } from '../types/protocol';
import { credentialsSchema } from './protocol';
async function request(url: string, options: RequestInit, timeout: number) {
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), timeout);
  try {
    return await fetch(url, { ...options, signal: abort.signal });
  } finally {
    clearTimeout(timer);
  }
}
export class SessionApi {
  async create(setup: Setup): Promise<Credentials> {
    const response = await request(
      `${setup.baseUrl}/api/v1/sessions`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          vehicle_type: setup.vehicleType,
          discovery_radius_m: setup.radius,
          environment: setup.environment,
        }),
      },
      10000,
    );
    if (!response.ok)
      throw new Error(
        response.status === 403
          ? 'Simulation is disabled on this backend.'
          : response.status === 429
            ? 'Too many session attempts. Wait a minute.'
            : `Backend could not create a session (${response.status}).`,
      );
    return credentialsSchema.parse(await response.json());
  }
  async end(baseUrl: string, credentials: Credentials): Promise<void> {
    const response = await request(
      `${baseUrl}/api/v1/sessions/${credentials.session_id}`,
      {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${credentials.token}` },
      },
      5000,
    );
    if (!response.ok && response.status !== 401)
      throw new Error('Session cleanup unavailable. Server data will expire.');
  }
}
