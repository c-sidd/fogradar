import { APP_VERSION } from '../config/app';
import { ScrollView, Switch, Text, TextInput, View } from 'react-native';
import { Action } from '../components/Action';
import type { SessionState } from '../stores/session';
import { Setup, VehicleType } from '../types/protocol';
import { colors, ui } from '../theme';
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
    <ScrollView
      contentContainerStyle={ui.content}
      keyboardShouldPersistTaps="handled"
    >
      <Text style={ui.subtitle}>COOPERATIVE ROAD AWARENESS</Text>
      <Text style={ui.title}>FogRadar</Text>
      <Text style={ui.text}>See beyond the fog.</Text>
      <Text style={ui.muted}>
        Android test build {APP_VERSION} · foreground GPS only
      </Text>
      <View style={ui.card}>
        <Text style={ui.label}>Set up while parked</Text>
        <Text style={ui.muted}>
          Only participating devices are visible. An empty radar does not mean
          an empty road. This experimental prototype is not a certified
          collision-avoidance system or a substitute for safe driving.
        </Text>
      </View>
      <Text style={ui.label}>Backend address</Text>
      <TextInput
        accessibilityLabel="Backend address"
        style={ui.input}
        value={setup.baseUrl}
        editable={!busy}
        onChangeText={(baseUrl) => onChange({ ...setup, baseUrl })}
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType="url"
        placeholder="https://your-backend.example"
        placeholderTextColor={colors.muted}
      />
      <Text style={ui.label}>Your vehicle</Text>
      <View style={ui.row}>
        {(['car', 'motorcycle', 'truck', 'bus', 'other'] as VehicleType[]).map(
          (vehicleType) => (
            <Action
              key={vehicleType}
              label={vehicleType}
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
        <Text style={ui.muted}>
          Simulation sessions see only simulation participants. Your own GPS is
          still real; this switch does not generate synthetic vehicles.
        </Text>
      </View>
      <Text style={ui.muted}>
        Starting requests foreground location access and shares GPS, speed,
        heading and accuracy with the backend. Tokens stay in memory. Tracking
        stops when you end the session or leave the app. Keep the app open;
        background tracking is not supported. The street view loads map tiles
        for your area from OpenFreeMap. Switch to Radar only to stop loading
        tiles.
      </Text>
      {message && (
        <Text accessibilityRole="alert" style={ui.error}>
          {message}
        </Text>
      )}
      <Action label={startLabel} selected disabled={busy} onPress={onStart} />
    </ScrollView>
  );
}
