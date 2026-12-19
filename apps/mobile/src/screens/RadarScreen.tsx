import { HazardNotice } from '../components/HazardNotice';
import { useKeepAwake } from 'expo-keep-awake';
import { useState } from 'react';
import { Platform, ScrollView, Text, View } from 'react-native';
import { Action } from '../components/Action';
import { StreetRadar } from '../components/StreetRadar';
import { SessionState } from '../stores/session';
import { Setup } from '../types/protocol';
import { colors, ui } from '../theme';
const statusText = {
  awaiting_location: 'Waiting for GPS',
  available: 'Live participating devices',
  stale_location: 'Your GPS is stale',
  poor_gps: 'Your GPS accuracy is low',
};
export function RadarScreen({
  state,
  setup,
  onEnd,
}: {
  state: SessionState;
  setup: Setup;
  onEnd: () => void;
}) {
  useKeepAwake();
  const [showStreets, setShowStreets] = useState(true);
  const streetsAvailable =
    Platform.OS === 'android' && setup.environment === 'live';
  const snapshot = state.snapshot;
  const available = snapshot?.awareness_status === 'available';
  const heading = state.fix?.heading;
  const speed = state.fix?.speed;
  return (
    <ScrollView contentContainerStyle={ui.content}>
      <Text style={ui.subtitle}>
        {setup.environment === 'simulation'
          ? 'SIMULATION SESSION'
          : 'LIVE SESSION'}{' '}
        · NORTH UP
      </Text>
      <View
        style={[
          ui.row,
          { justifyContent: 'space-between', alignItems: 'center' },
        ]}
      >
        <Text style={ui.title}>FogRadar</Text>
        {streetsAvailable && (
          <Action
            label={showStreets ? 'Radar only' : 'Show streets'}
            onPress={() => setShowStreets(!showStreets)}
          />
        )}
      </View>
      <View style={ui.card}>
        <Text
          accessibilityRole="alert"
          style={[ui.label, { color: available ? colors.green : colors.amber }]}
        >
          {state.message ??
            (snapshot
              ? statusText[snapshot.awareness_status]
              : 'Waiting for live updates')}
        </Text>
        <Text style={ui.muted}>
          Only participating devices. No obstacle detection or lane positioning.
        </Text>
      </View>
      <StreetRadar
        enabled={streetsAvailable && showStreets}
        fix={state.fix}
        snapshotFix={state.snapshotFix}
        snapshot={snapshot}
        radius={setup.radius}
        heading={
          typeof heading === 'number' &&
          Number.isFinite(heading) &&
          heading >= 0 &&
          heading < 360
            ? heading
            : null
        }
      />
      <View style={ui.row}>
        <View style={[ui.card, { flex: 1 }]}>
          <Text style={ui.title}>
            {typeof speed === 'number' && Number.isFinite(speed) && speed >= 0
              ? Math.round(speed * 3.6)
              : '—'}
          </Text>
          <Text style={ui.muted}>km/h · GPS</Text>
        </View>
        <View style={[ui.card, { flex: 1 }]}>
          <Text style={ui.title}>
            {available ? snapshot.vehicles.length : '—'}
          </Text>
          <Text style={ui.muted}>nearby participants</Text>
        </View>
      </View>
      <Text style={ui.muted}>
        GPS uncertainty:{' '}
        {state.fix?.accuracy != null
          ? `±${Math.round(state.fix.accuracy)} m`
          : 'unknown'}{' '}
        · GPS fix{' '}
        {state.fix
          ? new Date(state.fix.timestamp).toLocaleTimeString()
          : 'unavailable'}
      </Text>
      <Text style={ui.muted}>
        Radar update{' '}
        {state.lastSnapshotAt !== null && snapshot
          ? new Date(state.lastSnapshotAt).toLocaleTimeString()
          : 'unavailable'}
      </Text>
      {available && snapshot.vehicles.length === 0 && (
        <Text style={ui.text}>
          No nearby connected participants. Other vehicles may be present.
        </Text>
      )}
      {available &&
        snapshot.vehicles.map((peer, index) => (
          <View key={peer.id} style={ui.card}>
            {!peer.stale &&
              !peer.uncertain &&
              peer.hazards.map((hazard) => (
                <HazardNotice key={hazard.kind} hazard={hazard} />
              ))}
            <Text style={ui.label}>
              {index + 1}. {peer.vehicle_type} · {Math.round(peer.distance_m)} m
            </Text>
            <Text style={ui.muted}>
              {Math.round(peer.speed_mps * 3.6)} km/h ·{' '}
              {(peer.age_ms / 1000).toFixed(1)} s old · ±
              {Math.round(peer.accuracy_m)} m
            </Text>
            <Text style={peer.stale || peer.uncertain ? ui.error : ui.muted}>
              {peer.stale
                ? 'Stale position — uncertain'
                : peer.uncertain
                  ? 'Poor GPS — uncertain position'
                  : peer.hazards.length
                    ? 'Potential hazard · shared telemetry'
                    : 'Shared telemetry · no warning is not a safety guarantee'}
            </Text>
          </View>
        ))}
      <Text style={ui.muted}>
        Keep the app open. Leaving the app ends location sharing. Configure or
        restart only while parked.
      </Text>
      <Action label="End session" onPress={onEnd} />
    </ScrollView>
  );
}
