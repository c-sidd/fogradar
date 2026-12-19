import {
  Camera,
  GeoJSONSource,
  Layer,
  Map,
} from '@maplibre/maplibre-react-native';
import type { CameraRef } from '@maplibre/maplibre-react-native';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Polygon } from 'react-native-svg';
import type { StreetRadarProps } from './StreetRadar';
import { Radar } from './Radar';
import { colors, ui } from '../theme';
import {
  discoveryRing,
  mapCoordinate,
  peerMapFeatures,
  roadMapZoom,
  type MapCoordinate,
} from '../utils/roadMap';

const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty';
const FRAME_HEIGHT = 415;

export function StreetRadar(props: StreetRadarProps) {
  const center = mapCoordinate(props.fix);
  if (!props.enabled || !center) {
    return <Radar snapshot={props.snapshot} heading={props.heading} />;
  }
  return <StreetMap {...props} center={center} />;
}

function StreetMap({
  center,
  snapshotFix,
  snapshot,
  heading,
  radius,
}: StreetRadarProps & { center: MapCoordinate }) {
  const cameraRef = useRef<CameraRef>(null);
  const [width, setWidth] = useState(350);
  const [closeUp, setCloseUp] = useState(false);
  const [mapStatus, setMapStatus] = useState<'loading' | 'ready' | 'failed'>(
    'loading',
  );
  const [longitude, latitude] = center;
  const overviewZoom = roadMapZoom(
    latitude,
    Math.min(width, FRAME_HEIGHT),
    radius,
  );
  const zoom = closeUp ? Math.min(19, overviewZoom + 1.7) : overviewZoom;
  const [initialViewState] = useState(() => ({
    center,
    zoom,
    bearing: 0,
    pitch: 0,
  }));
  const ring = useMemo(
    () => discoveryRing([longitude, latitude], radius),
    [longitude, latitude, radius],
  );
  const peerPoints = useMemo(
    () => peerMapFeatures(mapCoordinate(snapshotFix), snapshot),
    [snapshotFix, snapshot],
  );

  useEffect(() => {
    if (mapStatus !== 'ready') return;
    cameraRef.current?.jumpTo({ center: [longitude, latitude], zoom });
  }, [latitude, longitude, mapStatus, zoom]);

  useEffect(() => {
    if (mapStatus !== 'loading') return;
    const timer = setTimeout(() => setMapStatus('failed'), 15000);
    return () => clearTimeout(timer);
  }, [mapStatus]);

  if (mapStatus === 'failed') {
    return (
      <View>
        <Text style={ui.muted}>Street map unavailable. Showing radar.</Text>
        <Radar snapshot={snapshot} heading={heading} />
      </View>
    );
  }

  return (
    <View
      style={styles.frame}
      onLayout={(event) => setWidth(event.nativeEvent.layout.width)}
    >
      <Map
        accessibilityLabel="North-up street map centered on your phone"
        pointerEvents="none"
        style={StyleSheet.absoluteFill}
        mapStyle={MAP_STYLE}
        androidView="texture"
        dragPan={false}
        touchZoom={false}
        touchRotate={false}
        touchPitch={false}
        logo={false}
        attribution={false}
        compass={false}
        onDidFinishRenderingMapFully={() => setMapStatus('ready')}
        onDidFailLoadingMap={() => setMapStatus('failed')}
      >
        <Camera ref={cameraRef} initialViewState={initialViewState} />
        <GeoJSONSource id="fogradar-range" data={ring}>
          <Layer
            id="fogradar-range-outline"
            type="line"
            paint={{
              'line-color': '#123b58',
              'line-width': 4,
              'line-opacity': 0.75,
            }}
          />
          <Layer
            id="fogradar-range-edge"
            type="line"
            paint={{
              'line-color': colors.cyan,
              'line-dasharray': [2, 1],
              'line-width': 2,
            }}
          />
        </GeoJSONSource>
        <GeoJSONSource id="fogradar-participants" data={peerPoints}>
          <Layer
            id="fogradar-peer-pins"
            type="circle"
            paint={{
              'circle-radius': 11,
              'circle-color': ['get', 'color'],
              'circle-opacity': ['get', 'opacity'],
              'circle-stroke-color': colors.background,
              'circle-stroke-width': 2,
            }}
          />
          <Layer
            id="fogradar-peer-labels"
            type="symbol"
            layout={{
              'text-field': ['get', 'label'],
              'text-size': 12,
              'text-font': ['Noto Sans Regular'],
              'text-allow-overlap': true,
              'text-ignore-placement': true,
            }}
            paint={{ 'text-color': colors.background }}
          />
        </GeoJSONSource>
      </Map>
      {mapStatus === 'ready' ? (
        <>
          <View pointerEvents="none" style={styles.center}>
            <Svg width={46} height={46} viewBox="0 0 46 46">
              <Circle
                cx={23}
                cy={23}
                r={20}
                fill={colors.background}
                fillOpacity={0.88}
                stroke="#FFFFFF"
                strokeWidth={2}
              />
              {heading === null ? (
                <Circle cx={23} cy={23} r={7} fill={colors.cyan} />
              ) : (
                <Polygon
                  points="23,9 33,33 23,28 13,33"
                  fill={colors.cyan}
                  transform={`rotate(${heading} 23 23)`}
                />
              )}
            </Svg>
          </View>
          <View pointerEvents="none" style={styles.north}>
            <Text style={styles.mapText}>
              ↑ N · {radius === 1000 ? '1 km' : '500 m'}
            </Text>
          </View>
          <Pressable
            accessibilityRole="button"
            style={styles.zoomButton}
            onPress={() => setCloseUp((previous) => !previous)}
          >
            <Text style={styles.zoomText}>
              {closeUp ? 'Fit range' : 'Zoom in'}
            </Text>
          </Pressable>
          <View pointerEvents="none" style={styles.attribution}>
            <Text style={styles.mapText}>
              OpenFreeMap · © OpenMapTiles · © OpenStreetMap
            </Text>
          </View>
        </>
      ) : (
        <View pointerEvents="none" style={styles.loading}>
          <Radar snapshot={snapshot} heading={heading} />
          <Text style={ui.muted}>Loading street map…</Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: {
    height: FRAME_HEIGHT,
    overflow: 'hidden',
    borderRadius: 18,
    backgroundColor: colors.panel,
  },
  center: {
    ...StyleSheet.absoluteFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  loading: {
    ...StyleSheet.absoluteFill,
    backgroundColor: colors.background,
    justifyContent: 'center',
    alignItems: 'stretch',
  },
  north: {
    position: 'absolute',
    top: 10,
    left: 10,
    paddingHorizontal: 9,
    paddingVertical: 5,
    borderRadius: 8,
    backgroundColor: colors.background,
  },
  attribution: {
    position: 'absolute',
    bottom: 8,
    left: 8,
    paddingHorizontal: 6,
    paddingVertical: 3,
    borderRadius: 5,
    backgroundColor: colors.background,
  },
  zoomButton: {
    position: 'absolute',
    top: 10,
    right: 10,
    minHeight: 44,
    justifyContent: 'center',
    paddingHorizontal: 12,
    borderRadius: 8,
    backgroundColor: colors.background,
  },
  zoomText: { color: colors.text, fontSize: 13, fontWeight: '700' },
  mapText: { color: colors.text, fontSize: 11, fontWeight: '600' },
});
