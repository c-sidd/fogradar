import { StyleSheet } from 'react-native';
export const colors = {
  background: '#08131F',
  panel: '#132433',
  line: '#294456',
  text: '#F0F7FC',
  muted: '#A9BFCE',
  cyan: '#5CE1EF',
  green: '#69E5B1',
  amber: '#FFCF75',
  danger: '#FF9295',
  grey: '#9CA9B5',
};
export const ui = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: { padding: 22, gap: 18, paddingBottom: 40 },
  title: { color: colors.text, fontSize: 34, fontWeight: '800' },
  subtitle: { color: colors.cyan, fontSize: 16, letterSpacing: 1 },
  text: { color: colors.text, fontSize: 16, lineHeight: 24 },
  muted: { color: colors.muted, fontSize: 14, lineHeight: 21 },
  label: { color: colors.text, fontSize: 17, fontWeight: '700' },
  card: {
    backgroundColor: colors.panel,
    padding: 18,
    borderRadius: 18,
    gap: 10,
  },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  input: {
    color: colors.text,
    borderColor: colors.line,
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    fontSize: 16,
  },
  error: { color: colors.amber, fontSize: 16, lineHeight: 24 },
});
