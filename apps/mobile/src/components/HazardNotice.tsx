import { Text } from 'react-native';
import { Hazard } from '../types/protocol';
import { colors, ui } from '../theme';
const labels = {
  stationary_vehicle: 'Potential stationary vehicle ahead',
  sudden_braking: 'Potential sudden braking ahead',
  potential_collision: 'Potential conflicting trajectory',
};
export function HazardNotice({ hazard }: { hazard: Hazard }) {
  return (
    <Text
      accessibilityRole="alert"
      style={[
        ui.text,
        {
          color:
            hazard.severity === 'potential_hazard'
              ? colors.danger
              : colors.amber,
        },
      ]}
    >
      {labels[hazard.kind]}
      {hazard.time_to_closest_approach_s != null
        ? ` · closest approach ~${hazard.time_to_closest_approach_s.toFixed(1)} s`
        : ''}
      . Prototype estimate.
    </Text>
  );
}
