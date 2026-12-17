const { withDangerousMod } = require('expo/config-plugins');
const fs = require('node:fs/promises');
const path = require('node:path');
module.exports = (config) =>
  withDangerousMod(config, [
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
