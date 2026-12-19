import { z } from 'zod';
import { Fix, Snapshot, Telemetry } from '../types/protocol';
const finite = z.number().finite();
const nonnegative = finite.nonnegative();
const heading = finite.min(0).lt(360).nullable();
const vehicle = z.enum(['car', 'motorcycle', 'truck', 'bus', 'other']);
export const credentialsSchema = z.object({
  session_id: z.string().length(32),
  token: z.string().min(1),
  expires_at: finite,
  websocket_path: z.literal('/ws/v1/vehicles'),
});
const hazardSchema = z.object({
  kind: z.enum(['stationary_vehicle', 'sudden_braking', 'potential_collision']),
  severity: z.enum(['caution', 'potential_hazard']),
  distance_m: nonnegative,
  closing_speed_mps: finite.nullish(),
  estimated_ttc_s: nonnegative.nullish(),
  time_to_closest_approach_s: nonnegative.nullish(),
  closest_approach_m: nonnegative.nullish(),
  deceleration_mps2: nonnegative.nullish(),
});
export const snapshotSchema = z
  .object({
    type: z.literal('vehicles.snapshot'),
    timestamp: finite,
    observer_sequence: finite.int().positive().optional(),
    radius_m: z.union([z.literal(500), z.literal(1000)]),
    environment: z.enum(['live', 'simulation']),
    connected_vehicle_count: nonnegative.int(),
    awareness_status: z.enum([
      'awaiting_location',
      'available',
      'stale_location',
      'poor_gps',
    ]),
    vehicles: z
      .array(
        z.object({
          id: z.string(),
          distance_m: nonnegative,
          bearing_deg: finite.min(0).lt(360),
          relative_bearing_deg: heading,
          speed_mps: nonnegative,
          heading_deg: heading,
          vehicle_type: vehicle,
          accuracy_m: nonnegative,
          age_ms: nonnegative,
          stale: z.boolean(),
          uncertain: z.boolean(),
          risk_level: z.enum([
            'unknown',
            'unassessed',
            'caution',
            'potential_hazard',
          ]),
          hazards: z.array(hazardSchema).max(3).default([]),
        }),
      )
      .max(1000),
  })
  .refine((s) => s.vehicles.length === s.connected_vehicle_count);
export function parseSnapshot(value: unknown): Snapshot {
  return snapshotSchema.parse(value);
}
export function normalizeUrl(raw: string, allowHttp: boolean): string {
  const url = new URL(raw.trim());
  if (
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    url.pathname !== '/'
  )
    throw new Error('Use a backend origin without paths or credentials.');
  if (url.protocol !== 'https:' && !(allowHttp && url.protocol === 'http:'))
    throw new Error(
      'Use HTTPS. HTTP is allowed only in a local development build.',
    );
  return url.origin;
}
export function toTelemetry(
  fix: Fix,
  sessionId: string,
  sequence: number,
  now: number,
): Telemetry | null {
  if (
    ![
      fix.timestamp,
      fix.latitude,
      fix.longitude,
      fix.accuracy,
      fix.speed,
    ].every((x) => typeof x === 'number' && Number.isFinite(x))
  )
    return null;
  if (
    Math.abs(now - fix.timestamp) > 5000 ||
    Math.abs(fix.latitude) > 85.05112878 ||
    Math.abs(fix.longitude) > 180 ||
    fix.accuracy! < 0 ||
    fix.accuracy! > 10000 ||
    fix.speed! < 0 ||
    fix.speed! > 70
  )
    return null;
  const heading =
    fix.heading !== null &&
    Number.isFinite(fix.heading) &&
    fix.heading >= 0 &&
    fix.heading < 360
      ? fix.heading
      : null;
  return {
    type: 'telemetry.update',
    session_id: sessionId,
    sequence,
    timestamp: new Date(fix.timestamp).toISOString(),
    position: {
      latitude: fix.latitude,
      longitude: fix.longitude,
      accuracy_m: fix.accuracy!,
    },
    motion: { speed_mps: fix.speed!, heading_deg: heading },
  };
}
