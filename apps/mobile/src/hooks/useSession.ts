import { useEffect, useState, useSyncExternalStore } from 'react';
import { AppState, BackHandler } from 'react-native';
import { gps } from '../services/location';
import { SessionApi } from '../services/api';
import { openSocket } from '../services/socket';
import { SessionController } from '../stores/session';
export function useSession() {
  const [controller] = useState(
    () => new SessionController(new SessionApi(), gps, openSocket),
  );
  const state = useSyncExternalStore(
    controller.subscribe,
    controller.getSnapshot,
    controller.getSnapshot,
  );
  useEffect(() => {
    const appState = AppState.addEventListener('change', (status) => {
      if (status !== 'active' && controller.state.phase !== 'idle')
        void controller.stop(
          'Session ended when the app left the foreground. Restart while parked.',
        );
    });
    const back = BackHandler.addEventListener('hardwareBackPress', () => {
      if (controller.state.phase === 'idle') return false;
      void controller.stop('Session ended. Location sharing stopped.');
      return true;
    });
    return () => {
      appState.remove();
      back.remove();
      void controller.stop();
    };
  }, [controller]);
  return { state, controller };
}
