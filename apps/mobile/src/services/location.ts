import * as Location from 'expo-location';
import { Fix } from '../types/protocol';
export interface LocationPort {
  permission(): Promise<'already-granted' | 'newly-granted'>;
  watch(
    onFix: (fix: Fix) => void,
    onError: (message: string) => void,
  ): Promise<() => void>;
}
export const gps: LocationPort = {
  async permission() {
    const current = await Location.getForegroundPermissionsAsync();
    const permission =
      current.granted || !current.canAskAgain
        ? current
        : await Location.requestForegroundPermissionsAsync();
    if (permission.status !== 'granted')
      throw new Error(
        'Location permission is required. Enable it in Android settings, then try again.',
      );
    if (permission.android?.accuracy === 'coarse')
      throw new Error(
        'Turn on Use precise location in Android Settings → Apps → FogRadar → Permissions → Location.',
      );
    if (!(await Location.hasServicesEnabledAsync()))
      throw new Error('Turn on Android location services, then try again.');
    return current.granted ? 'already-granted' : 'newly-granted';
  },
  async watch(onFix, onError) {
    const subscription = await Location.watchPositionAsync(
      {
        accuracy: Location.Accuracy.BestForNavigation,
        timeInterval: 1000,
        distanceInterval: 0,
        // Android's GPS settings activity would interrupt an active session.
        mayShowUserSettingsDialog: false,
      },
      (value) => {
        onFix({
          timestamp: value.timestamp,
          latitude: value.coords.latitude,
          longitude: value.coords.longitude,
          accuracy: value.coords.accuracy,
          speed: value.coords.speed,
          heading: value.coords.heading,
        });
      },
      () =>
        onError('GPS is unavailable. Check location services and permissions.'),
    );
    return () => subscription.remove();
  },
};
