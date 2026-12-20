import assert from 'node:assert/strict';
import { test } from 'node:test';
import { SessionController } from '../src/stores/session';
import {
  normalizeUrl,
  parseSnapshot,
  toTelemetry,
} from '../src/services/protocol';
import { radarPoint } from '../src/utils/radar';
import {
  hasStreetAccuracy,
  hasMapPreviewAccuracy,
} from '../src/utils/locationQuality';
import {
  discoveryRing,
  offsetLocation,
  peerMapFeatures,
  roadMapZoom,
} from '../src/utils/roadMap';
import type { Credentials, Fix, Setup } from '../src/types/protocol';
const setup: Setup = {
  baseUrl: 'https://example.test',
  vehicleType: 'car',
  radius: 500,
  environment: 'live',
};
const credentials: Credentials = {
  session_id: 'a'.repeat(32),
  token: 'test-secret',
  expires_at: 2000000000,
  websocket_path: '/ws/v1/vehicles',
};
const fix: Fix = {
  timestamp: 10000,
  latitude: 28,
  longitude: 77,
  accuracy: 5,
  speed: 0,
  heading: -1,
};
function harness() {
  let now = 10000,
    removed = 0,
    closed = 0,
    deleted = 0;
  let onFix: (fix: Fix) => void = () => {};
  let message: (value: unknown) => void = () => {};
  let disconnected = () => {};
  const sent: unknown[] = [];
  const location = {
    permission: async (): Promise<'already-granted' | 'newly-granted'> =>
      'already-granted',
    watch: async (cb: typeof onFix) => {
      onFix = cb;
      return () => {
        removed++;
      };
    },
  };
  const api = {
    create: async () => credentials,
    end: async () => {
      deleted++;
    },
  };
  const controller = new SessionController(
    api,
    location,
    async (_, __, onMessage, onDisconnect) => {
      message = onMessage;
      disconnected = onDisconnect;
      return {
        send: (value) => {
          sent.push(value);
        },
        close: () => {
          closed++;
        },
      };
    },
    () => now,
  );
  return {
    controller,
    api,
    location,
    sent,
    emit: (f: Fix) => onFix(f),
    receive: (v: unknown) => message(v),
    disconnect: () => disconnected(),
    setNow: (v: number) => {
      now = v;
    },
    counts: () => ({ removed, closed, deleted }),
  };
}
const snapshot = {
  type: 'vehicles.snapshot',
  timestamp: 10,
  radius_m: 500,
  environment: 'live',
  connected_vehicle_count: 0,
  vehicles: [],
  awareness_status: 'available',
};

test('telemetry preserves SI, UTC and unknown heading; rejects missing speed, old and invalid fixes', () => {
  const result = toTelemetry(fix, credentials.session_id, 1, 10000)!;
  assert.equal(result.motion.speed_mps, 0);
  assert.equal(result.motion.heading_deg, null);
  assert.equal(result.timestamp, '1970-01-01T00:00:10.000Z');
  for (const change of [
    { speed: null },
    { accuracy: null },
    { latitude: 89 },
    { speed: -1 },
    { speed: NaN },
    { timestamp: 0 },
  ])
    assert.equal(
      toTelemetry({ ...fix, ...change }, credentials.session_id, 1, 10000),
      null,
    );
});
test('origin validation blocks credentials, paths and production HTTP', () => {
  assert.equal(
    normalizeUrl(' http://10.0.2.2:8000 ', true),
    'http://10.0.2.2:8000',
  );
  for (const url of [
    'http://host',
    'https://user:pass@host',
    'https://host/path',
    'wss://host',
    'https://host/?token=secret',
  ])
    assert.throws(() => normalizeUrl(url, false));
});
test('incoming snapshots are validated', () => {
  assert.equal(parseSnapshot(snapshot).awareness_status, 'available');
  assert.throws(() =>
    parseSnapshot({ ...snapshot, connected_vehicle_count: 1 }),
  );
});
test('radar bearing math is north-up and clamps range', () => {
  assert.deepEqual(radarPoint(500, 0, 500, 150), { x: 150, y: 0 });
  assert.equal(radarPoint(1000, 90, 500, 150).x, 300);
});
test('street radar projects north and east in metres and wraps the date line', () => {
  const [east, eastLat] = offsetLocation([0, 0], 500, 90);
  const [northLng, north] = offsetLocation([0, 0], 500, 0);
  assert.ok(Math.abs(east - 0.0044966) < 0.000001);
  assert.ok(Math.abs(north - 0.0044966) < 0.000001);
  assert.ok(Math.abs(eastLat) < 0.000001 && Math.abs(northLng) < 0.000001);
  assert.ok(offsetLocation([179.999, 0], 500, 90)[0] < -179.99);
  const ring = discoveryRing([179.999, 0], 500).features[0].geometry
    .coordinates;
  assert.ok(ring.every(([lng]) => Math.abs(lng - 179.999) < 0.01));
  assert.ok(
    Math.abs(roadMapZoom(0, 360, 500) - roadMapZoom(0, 360, 1000) - 1) <
      0.000001,
  );
});
test('sends valid fixes once per second, heartbeat, and stops all resources', async () => {
  const h = harness();
  await h.controller.start(setup);
  try {
    h.emit(fix);
    h.emit(fix);
    assert.equal(h.sent.length, 1);
    h.setNow(11000);
    h.emit({ ...fix, timestamp: 11000 });
    assert.equal(h.sent.length, 2);
    h.controller.tick();
    assert.deepEqual(h.sent.at(-1), { type: 'heartbeat.ping' });
    h.receive(snapshot);
    assert.ok(h.controller.state.snapshot);
    assert.equal(h.controller.state.snapshotFix?.timestamp, 11000);
    // A newer local fix can move the camera before the next server snapshot.
    h.setNow(12000);
    h.emit({ ...fix, timestamp: 12000 });
    assert.equal(h.controller.state.snapshotFix?.timestamp, 11000);
    // A snapshot may describe the first fix even after the third one was sent.
    h.receive({ ...snapshot, observer_sequence: 1 });
    assert.equal(h.controller.state.snapshotFix?.timestamp, 10000);
    h.receive({ ...snapshot, observer_sequence: 99 });
    assert.equal(h.controller.state.snapshotFix, null);
    h.setNow(15000);
    h.controller.tick();
    assert.equal(h.controller.state.snapshot, null);
  } finally {
    await h.controller.stop();
  }
  assert.deepEqual(h.counts(), { removed: 1, closed: 1, deleted: 1 });
  assert.equal(h.controller.state.fix, null);
});
test('disconnect clears peers and creates fresh sessions on restart', async () => {
  const h = harness();
  await h.controller.start(setup);
  h.receive(snapshot);
  h.disconnect();
  assert.equal(h.controller.state.phase, 'idle');
  assert.equal(h.controller.state.snapshot, null);
  await h.controller.start(setup);
  await h.controller.stop();
  assert.equal(h.counts().deleted, 2);
});
test('brief GPS gaps keep the last map center until a fresh location or session stop', async () => {
  const h = harness();
  await h.controller.start(setup);
  try {
    h.emit(fix);
    assert.deepEqual(h.controller.getSnapshot().mapCenter, [77, 28]);
    h.setNow(14000);
    h.controller.tick();
    assert.equal(h.controller.getSnapshot().fix, null);
    assert.deepEqual(h.controller.getSnapshot().mapCenter, [77, 28]);

    h.emit({ ...fix, longitude: 77.001 });
    assert.equal(h.controller.getSnapshot().fix, null);
    assert.deepEqual(h.controller.getSnapshot().mapCenter, [77, 28]);

    h.emit({ ...fix, timestamp: 14000, longitude: 77.001 });
    assert.equal(h.controller.getSnapshot().fix?.timestamp, 14000);
    assert.deepEqual(h.controller.getSnapshot().mapCenter, [77.001, 28]);

    h.setNow(15000);
    h.emit({ ...fix, timestamp: 15000, longitude: 77.002, accuracy: 60 });
    assert.equal(h.controller.getSnapshot().fix?.accuracy, 60);
    assert.deepEqual(h.controller.getSnapshot().mapCenter, [77.001, 28]);
  } finally {
    await h.controller.stop();
  }
  assert.equal(h.controller.getSnapshot().mapCenter, null);
});

test('GPS quality accepts backend boundary and only previews approximate fixes', async () => {
  assert.equal(hasStreetAccuracy({ ...fix, accuracy: 30 }), true);
  assert.equal(hasStreetAccuracy({ ...fix, accuracy: 50 }), true);
  for (const accuracy of [50.01, NaN, Infinity, -1, null])
    assert.equal(hasStreetAccuracy({ ...fix, accuracy }), false);
  assert.equal(hasMapPreviewAccuracy({ ...fix, accuracy: 1001 }), false);
  const h = harness();
  await h.controller.start(setup);
  try {
    h.emit({ ...fix, accuracy: 120 });
    assert.deepEqual(h.controller.state.mapCenter, [77, 28]);
    assert.equal(hasStreetAccuracy(h.controller.state.fix), false);
    let notifications = 0;
    const unsubscribe = h.controller.subscribe(() => notifications++);
    h.emit({ ...fix, accuracy: 120 });
    assert.equal(notifications, 0);
    assert.equal(h.sent.length, 1);
    h.setNow(11000);
    h.emit({ ...fix, timestamp: 11000, longitude: 77.001, accuracy: 30 });
    assert.deepEqual(h.controller.state.mapCenter, [77.001, 28]);
    h.setNow(14000);
    h.controller.tick();
    h.emit({ ...fix, timestamp: 12000, longitude: 77.002 });
    // A still-fresh cached update after expiry can resume, but not an older one.
    assert.deepEqual(h.controller.state.mapCenter, [77.002, 28]);
    const sentCount = h.sent.length;
    h.emit({ ...fix, timestamp: 11500, longitude: 77.003 });
    assert.deepEqual(h.controller.state.mapCenter, [77.002, 28]);
    assert.equal(h.sent.length, sentCount);
    unsubscribe();
  } finally {
    await h.controller.stop();
  }
});
test('stop during pending session creation revokes the late token', async () => {
  const h = harness();
  let resolve!: (value: Credentials) => void;
  h.api.create = () =>
    new Promise((r) => {
      resolve = r;
    });
  const pending = h.controller.start(setup);
  await Promise.resolve();
  await h.controller.stop();
  resolve(credentials);
  await pending;
  assert.equal(h.controller.state.phase, 'idle');
  assert.equal(h.counts().deleted, 1);
});
test('late GPS watcher is removed after stop', async () => {
  const h = harness();
  let resolve!: (value: () => void) => void;
  let removed = false;
  h.location.watch = () =>
    new Promise((r) => {
      resolve = r;
    });
  const pending = h.controller.start(setup);
  for (let i = 0; i < 8; i++) await Promise.resolve();
  await h.controller.stop();
  resolve(() => {
    removed = true;
  });
  await pending;
  assert.ok(removed);
  assert.equal(h.controller.state.phase, 'idle');
});
test('denied permissions never create a remote session', async () => {
  const h = harness();
  let created = false;
  h.location.permission = async () => {
    throw new Error('Permission denied');
  };
  h.api.create = async () => {
    created = true;
    return credentials;
  };
  await h.controller.start(setup);
  assert.equal(created, false);
  assert.equal(h.controller.state.phase, 'idle');
});
test('permission activity pauses startup without sharing until a new foreground tap', async () => {
  const h = harness();
  let grant!: (value: 'newly-granted') => void;
  let created = 0;
  h.location.permission = () =>
    new Promise((resolve) => {
      grant = resolve;
    });
  h.api.create = async () => {
    created++;
    return credentials;
  };
  const pending = h.controller.start(setup);
  h.controller.setForeground(false);
  assert.equal(h.controller.getSnapshot().phase, 'checking-permission');
  grant('newly-granted');
  await pending;
  assert.match(h.controller.getSnapshot().message ?? '', /Tap Start session/);
  await h.controller.start(setup);
  assert.equal(created, 0);

  h.controller.setForeground(true);
  h.location.permission = async () => 'already-granted';
  await h.controller.start(setup);
  assert.equal(created, 1);
  assert.equal(h.controller.getSnapshot().phase, 'active');
  h.controller.setForeground(false);
  assert.equal(h.controller.getSnapshot().phase, 'idle');
  assert.deepEqual(h.counts(), { removed: 1, closed: 1, deleted: 1 });
});
test('cross-environment snapshot stops the session', async () => {
  const h = harness();
  await h.controller.start(setup);
  h.receive({ ...snapshot, environment: 'simulation' });
  assert.equal(h.controller.state.phase, 'idle');
});

test('hazard snapshots accept typed conditions and reject invalid estimates', () => {
  const peer = {
    id: 'a',
    distance_m: 50,
    bearing_deg: 0,
    relative_bearing_deg: 0,
    speed_mps: 0,
    heading_deg: null,
    vehicle_type: 'truck',
    accuracy_m: 3,
    age_ms: 100,
    stale: false,
    uncertain: false,
    risk_level: 'potential_hazard',
    hazards: [
      {
        kind: 'potential_collision',
        severity: 'potential_hazard',
        distance_m: 50,
        time_to_closest_approach_s: 5,
      },
    ],
  };
  assert.equal(
    parseSnapshot({ ...snapshot, connected_vehicle_count: 1, vehicles: [peer] })
      .vehicles[0].hazards[0].kind,
    'potential_collision',
  );
  const visible = parseSnapshot({
    ...snapshot,
    connected_vehicle_count: 1,
    vehicles: [peer],
  });
  assert.equal(
    peerMapFeatures([77, 28], visible).features[0].properties?.label,
    '0 km/h',
  );
  const movingPeer = { ...visible.vehicles[0], speed_mps: 10 };
  assert.equal(
    peerMapFeatures([77, 28], { ...visible, vehicles: [movingPeer] })
      .features[0].properties?.label,
    '36 km/h',
  );
  assert.equal(
    peerMapFeatures([77, 28], {
      ...visible,
      vehicles: [{ ...movingPeer, stale: true }],
    }).features.length,
    0,
  );
  assert.equal(
    peerMapFeatures([77, 28], {
      ...visible,
      vehicles: [{ ...movingPeer, uncertain: true }],
    }).features.length,
    0,
  );
  assert.equal(peerMapFeatures(null, visible).features.length, 0);
  assert.equal(
    peerMapFeatures([77, 28], {
      ...visible,
      vehicles: [{ ...movingPeer, accuracy_m: 50.01 }],
    }).features.length,
    0,
  );
  assert.deepEqual(
    peerMapFeatures([77, 28], {
      ...visible,
      vehicles: [visible.vehicles[0], movingPeer],
    }).features.map((point) => point.properties?.label),
    ['0 km/h', '36 km/h'],
  );
  assert.equal(
    peerMapFeatures([77, 28], { ...visible, awareness_status: 'poor_gps' })
      .features.length,
    0,
  );
  assert.throws(() =>
    parseSnapshot({
      ...snapshot,
      connected_vehicle_count: 1,
      vehicles: [
        {
          ...peer,
          hazards: [{ ...peer.hazards[0], time_to_closest_approach_s: -1 }],
        },
      ],
    }),
  );
});
