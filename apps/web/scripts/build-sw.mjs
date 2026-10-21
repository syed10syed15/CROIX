import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const root=path.resolve('dist');
const all=[];
function walk(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,e.name);if(e.isDirectory())walk(p);else all.push('/'+path.relative(root,p).replaceAll('\\','/'))}}
walk(root);
const files=all.filter(x=>x!=='/sw.js');
const digest=crypto.createHash('sha256').update(files.map(f=>fs.readFileSync(path.join(root,f))).map(b=>crypto.createHash('sha256').update(b).digest('hex')).join('')).digest('hex').slice(0,12);
let template=fs.readFileSync('public/sw.js','utf8').replace('__BUILD__',digest).replace('/*__PRECACHE__*/ []',JSON.stringify(files));
fs.writeFileSync(path.join(root,'sw.js'),template);
