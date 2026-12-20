import { useCallback, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import {
  SafeAreaView,
  useSafeAreaInsets,
} from 'react-native-safe-area-context';
import { Action } from '../components/Action';
import { HazardNotice } from '../components/HazardNotice';
import { StreetRadar } from '../components/StreetRadar';
import { colors, ui } from '../theme';
import type { SessionState } from '../stores/session';
import type { Radius } from '../types/protocol';
import { hasStreetAccuracy } from '../utils/roadMap';

interface Props {
  state: SessionState;
  radius: Radius;
  heading: number | null;
  speedLabel: string;
  status: string;
  onRadarOnly: () => void;
  onEnd: () => void;
}

export function StreetSessionScreen({
  state,
  radius,
  heading,
  speedLabel,
  status,
  onRadarOnly,
  onEnd,
}: Props) {
  const [closeUp, setCloseUp] = useState(false);
  const [mapReady, setMapReady] = useState(false);
  const markMapReady = useCallback(() => setMapReady(true), []);
  const insets = useSafeAreaInsets();
  const gpsFresh = hasStreetAccuracy(state.fix);
  const available =
    gpsFresh && state.snapshot?.awareness_status === 'available';
  const hazards = available
    ? state.snapshot?.vehicles.flatMap((peer) =>
        peer.stale || peer.uncertain ? [] : peer.hazards,
      )
    : undefined;
  const hazard =
    hazards?.find((item) => item.severity === 'potential_hazard') ??
    hazards?.[0];
  const accuracy = state.fix?.accuracy;
  const displayStatus =
    state.fix && !gpsFresh
      ? 'Improving GPS · position uncertain'
      : !state.fix && state.mapCenter
        ? 'GPS paused · last known position'
        : status;

  return (
    <View style={ui.screen}>
      <StreetRadar
        center={state.mapCenter}
        snapshotFix={state.snapshotFix}
        snapshot={state.snapshot}
        heading={heading}
        radius={radius}
        gpsFresh={gpsFresh}
        closeUp={closeUp}
        onReady={markMapReady}
      />
      <View
        pointerEvents="none"
        style={[styles.systemBar, { height: insets.top }]}
      />
      <SafeAreaView style={styles.overlay} pointerEvents="box-none">
        <View style={styles.top} pointerEvents="box-none">
          <View style={styles.row} pointerEvents="box-none">
            <View style={styles.card}>
              <Text style={styles.range}>
                ↑ N · {radius === 1000 ? '1 km' : '500 m'}
              </Text>
            </View>
            <Action label="Radar only" onPress={onRadarOnly} />
          </View>
          <View style={[styles.card, styles.status]}>
            <Text
              accessibilityRole="alert"
              style={[
                ui.text,
                { color: available ? colors.green : colors.amber },
              ]}
            >
              {displayStatus}
            </Text>
            {accuracy != null && Number.isFinite(accuracy) && accuracy >= 0 && (
              <Text style={styles.creditText}>
                GPS accuracy ±{Math.round(accuracy)} m
              </Text>
            )}
            {!gpsFresh && (
              <Text style={styles.creditText}>
                Awareness paused. Stay outdoors with a clear view of the sky.
                Keep this app open.
              </Text>
            )}
            {hazard && <HazardNotice hazard={hazard} />}
          </View>
        </View>
        <View style={styles.bottom} pointerEvents="box-none">
          {mapReady && (
            <View style={styles.row} pointerEvents="box-none">
              <View style={styles.credits}>
                <Text style={styles.creditText}>
                  OpenFreeMap · © OpenMapTiles · © OpenStreetMap
                </Text>
              </View>
              <Action
                label={closeUp ? 'Fit range' : 'Zoom in'}
                onPress={() => setCloseUp((previous) => !previous)}
              />
            </View>
          )}
          <View style={[styles.row, styles.card]}>
            <View>
              <Text style={styles.speed}>{speedLabel} km/h</Text>
              <Text style={styles.creditText}>Your GPS speed</Text>
            </View>
            <Action label="End session" onPress={onEnd} />
          </View>
        </View>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: { ...StyleSheet.absoluteFill, justifyContent: 'space-between' },
  systemBar: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    backgroundColor: colors.background,
  },
  top: { padding: 12, gap: 8 },
  bottom: { padding: 12, gap: 8 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  card: {
    backgroundColor: colors.background,
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  status: { alignSelf: 'flex-start', maxWidth: '100%' },
  range: { color: colors.cyan, fontSize: 14, fontWeight: '700' },
  speed: { color: colors.text, fontSize: 22, fontWeight: '800' },
  credits: {
    flexShrink: 1,
    backgroundColor: colors.background,
    borderRadius: 8,
    paddingHorizontal: 7,
    paddingVertical: 4,
  },
  creditText: { color: colors.muted, fontSize: 11 },
});
