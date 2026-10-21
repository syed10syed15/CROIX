from pathlib import Path
import json, sys, compileall
ROOT=Path(__file__).resolve().parents[1]
checks=[]
def check(name, ok, detail=''):
    checks.append({'check':name,'ok':bool(ok),'detail':detail})
    print(('PASS' if ok else 'FAIL'), name, detail)
check('backend_python_compile', compileall.compile_dir(ROOT/'apps/api/app', quiet=1))
for rel in ['apps/web/src/lib/mobileLocalAI.js','apps/web/src/lib/deviceMemory.js','mobile/native-plugin/CroixLocalAIPlugin.kt','mobile/install-local-ai-plugin.mjs','.github/workflows/build-android-apk.yml','docs/GOOGLE_OAUTH_SETUP.md']:
    check(rel, (ROOT/rel).exists())
check('manifest_web', (ROOT/'apps/web/public/manifest.webmanifest').exists())
check('service_worker', (ROOT/'apps/web/public/sw.js').exists())
print(json.dumps({'all_passed':all(x['ok'] for x in checks),'checks':checks},indent=2))
sys.exit(0 if all(x['ok'] for x in checks) else 1)
