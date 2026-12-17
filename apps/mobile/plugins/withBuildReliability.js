const {
  withDangerousMod,
  withProjectBuildGradle,
} = require('expo/config-plugins');
const fs = require('node:fs/promises');
const path = require('node:path');
module.exports = (config) => {
  config = withProjectBuildGradle(config, (config) => {
    const marker = '// FogRadar local native compiler limits';
    const limits = `
${marker}
if (System.getenv('FOGRADAR_LOCAL_RELEASE') == '1') {
    subprojects { nativeProject ->
        ['com.android.application', 'com.android.library'].each { pluginId ->
            nativeProject.plugins.withId(pluginId) {
                nativeProject.extensions.getByName('android').defaultConfig.externalNativeBuild.cmake.arguments.addAll([
                    '-DCMAKE_JOB_POOLS=fogradar_compile=2;fogradar_link=1',
                    '-DCMAKE_JOB_POOL_COMPILE=fogradar_compile',
                    '-DCMAKE_JOB_POOL_LINK=fogradar_link'
                ])
            }
        }
    }
}
`;
    // React's root plugin evaluates :app immediately. Register hooks before it.
    const rootPlugin = 'apply plugin: "com.facebook.react.rootproject"';
    const contents = config.modResults.contents.replace(limits, '');
    if (contents.includes(marker))
      throw new Error(
        'Regenerate Android cleanly to update native build limits.',
      );
    if (!contents.includes(rootPlugin))
      throw new Error(
        'Unsupported Android template: React root plugin missing.',
      );
    config.modResults.contents = contents.replace(
      rootPlugin,
      limits + rootPlugin,
    );
    return config;
  });
  return withDangerousMod(config, [
    'android',
    async (config) => {
      const wrapper = path.join(
        config.modRequest.platformProjectRoot,
        'gradle/wrapper/gradle-wrapper.properties',
      );
      const contents = await fs.readFile(wrapper, 'utf8');
      await fs.writeFile(
        wrapper,
        contents.replace(/^networkTimeout=.*$/m, 'networkTimeout=300000'),
      );
      return config;
    },
  ]);
};
