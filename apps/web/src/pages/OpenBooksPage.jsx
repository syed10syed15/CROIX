import React,{useState} from 'react';
import {BookOpen,ExternalLink,Search} from 'lucide-react';
import {api} from '../lib/api';

export default function OpenBooksPage(){
  const [q,setQ]=useState('');const [busy,setBusy]=useState(false);const [data,setData]=useState(null);const [error,setError]=useState('');
  async function run(e){e?.preventDefault();if(!q.trim())return;setBusy(true);setError('');try{setData(await api(`/open-books/search?q=${encodeURIComponent(q.trim())}`))}catch(err){setError(err.message)}finally{setBusy(false)}}
  return <section className="dashboard-page page-enter"><header className="page-heading"><span className="eyebrow">OPEN EDUCATIONAL LIBRARY</span><h1>Find lawful free books and open learning material.</h1><p>Croix searches public/open catalogs and links you to the publisher or library page. Availability and copyright status can vary by country.</p></header>
    <form onSubmit={run} className="open-books-search"><Search size={17}/><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search public-domain and open-access books"/><button className="primary-button" disabled={busy}>{busy?'Searching…':'Search'}</button></form>{error&&<div className="composer-alert">{error}</div>}
    {data&&<div className="open-books-sections"><section><h2>Open Library discovery</h2><div className="open-book-grid">{(data.open_library||[]).map((b,i)=><article className="surface-card open-book-card" key={b.key||i}><BookOpen size={18}/><div><b>{b.title}</b><small>{(b.authors||[]).join(', ')||'Unknown author'}{b.year?` · ${b.year}`:''}</small><p>{b.public_scan_borrowable?'Borrow/read availability may exist on Open Library.':'Catalog record; availability depends on the work.'}</p></div>{b.url&&<a href={b.url} target="_blank" rel="noreferrer"><ExternalLink size={14}/>Open</a>}</article>)}</div></section>
      <section><h2>Directory of Open Access Books</h2><div className="open-book-grid">{(data.doab||[]).map((b,i)=><article className="surface-card open-book-card" key={b.handle||i}><BookOpen size={18}/><div><b>{b.title}</b><small>{b.publisher||'Open-access book'}</small><p>Open-access metadata from DOAB.</p></div>{b.url&&<a href={b.url} target="_blank" rel="noreferrer"><ExternalLink size={14}/>Open</a>}</article>)}</div></section>
      <section className="surface-card open-provider-links"><h2>Project Gutenberg</h2><p>Use Project Gutenberg's official search catalog for public-domain eBooks. Croix links to the official search page rather than scraping their main site.</p><a href={data.gutenberg_search_url} target="_blank" rel="noreferrer"><ExternalLink size={14}/>Search Project Gutenberg for “{q}”</a></section>
      <section className="surface-card open-provider-links"><h2>OpenStax</h2><p>Browse free, peer-reviewed, openly licensed textbooks from OpenStax. Book pages provide the formats that OpenStax makes available, including free online/PDF access for supported titles.</p><a href={data.openstax_url||'https://openstax.org/subjects'} target="_blank" rel="noreferrer"><ExternalLink size={14}/>Browse OpenStax subjects</a></section>
    </div>}
  </section>
}
