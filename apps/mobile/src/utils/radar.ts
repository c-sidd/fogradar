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
