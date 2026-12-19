// Uses the exact mobile API/socket/controller with two synthetic GPS providers.
import assert from 'node:assert/strict';
import { setTimeout as pause } from 'node:timers/promises';
import { SessionApi } from '../src/services/api';
import { openSocket } from '../src/services/socket';
import { SessionController } from '../src/stores/session';
import type { Setup } from '../src/types/protocol';
async function run() {
  const baseUrl = process.env.FOGRADAR_SMOKE_URL ?? 'http://127.0.0.1:8000';
  const setup: Setup = {
    baseUrl,
    vehicleType: 'car',
    radius: 500,
    environment: 'simulation',
  };
  const speeds = [0, 10];
  const controllers = [28.6692, 28.6702].map(
    (latitude, index) =>
      new SessionController(
        new SessionApi(),
        {
          permission: async () => 'already-granted',
          watch: async (onFix) => {
            const started = Date.now();
            const emit = () => {
              const timestamp = Date.now();
              onFix({
                timestamp,
                latitude:
                  latitude +
                  (speeds[index] * (timestamp - started)) / 111_195_000,
                longitude: 77.4538,
                accuracy: 5,
                speed: speeds[index],
                heading: null,
              });
            };
            emit();
            const timer = setInterval(emit, 1000);
            return () => clearInterval(timer);
          },
        },
        openSocket,
      ),
  );
  try {
    const origin = new URL(baseUrl);
    const loopbackHttp =
      origin.protocol === 'http:' &&
      ['localhost', '127.0.0.1', '[::1]'].includes(origin.hostname);
    for (const controller of controllers)
      await controller.start(setup, loopbackHttp);
    const deadline = Date.now() + 6000;
    while (!controllers.every((c) => c.state.snapshot?.vehicles.length === 1)) {
      if (controllers.some((c) => c.state.phase === 'idle'))
        throw new Error(controllers.map((c) => c.state.message).join('; '));
      if (Date.now() > deadline) throw new Error('Mobile discovery timeout');
      await pause(100);
    }
    for (const [index, c] of controllers.entries()) {
      const snapshot = c.state.snapshot!;
      assert.equal(snapshot.environment, 'simulation');
      assert.ok(
        snapshot.vehicles[0].distance_m > 100 &&
          snapshot.vehicles[0].distance_m < 190,
      );
      assert.equal(snapshot.vehicles[0].speed_mps, speeds[1 - index]);
      assert.equal(snapshot.vehicles[0].stale, false);
      if (process.env.FOGRADAR_REQUIRE_OBSERVER_SEQUENCE === '1') {
        assert.ok(snapshot.observer_sequence);
        assert.ok(c.state.snapshotFix, 'snapshot must match a sent GPS fix');
      }
    }
    console.log(
      'PASS: mobile networking discovered two synthetic participants and received both peer speeds (0 and 36 km/h).',
    );
  } finally {
    for (const c of controllers) await c.stop();
  }
}
run().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
