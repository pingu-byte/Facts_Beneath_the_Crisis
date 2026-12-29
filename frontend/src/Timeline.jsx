const parse = (day) => new Date(`${day}T12:00:00Z`);
const format = (day, options) => parse(day).toLocaleDateString('en-US', { timeZone: 'UTC', ...options });
export const longDay = (day) => format(day, { month: 'short', day: 'numeric', year: 'numeric' });

function everyDay(days) {
  const names = days.map((d) => d.day).sort();
  const all = [];
  for (let t = parse(names[0]); t <= parse(names.at(-1)); t = new Date(t.getTime() + 864e5)) all.push(t.toISOString().slice(0, 10));
  return all;
}

export default function Timeline({ event, sources, results, day, onDay }) {
  const totals = {};
  for (const d of event.days) if (!sources.length || sources.includes(d.source)) totals[d.day] = (totals[d.day] || 0) + d.count;
  const hits = {};
  for (const r of results) hits[r.document_metadata.day] = (hits[r.document_metadata.day] || 0) + 1;
  const days = everyDay(event.days);
  const mostHits = Math.max(1, ...Object.values(hits));
  const mostRecords = Math.max(1, ...Object.values(totals));

  return (
    <section className="band beneath" aria-labelledby="timeline">
      <h2 id="timeline">When the answers were posted</h2>
     <p className="key">
      Up: your results.<br />
      Down: everything recorded that day.<br />
      Pick a day to read only its results.
    </p>
      <div className="scroll">
        <div className="days" style={{ gridTemplateColumns: `repeat(${days.length}, minmax(44px, 1fr))` }}>
          {days.map((d) => {
            const count = hits[d] || 0;
            const total = totals[d] || 0;
            const label = `${longDay(d)}: ${count} of your results, ${total.toLocaleString('en-US')} records`;
            return (
              <button key={d} type="button" title={label} aria-label={label} aria-pressed={day === d} disabled={!count} onClick={() => onDay(day === d ? '' : d)}>
                <span className="up">{count > 0 && <><i>{count}</i><s style={{ height: `${(count / mostHits) * 78}%` }} /></>}</span>
                <b>{format(d, { month: 'short', day: 'numeric' })}</b>
                <span className="down">{total > 0 && <><s style={{ height: `${Math.max(2, (total / mostRecords) * 72)}%` }} /><i>{total.toLocaleString('en-US')}</i></>}</span>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}
