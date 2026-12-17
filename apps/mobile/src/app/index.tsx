import { DEFAULT_API_URL } from '../config/app';
import { RadarScreen } from '../screens/RadarScreen';
import { Action } from '../components/Action';
import { useSession } from '../hooks/useSession';
import { useState } from 'react';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { SetupScreen } from '../screens/SetupScreen';
import { Setup } from '../types/protocol';
import { ui } from '../theme';
export default function App() {
  const [setup, setSetup] = useState<Setup>({
    baseUrl: DEFAULT_API_URL,
    vehicleType: 'car',
    radius: 500,
    environment: 'live',
  });
  const { state, controller } = useSession();
  return (
    <SafeAreaProvider>
      <SafeAreaView style={ui.screen}>
        <StatusBar style="light" />
        {state.phase === 'active' ? (
          <RadarScreen
            state={state}
            setup={setup}
            onEnd={() => {
              void controller.stop('Session ended. Location sharing stopped.');
            }}
          />
        ) : (
          <>
            <SetupScreen
              setup={setup}
              onChange={setSetup}
              onStart={() => {
                void controller.start(setup, __DEV__);
              }}
              busy={state.phase === 'starting'}
              message={state.message}
            />
            {state.phase === 'starting' && (
              <Action
                label="Cancel connection"
                onPress={() => {
                  void controller.stop();
                }}
              />
            )}
          </>
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}
