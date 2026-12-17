const { withAppBuildGradle } = require('expo/config-plugins');
module.exports = (config) =>
  withAppBuildGradle(config, (config) => {
    const marker = '// FogRadar local release signing';
    if (!config.modResults.contents.includes(marker)) {
      config.modResults.contents += `
${marker}
if (System.getenv('FOGRADAR_LOCAL_RELEASE') == '1') {
    def required = ['FOGRADAR_KEYSTORE_FILE', 'FOGRADAR_KEYSTORE_PASSWORD', 'FOGRADAR_KEY_ALIAS', 'FOGRADAR_KEY_PASSWORD']
    required.each { name ->
        if (!System.getenv(name)) throw new GradleException("Missing local signing configuration: " + name)
    }
    android.signingConfigs.create('fogradarRelease') {
        storeFile file(System.getenv('FOGRADAR_KEYSTORE_FILE'))
        storePassword System.getenv('FOGRADAR_KEYSTORE_PASSWORD')
        keyAlias System.getenv('FOGRADAR_KEY_ALIAS')
        keyPassword System.getenv('FOGRADAR_KEY_PASSWORD')
    }
    android.buildTypes.release.signingConfig = android.signingConfigs.fogradarRelease
}
`;
    }
    return config;
  });
