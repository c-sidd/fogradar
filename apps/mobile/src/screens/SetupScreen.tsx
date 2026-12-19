import { ScrollView, Switch, Text, View } from 'react-native';
import { Action } from '../components/Action';
import type { SessionState } from '../stores/session';
import { Setup, VehicleType } from '../types/protocol';
import { ui } from '../theme';
export function SetupScreen({
  setup,
  onChange,
  onStart,
  phase,
  message,
}: {
  setup: Setup;
  onChange: (setup: Setup) => void;
  onStart: () => void;
  phase: Exclude<SessionState['phase'], 'active'>;
  message: string | null;
}) {
  const busy = phase !== 'idle';
  const startLabel = {
    idle: 'Start session',
    'checking-permission': 'Checking location access…',
    starting: 'Connecting…',
  }[phase];
  return (
    <ScrollView contentContainerStyle={ui.content}>
      <Text style={ui.title}>FogRadar</Text>
      <Text style={ui.text}>See nearby participants on a live map.</Text>
      <Text style={ui.label}>Your vehicle</Text>
      <View style={ui.row}>
        {(['car', 'motorcycle', 'truck', 'bus', 'other'] as VehicleType[]).map(
          (vehicleType) => (
            <Action
              key={vehicleType}
              label={vehicleType[0].toUpperCase() + vehicleType.slice(1)}
              selected={setup.vehicleType === vehicleType}
              disabled={busy}
              onPress={() => onChange({ ...setup, vehicleType })}
            />
          ),
        )}
      </View>
      <Text style={ui.label}>Discovery range</Text>
      <View style={ui.row}>
        {([500, 1000] as const).map((radius) => (
          <Action
            key={radius}
            label={radius === 500 ? '500 m' : '1 km'}
            selected={setup.radius === radius}
            disabled={busy}
            onPress={() => onChange({ ...setup, radius })}
          />
        ))}
      </View>
      {__DEV__ && (
        <View style={ui.card}>
          <Text style={ui.label}>Isolated simulation session</Text>
          <Switch
            accessibilityLabel="Isolated simulation session"
            value={setup.environment === 'simulation'}
            disabled={busy}
            onValueChange={(value) =>
              onChange({ ...setup, environment: value ? 'simulation' : 'live' })
            }
          />
        </View>
      )}
      {message && (
        <Text accessibilityRole="alert" style={ui.error}>
          {message}
        </Text>
      )}
      <Action label={startLabel} selected disabled={busy} onPress={onStart} />
      <Text style={ui.muted}>
        Start while parked. FogRadar shares your location and movement while the
        app is open and loads street tiles for your area. An empty map only
        means no participating devices were found. Use your own judgment on the
        road.
      </Text>
    </ScrollView>
  );
}
