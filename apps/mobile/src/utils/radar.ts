import type { Peer } from '../types/protocol';
import { colors } from '../themePalette';

export function peerMarkerColor(
  peer: Pick<Peer, 'stale' | 'uncertain' | 'risk_level'>,
) {
  if (peer.stale || peer.uncertain) return colors.grey;
  if (peer.risk_level === 'potential_hazard') return colors.danger;
  if (peer.risk_level === 'caution') return colors.amber;
  return colors.green;
}

export function radarPoint(
  distance: number,
  bearing: number,
  range: number,
  radius: number,
) {
  const r = Math.min(1, Math.max(0, distance / range)) * radius;
  const angle = (bearing * Math.PI) / 180;
  return { x: radius + r * Math.sin(angle), y: radius - r * Math.cos(angle) };
}
