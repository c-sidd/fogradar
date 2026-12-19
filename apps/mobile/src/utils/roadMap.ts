import type { FeatureCollection, LineString, Point } from 'geojson';
import type { Fix, Snapshot } from '../types/protocol';
import { peerMarkerColor } from './radar';

export type MapCoordinate = [longitude: number, latitude: number];
const EARTH_RADIUS_M = 6_371_008.8;
const MERCATOR_RADIUS_M = 6_378_137;
const MAX_MAP_LATITUDE = 85.05112878;
const STREET_ACCURACY_LIMIT_M = 25;
const DEGREES = 180 / Math.PI;

export function hasStreetAccuracy(fix: Fix | null) {
  return (
    fix?.accuracy != null &&
    fix.accuracy >= 0 &&
    fix.accuracy <= STREET_ACCURACY_LIMIT_M
  );
}

export function mapCoordinate(fix: Fix | null): MapCoordinate | null {
  if (
    !fix ||
    !Number.isFinite(fix.latitude) ||
    !Number.isFinite(fix.longitude) ||
    Math.abs(fix.latitude) > MAX_MAP_LATITUDE ||
    Math.abs(fix.longitude) > 180
  )
    return null;
  return [fix.longitude, fix.latitude];
}

export function offsetLocation(
  [longitude, latitude]: MapCoordinate,
  distanceM: number,
  bearingDeg: number,
): MapCoordinate {
  const origin = latitude / DEGREES;
  const bearing = bearingDeg / DEGREES;
  const distance = distanceM / EARTH_RADIUS_M;
  const destination = Math.asin(
    Math.sin(origin) * Math.cos(distance) +
      Math.cos(origin) * Math.sin(distance) * Math.cos(bearing),
  );
  const delta = Math.atan2(
    Math.sin(bearing) * Math.sin(distance) * Math.cos(origin),
    Math.cos(distance) - Math.sin(origin) * Math.sin(destination),
  );
  return [
    ((longitude + delta * DEGREES + 540) % 360) - 180,
    destination * DEGREES,
  ];
}

export function roadMapZoom(
  latitude: number,
  spanPixels: number,
  radiusM: number,
) {
  const metresPerPixel = (radiusM * 2) / Math.max(100, spanPixels - 46);
  const equatorMetresPerPixel = (2 * Math.PI * MERCATOR_RADIUS_M) / 512;
  return Math.min(
    18,
    Math.log2(
      (equatorMetresPerPixel * Math.cos(latitude / DEGREES)) / metresPerPixel,
    ),
  );
}

export function discoveryRing(
  center: MapCoordinate,
  radiusM: number,
): FeatureCollection<LineString> {
  const coordinates = Array.from({ length: 65 }, (_, index) => {
    const [longitude, latitude] = offsetLocation(
      center,
      radiusM,
      (index * 360) / 64,
    );
    // Keep the ring in the world copy closest to the camera across ±180°.
    const nearCenter =
      center[0] + (((longitude - center[0] + 540) % 360) - 180);
    return [
      nearCenter,
      Math.max(-MAX_MAP_LATITUDE, Math.min(MAX_MAP_LATITUDE, latitude)),
    ];
  });
  return {
    type: 'FeatureCollection',
    features: [
      {
        type: 'Feature',
        properties: {},
        geometry: { type: 'LineString', coordinates },
      },
    ],
  };
}

export function peerMapFeatures(
  observer: MapCoordinate | null,
  snapshot: Snapshot | null,
): FeatureCollection<Point> {
  const collection: FeatureCollection<Point> = {
    type: 'FeatureCollection',
    features: [],
  };
  if (!observer || snapshot?.awareness_status !== 'available')
    return collection;

  collection.features = snapshot.vehicles
    .filter(
      (peer) =>
        !peer.stale &&
        !peer.uncertain &&
        peer.accuracy_m <= STREET_ACCURACY_LIMIT_M,
    )
    .map((peer) => ({
      type: 'Feature',
      // Keep the snapshot's reference point while the camera follows newer GPS.
      geometry: {
        type: 'Point',
        coordinates: offsetLocation(
          observer,
          peer.distance_m,
          peer.bearing_deg,
        ),
      },
      properties: {
        label: `${Math.round(peer.speed_mps * 3.6)} km/h`,
        color: peerMarkerColor(peer),
      },
    }));
  return collection;
}
