const { withAndroidManifest } = require('expo/config-plugins');
module.exports = (config) =>
  withAndroidManifest(config, (config) => {
    for (const app of config.modResults.manifest.application ?? []) {
      app.$['android:usesCleartextTraffic'] =
        process.env.FOGRADAR_ALLOW_HTTP === '1' ? 'true' : 'false';
    }
    return config;
  });
