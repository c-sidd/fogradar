import { Credentials, Fix, Setup, Snapshot } from '../types/protocol';
import { LocationPort } from '../services/location';
import { OpenSocket, SocketPort } from '../services/socket';
import { normalizeUrl, parseSnapshot, toTelemetry } from '../services/protocol';
import { hasMapPreviewAccuracy } from '../utils/locationQuality';
import {
  hasStreetAccuracy,
  mapCoordinate,
  type MapCoordinate,
} from '../utils/roadMap';

const LIVE_UPDATE_WINDOW_MS = 3000;
const SNAPSHOT_FIX_WINDOW = 12;

export interface SessionState {
  phase: 'idle' | 'checking-permission' | 'starting' | 'active';
  snapshot: Snapshot | null;
  snapshotFix: Fix | null;
  fix: Fix | null;
  mapCenter: MapCoordinate | null;
  message: string | null;
  lastSnapshotAt: number | null;
}
export interface ApiPort {
  create(setup: Setup): Promise<Credentials>;
  end(baseUrl: string, credentials: Credentials): Promise<void>;
}
const initial = (): SessionState => ({
  phase: 'idle',
  snapshot: null,
  snapshotFix: null,
  fix: null,
  mapCenter: null,
  message: null,
  lastSnapshotAt: null,
});
export class SessionController {
  state = initial();
  private listeners = new Set<() => void>();
  private generation = 0;
  private socket?: SocketPort;
  private unwatch?: () => void;
  private timer?: ReturnType<typeof setInterval>;
  private abort?: AbortController;
  private credentials?: Credentials;
  private setup?: Setup;
  private sequence = 0;
  private lastSent = 0;
  private lastFixTime = 0;
  private lastObservedFixTime = -Infinity;
  private sentFixes = new Map<number, Fix>();
  private foreground = true;
  constructor(
    private api: ApiPort,
    private location: LocationPort,
    private open: OpenSocket,
    private now = Date.now,
  ) {}
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  getSnapshot = () => this.state;
  private update(values: Partial<SessionState>) {
    if (
      Object.entries(values).every(
        ([key, value]) => this.state[key as keyof SessionState] === value,
      )
    )
      return;
    this.state = { ...this.state, ...values };
    this.listeners.forEach((fn) => fn());
  }
  setForeground(foreground: boolean) {
    this.foreground = foreground;
    if (
      !foreground &&
      (this.state.phase === 'starting' || this.state.phase === 'active')
    ) {
      void this.stop(
        'Session ended when the app left the foreground. Restart while parked.',
      );
    }
  }
  async start(input: Setup, allowHttp = false) {
    if (this.state.phase !== 'idle' || !this.foreground) return;
    const generation = ++this.generation;
    this.update({ ...initial(), phase: 'checking-permission' });
    try {
      const setup = {
        ...input,
        baseUrl: normalizeUrl(input.baseUrl, allowHttp),
      };
      const permission = await this.location.permission();
      if (generation !== this.generation) return;
      // Wait for an explicit tap after Android's permission activity. It can
      // resolve while the app is paused, before React Native delivers resume.
      if (permission === 'newly-granted' || !this.foreground) {
        this.update({
          phase: 'idle',
          message:
            'Location access is ready. Tap Start session to open the radar.',
        });
        return;
      }
      this.setup = setup;
      this.update({ phase: 'starting' });
      const credentials = await this.api.create(setup);
      if (generation !== this.generation) {
        await this.api.end(setup.baseUrl, credentials).catch(() => {});
        return;
      }
      this.credentials = credentials;
      this.abort = new AbortController();
      const socket = await this.open(
        setup.baseUrl,
        credentials,
        (value) => {
          if (generation !== this.generation) return;
          try {
            const message = value as { type?: string; code?: string };
            if (message.type === 'vehicles.snapshot') {
              const snapshot = parseSnapshot(value);
              if (snapshot.environment !== setup.environment) throw new Error();
              this.update({
                snapshot,
                snapshotFix:
                  this.sentFixes.get(
                    snapshot.observer_sequence ?? this.sequence,
                  ) ?? null,
                lastSnapshotAt: this.now(),
              });
            } else if (message.type === 'error') {
              // Do not render arbitrary server payloads or location values.
              this.update({
                snapshot: null,
                message: 'Telemetry was rejected. Check GPS and device time.',
              });
            }
          } catch {
            void this.stop('Invalid backend data. Session ended.');
          }
        },
        () => {
          if (generation === this.generation)
            void this.stop(
              'Connection lost. Start a new session while parked.',
            );
        },
        this.abort.signal,
      );
      if (generation !== this.generation) {
        socket.close();
        return;
      }
      this.socket = socket;
      this.sequence = 0;
      this.lastSent = -Infinity;
      this.lastFixTime = -Infinity;
      this.lastObservedFixTime = -Infinity;
      this.update({
        phase: 'active',
        message: 'Waiting for a valid GPS fix and speed…',
      });
      this.timer = setInterval(() => this.tick(), 1000);
      const unwatch = await this.location.watch(
        (fix) => {
          if (generation !== this.generation) return;
          const now = this.now();
          const center = mapCoordinate(fix);
          // Reject cached, duplicate and out-of-order fixes even after expiry.
          // They must neither move the map nor reach the backend.
          if (
            !center ||
            !Number.isFinite(fix.timestamp) ||
            Math.abs(now - fix.timestamp) >= LIVE_UPDATE_WINDOW_MS ||
            fix.timestamp <= this.lastObservedFixTime
          )
            return;
          this.lastObservedFixTime = fix.timestamp;
          this.update({
            fix,
            mapCenter:
              hasStreetAccuracy(fix) ||
              (!this.state.mapCenter && hasMapPreviewAccuracy(fix))
                ? center
                : this.state.mapCenter,
          });
          if (now - this.lastSent < 950 || fix.timestamp <= this.lastFixTime)
            return;
          const telemetry = toTelemetry(
            fix,
            credentials.session_id,
            this.sequence + 1,
            now,
          );
          if (!telemetry) {
            this.update({
              snapshot: null,
              message:
                'GPS position or speed unavailable. Live awareness is uncertain.',
            });
            return;
          }
          try {
            socket.send(telemetry);
            this.sequence++;
            this.lastSent = now;
            this.lastFixTime = fix.timestamp;
            this.sentFixes.set(this.sequence, fix);
            this.sentFixes.delete(this.sequence - SNAPSHOT_FIX_WINDOW);
            this.update({ message: null });
          } catch {
            void this.stop(
              'Connection lost. Start a new session while parked.',
            );
          }
        },
        (message) => {
          if (generation === this.generation)
            this.update({ snapshot: null, message });
        },
      );
      if (generation !== this.generation) unwatch();
      else this.unwatch = unwatch;
    } catch (error) {
      if (generation === this.generation)
        await this.stop(
          error instanceof Error ? error.message : 'Unable to start a session.',
        );
    }
  }
  tick() {
    if (this.state.phase !== 'active') return;
    if (this.credentials && this.credentials.expires_at * 1000 <= this.now()) {
      void this.stop('Session expired. Start again while parked.');
      return;
    }
    if (
      this.state.lastSnapshotAt !== null &&
      this.now() - this.state.lastSnapshotAt >= LIVE_UPDATE_WINDOW_MS
    )
      this.update({ snapshot: null, message: 'Live updates are unavailable.' });
    // Expire live GPS without destroying the session's last map viewport.
    if (
      this.state.fix &&
      this.now() - this.state.fix.timestamp >= LIVE_UPDATE_WINDOW_MS
    )
      this.update({ fix: null });
    try {
      this.socket?.send({ type: 'heartbeat.ping' });
    } catch {
      void this.stop('Connection lost. Start again while parked.');
    }
  }
  async stop(message: string | null = null) {
    ++this.generation;
    clearInterval(this.timer);
    this.timer = undefined;
    this.unwatch?.();
    this.unwatch = undefined;
    this.socket?.close();
    this.socket = undefined;
    this.abort?.abort();
    this.abort = undefined;
    const credentials = this.credentials,
      setup = this.setup;
    this.credentials = undefined;
    this.setup = undefined;
    this.sentFixes.clear();
    this.update({ ...initial(), message });
    if (credentials && setup)
      await this.api.end(setup.baseUrl, credentials).catch(() => {
        // Cleanup failure must not restore an old session or retain its token.
      });
  }
}
