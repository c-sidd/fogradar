import type { Fix, Radius, Snapshot } from '../types/protocol';
import type { MapCoordinate } from '../utils/roadMap';
import { Radar } from './Radar';

export interface StreetRadarProps {
  center: MapCoordinate | null;
  snapshotFix: Fix | null;
  snapshot: Snapshot | null;
  heading: number | null;
  radius: Radius;
  gpsFresh: boolean;
  closeUp: boolean;
  onReady: () => void;
}

export function StreetRadar({ snapshot, heading }: StreetRadarProps) {
  return <Radar snapshot={snapshot} heading={heading} />;
}
