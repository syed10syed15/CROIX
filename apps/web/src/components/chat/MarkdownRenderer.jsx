import React,{useState} from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import rehypeHighlight from 'rehype-highlight';
import 'katex/dist/katex.min.css';

function codeText(value){return Array.isArray(value)?value.map(codeText).join(''):React.isValidElement(value)?codeText(value.props.children):String(value??'')}
function Pre({children}){
  const [copied,setCopied]=useState(false);
  const code=codeText(children);
  const language=(children?.props?.className||'').match(/language-([\w+-]+)/)?.[1]||'text';
  async function copy(){try{await navigator.clipboard.writeText(code);setCopied(true);setTimeout(()=>setCopied(false),1500)}catch{setCopied(false)}}
  return <div className="code-block"><div className="code-head"><span>{language}</span><button onClick={copy}>{copied?'Copied':'Copy code'}</button></div><pre>{children}</pre></div>;
}
const components={pre:Pre,table:({children})=><div className="table-scroll"><table>{children}</table></div>,a:({href,children})=><a href={href} target="_blank" rel="noopener noreferrer">{children}</a>,img:({src,alt})=><a href={src} target="_blank" rel="noopener noreferrer">{alt||'Open referenced image'}</a>};
export function MarkdownRenderer({text=''}){
  // Raw HTML and model-authored remote images are never executed/fetched.
  const value=String(text).replace(/\\\[([\s\S]*?)\\\]/g,(_,m)=>'\n$$\n'+m+'\n$$\n').replace(/\\\(([\s\S]*?)\\\)/g,(_,m)=>'$'+m+'$');
  return <div className="markdown-body"><ReactMarkdown remarkPlugins={[remarkGfm,remarkMath]} rehypePlugins={[[rehypeKatex,{strict:false,trust:false}],[rehypeHighlight,{detect:false}]]} components={components}>{value}</ReactMarkdown></div>;
}
