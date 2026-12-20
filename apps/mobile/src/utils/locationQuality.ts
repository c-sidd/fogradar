import type { Fix } from '../types/protocol';

// Matches the backend's default max_accuracy_m. This is an uncertainty
// threshold for awareness, not a promise of road or lane precision.
export const AWARENESS_ACCURACY_M = 50;
const MAP_PREVIEW_ACCURACY_M = 1000;

function withinAccuracy(fix: Fix | null, limit: number) {
  return (
    fix?.accuracy != null &&
    Number.isFinite(fix.accuracy) &&
    fix.accuracy >= 0 &&
    fix.accuracy <= limit
  );
}

export const hasStreetAccuracy = (fix: Fix | null) =>
  withinAccuracy(fix, AWARENESS_ACCURACY_M);

// A first approximate fix may load the basemap, but cannot enable peers.
export const hasMapPreviewAccuracy = (fix: Fix | null) =>
  withinAccuracy(fix, MAP_PREVIEW_ACCURACY_M);
