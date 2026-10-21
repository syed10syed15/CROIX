import fs from 'node:fs';
import {spawnSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
const win=process.platform==='win32';
function run(cmd,args,cwd=root){const r=spawnSync(cmd,args,{cwd,stdio:'inherit',shell:win});if(r.status!==0)process.exit(r.status||1)}
if(!fs.existsSync(path.join(root,'../apps/web/dist/index.html')))run(win?'npm.cmd':'npm',['run','build'],path.join(root,'../apps/web'));
if(!fs.existsSync(path.join(root,'android')))run(win?'npx.cmd':'npx',['cap','add','android']);
run(win?'npx.cmd':'npx',['cap','sync','android']);run(process.execPath,['install-local-ai-plugin.mjs']);
if(!process.argv.includes('--prepare-only'))run(win?'gradlew.bat':'bash',win?['assembleDebug']:['gradlew','assembleDebug'],path.join(root,'android'));
