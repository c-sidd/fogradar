import {
  Camera,
  GeoJSONSource,
  Layer,
  Map,
} from '@maplibre/maplibre-react-native';
import type { CameraRef } from '@maplibre/maplibre-react-native';
import { useEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Polygon } from 'react-native-svg';
import type { StreetRadarProps } from './StreetRadar';
import { Radar } from './Radar';
import { colors, ui } from '../theme';
import {
  discoveryRing,
  hasStreetAccuracy,
  mapCoordinate,
  peerMapFeatures,
  roadMapZoom,
  type MapCoordinate,
} from '../utils/roadMap';

const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty';

export function StreetRadar(props: StreetRadarProps) {
  const { center } = props;
  if (!center) return <RadarPlaceholder snapshot={null} heading={null} />;
  return <StreetMap {...props} center={center} />;
}

function RadarPlaceholder({
  snapshot,
  heading,
  message,
}: Pick<StreetRadarProps, 'snapshot' | 'heading'> & { message?: string }) {
  return (
    <View pointerEvents="none" style={styles.loading}>
      <Radar snapshot={snapshot} heading={heading} />
      {message && (
        <Text style={[ui.muted, styles.placeholderText]}>{message}</Text>
      )}
    </View>
  );
}

function StreetMap({
  center,
  snapshotFix,
  snapshot,
  heading,
  radius,
  gpsFresh,
  closeUp,
  onReady,
}: StreetRadarProps & { center: MapCoordinate }) {
  const cameraRef = useRef<CameraRef>(null);
  const [span, setSpan] = useState(350);
  const [mapStatus, setMapStatus] = useState<'loading' | 'ready' | 'failed'>(
    'loading',
  );
  const [longitude, latitude] = center;
  const overviewZoom = roadMapZoom(latitude, span, radius);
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
    () =>
      peerMapFeatures(
        gpsFresh && hasStreetAccuracy(snapshotFix)
          ? mapCoordinate(snapshotFix)
          : null,
        snapshot,
      ),
    [gpsFresh, snapshotFix, snapshot],
  );

  useEffect(() => {
    if (mapStatus !== 'ready') return;
    cameraRef.current?.jumpTo({ center: [longitude, latitude], zoom });
  }, [latitude, longitude, mapStatus, zoom]);

  useEffect(() => {
    if (mapStatus === 'ready') onReady();
  }, [mapStatus, onReady]);

  useEffect(() => {
    if (mapStatus !== 'loading') return;
    const timer = setTimeout(() => setMapStatus('failed'), 15000);
    return () => clearTimeout(timer);
  }, [mapStatus]);

  if (mapStatus === 'failed') {
    return (
      <RadarPlaceholder
        snapshot={gpsFresh ? snapshot : null}
        heading={heading}
        message="Street map unavailable. Showing radar."
      />
    );
  }

  return (
    <View
      style={styles.frame}
      onLayout={({ nativeEvent: { layout } }) =>
        setSpan(Math.min(layout.width, layout.height))
      }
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
        onDidFinishRenderingMapFully={() =>
          setMapStatus((status) => (status === 'loading' ? 'ready' : status))
        }
        onDidFailLoadingMap={() =>
          setMapStatus((status) => (status === 'loading' ? 'failed' : status))
        }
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
              'circle-radius': 7,
              'circle-color': ['get', 'color'],
              'circle-stroke-color': colors.background,
              'circle-stroke-width': 2,
            }}
          />
          <Layer
            id="fogradar-peer-labels"
            type="symbol"
            layout={{
              'text-field': ['get', 'label'],
              'text-size': 13,
              'text-font': ['Noto Sans Regular'],
              'text-anchor': 'left',
              'text-offset': [1.45, 0],
              'text-allow-overlap': true,
              'text-ignore-placement': true,
            }}
            paint={{
              'text-color': colors.background,
              'text-halo-color': '#FFFFFF',
              'text-halo-width': 2.2,
            }}
          />
        </GeoJSONSource>
      </Map>
      {mapStatus === 'ready' ? (
        <>
          <View pointerEvents="none" style={styles.center}>
            <Svg width={34} height={34} viewBox="0 0 46 46">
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
                <Circle
                  cx={23}
                  cy={23}
                  r={8}
                  fill={gpsFresh ? colors.cyan : colors.grey}
                />
              ) : (
                <Polygon
                  points="23,9 33,33 23,28 13,33"
                  fill={gpsFresh ? colors.cyan : colors.grey}
                  transform={`rotate(${heading} 23 23)`}
                />
              )}
            </Svg>
          </View>
        </>
      ) : (
        <RadarPlaceholder
          snapshot={gpsFresh ? snapshot : null}
          heading={heading}
          message="Loading street map…"
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: {
    ...StyleSheet.absoluteFill,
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
  placeholderText: { textAlign: 'center' },
});
