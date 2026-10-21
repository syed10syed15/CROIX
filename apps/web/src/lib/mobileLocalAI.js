export function nativeLocalAI(){
  return globalThis?.Capacitor?.Plugins?.CroixLocalAI || null;
}
export function hasNativeLocalAI(){return !!nativeLocalAI()}
export async function nativeLocalStatus(){
  const plugin=nativeLocalAI();
  if(!plugin)return {available:false,modelReady:false,reason:'Native CroixLocalAI plugin is not installed.'};
  try{return {available:true,...await plugin.status()}}catch(error){return {available:true,modelReady:false,reason:error?.message||String(error)}}
}
export async function configureNativeModel({modelPath='',model='auto'}={}){
  const plugin=nativeLocalAI();
  if(!plugin)throw new Error('Native on-device AI plugin is not installed in this mobile build.');
  return plugin.configure({modelPath,model});
}
export async function generateNativeLocal({prompt,system='',context='',model='auto'}={}){
  const plugin=nativeLocalAI();
  if(!plugin) throw new Error('Native on-device AI plugin is not installed in this mobile build.');
  const result=await plugin.generate({prompt,system,context,model});
  const text=String(result?.text||'').trim();
  if(!text) throw new Error('The on-device model returned an empty response.');
  return {...result,text};
}
function fileToBase64(file){
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onerror=()=>reject(reader.error||new Error('Could not read the file.'));
    reader.onload=()=>{const raw=String(reader.result||'');resolve(raw.includes(',')?raw.split(',',2)[1]:raw)};
    reader.readAsDataURL(file);
  });
}
export async function analyzeNativeFile({file,prompt='',model='auto'}={}){
  const plugin=nativeLocalAI();
  if(!plugin)throw new Error('Native on-device AI plugin is not installed in this mobile build.');
  if(!file)throw new Error('A file is required.');
  const base64=await fileToBase64(file);
  const result=await plugin.analyze({base64,mimeType:file.type||'application/octet-stream',prompt,model,name:file.name||'upload'});
  const text=String(result?.text||'').trim();
  if(!text)throw new Error('The on-device multimodal model returned an empty response.');
  return {...result,text};
}

export async function downloadNativeModel({url,filename='',token='',sha256='',model='auto'}={}){
  const plugin=nativeLocalAI();
  if(!plugin)throw new Error('Native on-device AI plugin is not installed in this mobile build.');
  if(!url)throw new Error('A model download URL is required.');
  return plugin.downloadModel({url,filename,token,sha256,model});
}

export async function cancelNativeGeneration(){return nativeLocalAI()?.cancel()}
export async function nativeModelOperation(operation,args={}){
  const plugin=nativeLocalAI();if(!plugin)throw new Error('On-device runtime is unavailable');
  if(!['load','unload','deleteModel','cancelDownload','configure'].includes(operation))throw new Error('Unknown operation');
  return plugin[operation](args);
}
