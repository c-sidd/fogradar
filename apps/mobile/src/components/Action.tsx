import { Pressable, Text } from 'react-native';
import { colors } from '../theme';
export function Action({
  label,
  onPress,
  selected = false,
  disabled = false,
}: {
  label: string;
  onPress: () => void;
  selected?: boolean;
  disabled?: boolean;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected, disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => ({
        minHeight: 48,
        justifyContent: 'center',
        paddingHorizontal: 17,
        paddingVertical: 12,
        borderRadius: 12,
        borderWidth: 1,
        borderColor: selected ? colors.cyan : colors.line,
        backgroundColor: selected ? '#174653' : colors.panel,
        opacity: disabled ? 0.45 : pressed ? 0.7 : 1,
      })}
    >
      <Text
        style={{
          color: selected ? colors.cyan : colors.text,
          fontSize: 16,
          fontWeight: '700',
        }}
      >
        {label}
      </Text>
    </Pressable>
  );
}
