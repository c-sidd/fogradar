import type { Fix, Radius, Snapshot } from '../types/protocol';
import { Radar } from './Radar';

export interface StreetRadarProps {
  fix: Fix | null;
  snapshotFix: Fix | null;
  snapshot: Snapshot | null;
  heading: number | null;
  radius: Radius;
  enabled: boolean;
}

export function StreetRadar({ snapshot, heading }: StreetRadarProps) {
  return <Radar snapshot={snapshot} heading={heading} />;
}
