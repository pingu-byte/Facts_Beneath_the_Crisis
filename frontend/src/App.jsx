import { useEffect, useMemo, useRef, useState } from 'react';
import { COMMON, LIMITS, getAbout, preview, search, stem } from './api.js';
import Timeline, { longDay } from './Timeline.jsx';
import Project from './Project.jsx';
import Scene from './Scene.jsx';

const START = { event: 'CrisisFACTS-004', query: 'What areas are being evacuated?' };
const RATINGS = { 1: 'useful', 0.5: 'useful but repeated', 0.25: 'poor', 0.1: 'out of date' };
const TRY = ['What shelters are open?', 'What areas are without power?', 'What roads are blocked / closed?'];
const SOURCE_NAMES = { Twitter: 'Twitter', Reddit: 'Reddit', News: 'News', 'Extracted fact': 'Extracted facts' };
const number = (n) => n.toLocaleString('en-US');

function Highlighted({ text, query }) {
  const wanted = useMemo(
    () => new Set((query.toLowerCase().match(/[a-z0-9]+/g) || []).filter((w) => !COMMON.has(w)).map(stem)),
    [query],
  );
  return text.split(/([A-Za-z0-9]+)/).map((part, i) =>
    i % 2 && wanted.has(stem(part.toLowerCase())) ? <mark key={i}>{part}</mark> : part,
  );
}

function Result({ item, query, names, showEvent }) {
  const { source, day, event, rating } = item.document_metadata;
  return (
    <li className="result">
      <span className="rank" aria-label={`Rank ${item.rank}`}>{item.rank}</span>
      <div>
        <p className="text"><Highlighted text={item.content} query={query} /></p>
        <p className="meta">
          <b>{source}</b>
          {showEvent && <span>{names[event]}</span>}
          <span>{longDay(day)}</span>
          <span>Score {item.score.toFixed(2)}</span>
          {rating != null && <span>Assessors: {RATINGS[rating] ?? rating}</span>}
          <span className="id">{item.document_id}</span>
        </p>
      </div>
    </li>
  );
}

export default function App() {
  const [about, setAbout] = useState(null);
  const [event, setEvent] = useState(START.event);
  const [draft, setDraft] = useState(START.query);
  const [query, setQuery] = useState(START.query);
  const [sources, setSources] = useState([]);
  const [limit, setLimit] = useState(25);
  const [found, setFound] = useState(null);
  const [busy, setBusy] = useState(true);
  const [problem, setProblem] = useState('');
  const [day, setDay] = useState('');
  const latest = useRef(0);

  useEffect(() => {
    getAbout().then(setAbout, (error) => { setProblem(error.message); setBusy(false); });
  }, []);

  useEffect(() => {
    if (!about) return;
    const turn = ++latest.current;
    setBusy(true);
    setProblem('');
    setDay('');
    search({ query, limit, sources, events: event ? [event] : [] })
      .then((body) => turn === latest.current && setFound({ ...body, query }))
      .catch((error) => turn === latest.current && setProblem(error.message))
      .finally(() => turn === latest.current && setBusy(false));
  }, [about, query, limit, sources, event]);

  if (!about) return <p className="boot" role="status">{problem ? `The page couldn't load its data. ${problem}` : 'Loading Facts Beneath the Crisis…'}</p>;

  const names = Object.fromEntries(about.events.map((e) => [e.id, e.name]));
  const current = about.events.find((e) => e.id === event);
  const counts = {};
  for (const e of current ? [current] : about.events)
    for (const [s, n] of Object.entries(e.sources)) counts[s] = (counts[s] || 0) + n;

  const pickEvent = (id) => {
    const next = about.events.find((e) => e.id === id);
    setEvent(id);
    setSources([]);
    // An event's name is a search of its own, so swap it for the new event's name.
    if (next && Object.values(names).includes(query)) { setDraft(next.name); setQuery(next.name); }
  };
  const ask = (text) => {
    const clean = text.trim();
    if (!clean) return setProblem('Enter a question or a few words to search for.');
    setProblem('');
    setDraft(clean);
    setQuery(clean);
  };
  const toggle = (s) => setSources((old) => (old.includes(s) ? old.filter((x) => x !== s) : [...old, s]));
  const results = found?.results ?? [];
  const shown = day ? results.filter((r) => r.document_metadata.day === day) : results;

  return (
    <div className="page">
      <header className="hero">
        <Scene />
        <h1>Facts Beneath the Crisis</h1>
        <a className="down-to" href="#search" aria-label="Go to the search">
          <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 4v16M5 13l7 7 7-7" /></svg>
        </a>
      </header>

      <main>
        <section className="band ask" id="search" aria-label="Search">
          <nav aria-label="Sections">
            <a href="#how">How it works</a><a href="#data">The data</a><a href="#team">Team</a>
          </nav>
          <form role="search" onSubmit={(e) => { e.preventDefault(); ask(draft); }}>
            <label htmlFor="query">Ask what people knew{current ? ` during the ${current.name}`.replace('the Hurricane', 'Hurricane') : ''}</label>
            <input id="query" value={draft} maxLength={300} autoComplete="off" onChange={(e) => setDraft(e.target.value)} placeholder="Which roads are closed?" />
            <button type="submit" aria-label="Search">
              <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 12h16M13 5l7 7-7 7" /></svg>
            </button>
          </form>
          <div className="try">
            {TRY.filter((q) => q !== query).slice(0, 2).map((q) => <button key={q} type="button" onClick={() => ask(q)}>{q}</button>)}
            {current && (
              <select id="question" aria-label="More questions responders asked" value="" onChange={(e) => e.target.value && ask(e.target.value)}>
                <option value="">More questions</option>
                <option value={current.name}>{current.name}</option>
                {current.questions.map((q) => <option key={q}>{q}</option>)}
              </select>
            )}
          </div>
          <div className="events" role="group" aria-label="Event">
            {about.events.map((e) => (
              <button key={e.id} type="button" aria-pressed={event === e.id} onClick={() => pickEvent(e.id)}>
                <b>{e.name}</b><span>{e.where}</span>
              </button>
            ))}
            <button type="button" aria-pressed={!event} onClick={() => pickEvent('')}>
              <b>All four</b><span>{number(about.records)} records</span>
            </button>
          </div>
        </section>
        {current && <Timeline event={current} sources={sources} results={results} day={day} onDay={setDay} />}

        <section className="band list" aria-label="Results">
          <div className="filters">
            <div role="group" aria-label="Sources" className="chips">
              {Object.entries(counts).map(([s, n]) => (
                <button key={s} type="button" aria-pressed={sources.includes(s)} onClick={() => toggle(s)}>
                  {SOURCE_NAMES[s] ?? s} <span>{number(n)}</span>
                </button>
              ))}
            </div>
            <label htmlFor="limit">Results
              <select id="limit" value={limit} onChange={(e) => setLimit(Number(e.target.value))}>
                {LIMITS.map((n) => <option key={n}>{n}</option>)}
              </select>
            </label>
          </div>

          <p className="status" role="status">
            {problem || (busy ? 'Searching…' : (
              <>
                {number(shown.length)} {shown.length === 1 ? 'result' : 'results'} for “{found?.query}”{day && ` on ${longDay(day)}`}
                {day && <button type="button" className="plain" onClick={() => setDay('')}>Show every day</button>}
              </>
            ))}
          </p>
          {preview && !busy && !problem && found?.method === 'keyword' && (
            <p className="note">This shared preview uses a keyword search for your own wording and for all four events together. Questions from one event’s list show the real ColBERT ranking, and the full app uses ColBERT for everything.</p>
          )}
          {!problem && !busy && !shown.length && <p className="note">Nothing matched. Try other words, or turn off a source filter.</p>}
          {!problem && (
            <ol className={busy ? 'results waiting' : 'results'}>
              {shown.map((r) => <Result key={r.document_id} item={r} query={found.query} names={names} showEvent={!event} />)}
            </ol>
          )}
        </section>
        <Project about={about} />
      </main>
    </div>
  );
}
