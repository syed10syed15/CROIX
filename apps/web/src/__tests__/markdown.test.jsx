// @vitest-environment jsdom
import React,{act} from 'react';
import {createRoot} from 'react-dom/client';
import {it,expect,vi} from 'vitest';
import {MarkdownRenderer} from '../components/chat/MarkdownRenderer';
globalThis.IS_REACT_ACT_ENVIRONMENT=true;
it('highlights code, copies the original text and does not execute model HTML',async()=>{
 const div=document.createElement('div');document.body.append(div);const root=createRoot(div);
 const writeText=vi.fn().mockResolvedValue(undefined);
 Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText}});
 try{
  await act(async()=>root.render(<MarkdownRenderer text={'```javascript\nconst value = 42;\n```\n<script>window.injected = true</script>\n![external](https://example.org/pixel.png)'}/>));
  expect(div.querySelector('.hljs-keyword')).toBeTruthy();expect(div.querySelector('script')).toBeNull();expect(div.querySelector('img')).toBeNull();
  await act(async()=>div.querySelector('button').click());expect(writeText).toHaveBeenCalledWith('const value = 42;\n');
 }finally{await act(async()=>root.unmount());div.remove()}
});
