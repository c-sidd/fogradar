import { Text, View } from 'react-native';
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
    baseUrl: process.env.EXPO_PUBLIC_API_URL ?? 'http://10.0.2.2:8000',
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
          <View style={ui.content}>
            <Text style={ui.title}>Session connected</Text>
            <Text style={ui.text}>{state.message ?? 'GPS sharing active'}</Text>
            <Action
              label="End session"
              onPress={() => {
                void controller.stop();
              }}
            />
          </View>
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
