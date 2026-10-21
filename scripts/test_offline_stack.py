#!/usr/bin/env python3
"""Run against YOUR running API and Ollama. Makes only requests to explicit local endpoints."""
import argparse,json,sys,uuid
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from urllib.parse import urlparse

def request(url,body=None,token=None,timeout=240):
 data=json.dumps(body).encode() if body is not None else None
 headers={'Content-Type':'application/json','X-Croix-Offline':'only'}
 if token:headers['Authorization']='Bearer '+token
 with urlopen(Request(url,data=data,headers=headers),timeout=timeout) as r:return json.load(r)

def main():
 p=argparse.ArgumentParser();p.add_argument('--api',default='http://127.0.0.1:8000');p.add_argument('--ollama',default='http://127.0.0.1:11434');p.add_argument('--model',default='qwen2.5:7b');p.add_argument('--token',help='Access token when demo access is disabled');a=p.parse_args()
 for url in (a.api,a.ollama):
  if urlparse(url).hostname not in {'127.0.0.1','localhost','::1'}:p.error('This acceptance test permits loopback endpoints only')
 try:
  tags=request(a.ollama+'/api/tags');installed=[m.get('name') for m in tags.get('models',[])];print('Installed:',', '.join(installed))
  if a.model not in installed:raise RuntimeError(f'Exact model tag missing. Run: ollama pull {a.model}')
  health=request(a.api+'/health');print('API:',health)
  status=request(a.api+'/api/v1/system/offline-status',token=a.token);print('Local capability status:',json.dumps(status))
  body={'model':a.model,'messages':[{'role':'user','content':'Reply with one short sentence explaining a Fourier transform.'}],'stream':False,'options':{'num_predict':100}}
  direct=request(a.ollama+'/api/chat',body);assert direct.get('message',{}).get('content');print('Direct Ollama chat: PASS')
  payload={'message':'Explain a Fourier transform in one short paragraph.','mode':'curious','offline_mode':'only','request_id':str(uuid.uuid4())}
  reply=request(a.api+'/api/v1/chat',payload,a.token);assert reply.get('reply');print('CROIX:',reply['reply']);print('Route:',json.dumps(reply.get('delivery') or reply.get('engine_metadata',{}).get('delivery',{})))
  replay=request(a.api+'/api/v1/chat',payload,a.token);assert replay['conversation_id']==reply['conversation_id'] and replay['reply']==reply['reply'];print('Retry deduplication: PASS')
  print('PASS. For the offline acceptance run, disconnect Wi-Fi first. The regression suite separately asserts that cloud clients are not called in Only mode.')
 except (HTTPError,URLError,AssertionError,RuntimeError) as e:
  print('FAIL:',e,file=sys.stderr);return 1
 return 0
if __name__=='__main__':raise SystemExit(main())
