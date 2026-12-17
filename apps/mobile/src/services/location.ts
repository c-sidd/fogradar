import * as Location from 'expo-location';
import { Fix } from '../types/protocol';
export interface LocationPort {
  permission(): Promise<void>;
  watch(
    onFix: (fix: Fix) => void,
    onError: (message: string) => void,
  ): Promise<() => void>;
}
export const gps: LocationPort = {
  async permission() {
    const permission = await Location.requestForegroundPermissionsAsync();
    if (permission.status !== 'granted')
      throw new Error(
        'Location permission is required. Enable it in Android settings, then try again.',
      );
    if (!(await Location.hasServicesEnabledAsync()))
      throw new Error('Turn on Android location services, then try again.');
  },
  async watch(onFix, onError) {
    const subscription = await Location.watchPositionAsync(
      {
        accuracy: Location.Accuracy.High,
        timeInterval: 1000,
        distanceInterval: 0,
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
