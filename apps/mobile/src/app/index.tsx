import { DEFAULT_API_URL } from '../config/app';
import { RadarScreen } from '../screens/RadarScreen';
import { Action } from '../components/Action';
import { useSession } from '../hooks/useSession';
import { useState } from 'react';
import { View } from 'react-native';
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
      <View style={ui.screen}>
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
          <SafeAreaView style={ui.screen}>
            <SetupScreen
              setup={setup}
              onChange={setSetup}
              onStart={() => {
                void controller.start(setup, __DEV__);
              }}
              phase={state.phase}
              message={state.message}
            />
            {state.phase !== 'idle' && (
              <Action
                label="Cancel"
                onPress={() => {
                  void controller.stop();
                }}
              />
            )}
          </SafeAreaView>
        )}
      </View>
    </SafeAreaProvider>
  );
}
