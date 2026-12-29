// Two ways to get results: the Flask server, or (in the shared preview) saved data files.
const PREVIEW = import.meta.env.VITE_PREVIEW === '1';
export const preview = PREVIEW;
export const LIMITS = PREVIEW ? [10, 25, 50] : [10, 25, 50, 100, 500, 1000];

const json = async (url, options) => {
  const response = await fetch(url, options);
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) throw new Error(body?.error || `The server answered with an error (${response.status}).`);
  return body;
};

const words = (text) => text.toLowerCase().match(/[a-z0-9]+/g) || [];
export const COMMON = new Set(
  'a an and are as at be been being by do for from had has have how in is it its many much of on or that the their there to was were what when where which who will with need needs'.split(' '),
);
export const stem = (word) => word.replace(/(ations?|ated?|ating|ings?|ies|ed|es|s)$/, (end) => (word.length - end.length > 2 ? '' : end));

let saved;
const load = () =>
  (saved ??= Promise.all(['records', 'ranked'].map((name) => json(`./data/${name}.json`))).then(([rows, ranked]) => {
    const keys = ['doc_id', 'event', 'text', 'source', 'timestamp', 'day', 'rating'];
    return { records: rows.map((row) => Object.fromEntries(keys.map((key, i) => [key, row[i]]))), ranked };
  }));

function keywordSearch(records, query) {
  const terms = [...new Set(words(query).filter((w) => w.length > 1 && !COMMON.has(w)).map(stem))];
  const pool = records.map((record) => {
    record.stems ??= words(record.text).map(stem);
    return record;
  });
  const average = pool.reduce((sum, r) => sum + r.stems.length, 0) / (pool.length || 1);
  const weights = terms.map((term) => {
    const found = pool.filter((r) => r.stems.includes(term)).length;
    return Math.log(1 + (pool.length - found + 0.5) / (found + 0.5));
  });
  return pool
    .map((record) => {
      const score = terms.reduce((sum, term, i) => {
        const count = record.stems.filter((s) => s === term).length;
        return sum + (weights[i] * count * 2.2) / (count + 1.2 * (0.25 + (0.75 * record.stems.length) / average));
      }, 0);
      return [record, Math.round(score * 100) / 100];
    })
    .filter(([, score]) => score > 0)
    .sort((a, b) => b[1] - a[1]);
}

const shape = ([record, score], i) => ({
  content: record.text,
  score,
  rank: i + 1,
  document_id: record.doc_id,
  document_metadata: { event: record.event, source: record.source, timestamp: record.timestamp, day: record.day, rating: record.rating },
});

async function savedSearch({ query, limit, sources, events }) {
  const { records, ranked } = await load();
  const wanted = (r) => (!events.length || events.includes(r.event)) && (!sources.length || sources.includes(r.source));
  const ranking = events.length === 1 && ranked[`${events[0]}|${query}`];
  const rows = ranking
    ? ranking.map(([row, score]) => [records[row], score]).filter(([record]) => wanted(record))
    : keywordSearch(records.filter(wanted), query);
  return { results: rows.slice(0, limit).map(shape), method: ranking ? 'colbert' : 'keyword' };
}

export const getAbout = () => json(PREVIEW ? './data/about.json' : './api/about');

export const search = (request) =>
  PREVIEW
    ? savedSearch(request)
    : json('./search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      }).then((body) => ({ ...body, method: 'colbert' }));
