import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const android = path.join(here, 'android');
if (!fs.existsSync(android)) throw new Error('mobile/android does not exist. Run npx cap add android first.');

const pkgDir = path.join(android, 'app', 'src', 'main', 'java', 'ai', 'croix', 'learning');
fs.mkdirSync(pkgDir, {recursive: true});
fs.copyFileSync(path.join(here, 'native-plugin', 'CroixLocalAIPlugin.kt'), path.join(pkgDir, 'CroixLocalAIPlugin.kt'));

const mainActivity = path.join(pkgDir, 'MainActivity.java');
if (fs.existsSync(mainActivity)) {
  let activity = fs.readFileSync(mainActivity, 'utf8');
  if (!activity.includes('registerPlugin(CroixLocalAIPlugin.class)')) {
    if (!activity.includes('import android.os.Bundle;')) {
      activity = activity.replace('package ai.croix.learning;', `package ai.croix.learning;\n\nimport android.os.Bundle;`);
    }
    activity = activity.replace(
      'public class MainActivity extends BridgeActivity {}',
      `public class MainActivity extends BridgeActivity {\n    @Override\n    public void onCreate(Bundle savedInstanceState) {\n        registerPlugin(CroixLocalAIPlugin.class);\n        super.onCreate(savedInstanceState);\n    }\n}`,
    );
    fs.writeFileSync(mainActivity, activity);
  }
}

const rootGradle = path.join(android, 'build.gradle');
if (fs.existsSync(rootGradle)) {
  let root = fs.readFileSync(rootGradle, 'utf8');
  if (!root.includes('kotlin-gradle-plugin')) {
    root = root.replace(
      /dependencies\s*\{/,
      `dependencies {\n        classpath 'org.jetbrains.kotlin:kotlin-gradle-plugin:2.1.20'`,
    );
  }
  fs.writeFileSync(rootGradle, root);
}

const appGradle = path.join(android, 'app', 'build.gradle');
let gradle = fs.readFileSync(appGradle, 'utf8');
if (!gradle.includes("apply plugin: 'kotlin-android'")) {
  gradle = gradle.replace("apply plugin: 'com.android.application'", "apply plugin: 'com.android.application'\napply plugin: 'kotlin-android'");
}
if (!gradle.includes('litertlm-android')) {
  gradle = gradle.replace(
    /dependencies\s*\{/,
    `dependencies {\n    implementation("com.google.ai.edge.litertlm:litertlm-android:0.17.1")\n    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")`,
  );
}
fs.writeFileSync(appGradle, gradle);

const manifest = path.join(android, 'app', 'src', 'main', 'AndroidManifest.xml');
let xml = fs.readFileSync(manifest, 'utf8');
if (!xml.includes('libOpenCL.so')) {
  xml = xml.replace(
    /(<application[^>]*>)/,
    `$1\n        <uses-native-library android:name="libvndksupport.so" android:required="false"/>\n        <uses-native-library android:name="libOpenCL.so" android:required="false"/>`,
  );
}
fs.writeFileSync(manifest, xml);

console.log('Installed CroixLocalAI plugin source, Kotlin support, LiteRT-LM dependency, and Android GPU library declarations.');
