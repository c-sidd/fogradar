import { View, Text } from 'react-native';
import Svg, { Circle, Line, Polygon, Text as SvgText } from 'react-native-svg';
import { Snapshot } from '../types/protocol';
import { colors, ui } from '../theme';
import { radarPoint } from '../utils/radar';
export function Radar({
  snapshot,
  heading,
}: {
  snapshot: Snapshot | null;
  heading: number | null;
}) {
  const peers =
    snapshot?.awareness_status === 'available' ? snapshot.vehicles : [];
  const range = snapshot?.radius_m ?? 500;
  return (
    <View
      accessibilityLabel={`North-up radar. ${peers.length} nearby participating devices. Positions are approximate.`}
      style={{ alignItems: 'center' }}
    >
      <Svg width="100%" height={320} viewBox="-24 -24 348 348">
        <Circle
          cx={150}
          cy={150}
          r={150}
          fill={colors.panel}
          stroke={colors.line}
        />
        {[50, 100].map((r) => (
          <Circle
            key={r}
            cx={150}
            cy={150}
            r={r}
            fill="none"
            stroke={colors.line}
          />
        ))}
        <Line x1={0} y1={150} x2={300} y2={150} stroke={colors.line} />
        <Line x1={150} y1={0} x2={150} y2={300} stroke={colors.line} />
        <SvgText
          x={150}
          y={-9}
          fill={colors.cyan}
          textAnchor="middle"
          fontSize={14}
        >
          N
        </SvgText>
        <SvgText x={320} y={155} fill={colors.muted} textAnchor="middle">
          E
        </SvgText>
        <SvgText x={150} y={322} fill={colors.muted} textAnchor="middle">
          S
        </SvgText>
        <SvgText x={-15} y={155} fill={colors.muted} textAnchor="middle">
          W
        </SvgText>
        {peers.map((peer, index) => {
          const p = radarPoint(peer.distance_m, peer.bearing_deg, range, 150);
          const uncertain = peer.stale || peer.uncertain;
          return (
            <ViewMarker
              key={peer.id}
              x={p.x}
              y={p.y}
              index={index + 1}
              uncertain={uncertain}
              heading={peer.heading_deg}
              risk={peer.risk_level}
            />
          );
        })}
        {heading !== null && heading >= 0 ? (
          <Polygon
            points="150,138 142,158 150,154 158,158"
            fill={colors.cyan}
            transform={`rotate(${heading} 150 150)`}
          />
        ) : (
          <Circle cx={150} cy={150} r={7} fill={colors.cyan} />
        )}
      </Svg>
      <Text style={ui.muted}>
        North up · {range === 1000 ? '1 km' : '500 m'} · approximate positions
      </Text>
    </View>
  );
}
function ViewMarker({
  x,
  y,
  index,
  uncertain,
  heading,
  risk,
}: {
  x: number;
  y: number;
  index: number;
  uncertain: boolean;
  heading: number | null;
  risk: string;
}) {
  const color = uncertain
    ? colors.grey
    : risk === 'potential_hazard'
      ? colors.danger
      : risk === 'caution'
        ? colors.amber
        : colors.green;
  return (
    <>
      <Circle
        cx={x}
        cy={y}
        r={uncertain ? 9 : 7}
        fill={uncertain ? colors.panel : color}
        stroke={color}
        strokeWidth={2}
        strokeDasharray={uncertain ? '3,2' : undefined}
      />
      {risk === 'potential_hazard' && !uncertain && (
        <Polygon
          points={`${x},${y - 13} ${x - 12},${y + 10} ${x + 12},${y + 10}`}
          fill="none"
          stroke={color}
          strokeWidth={2}
        />
      )}
      {heading !== null && (
        <Line
          x1={x}
          y1={y}
          x2={x + 16 * Math.sin((heading * Math.PI) / 180)}
          y2={y - 16 * Math.cos((heading * Math.PI) / 180)}
          stroke={color}
          strokeWidth={2}
        />
      )}
      <SvgText x={x + 10} y={y - 10} fill={color} fontSize={13}>
        {index}
      </SvgText>
    </>
  );
}
