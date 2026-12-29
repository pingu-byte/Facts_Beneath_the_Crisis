// Original counts are read off the bar charts in the team's write-up, so they are rounded.
const ORIGINAL = {
  events: { 'CrisisFACTS-004': 340000, 'CrisisFACTS-009': 310000, 'CrisisFACTS-012': 80000, 'CrisisFACTS-015': 120000 },
  sources: { Facebook: 455000, Twitter: 230000, Reddit: 125000, News: 35000 },
};
const STEPS = [
  ['Split', 'Each post or article is cut into sentences, and every sentence keeps its event, source and time.'],
  ['Encode', 'ColBERT, run through RAGatouille, turns every word into its own vector, so “electricity” sits close to “power” even though the words differ.'],
  ['Match', 'Your question is encoded the same way. Each of its words looks for its closest word in every sentence.'],
  ['Rank', 'Those best matches add up to a score, and the highest scores come first.'],
];
const TEAM = ['Hannah Kim', 'Nolan Penoyer', 'Eric Dapkus', 'Kendall Gilbert', 'Corwin Dark'];
const number = (n) => n.toLocaleString('en-US');

function Bars({ title, rows, about }) {
  const most = Math.max(...rows.map(([, n]) => n));
  return (
    <figure>
      <figcaption>{title}</figcaption>
      {rows.map(([name, n]) => (
        <div className="bar" key={name}>
          <span>{name}</span>
          <div><s style={{ width: `${(n / most) * 100}%` }} /></div>
          <b>{about ? 'about ' : ''}{number(n)}</b>
        </div>
      ))}
    </figure>
  );
}

export default function Project({ about }) {
  const bySource = {};
  for (const e of about.events) for (const [s, n] of Object.entries(e.sources)) bySource[s] = (bySource[s] || 0) + n;
  const total = (e) => Object.values(e.sources).reduce((a, b) => a + b, 0);
  return (
    <>
      <section className="band how" id="how">
        <h2>It matches meaning, not just words</h2>
        <p className="lead">The team tried plain text matching and a PyTerrier baseline first. Neither was accurate enough, so they settled on ColBERT with RAGatouille, which compares questions and sentences word by word.</p>
        <ol className="steps">{STEPS.map(([name, text]) => <li key={name}><h3>{name}</h3><p>{text}</p></li>)}</ol>
      </section>

      <section className="band" id="data">
        <h2>This version searches a smaller set than the original</h2>
        <p className="lead">The team indexed about 900,000 sentences from the CrisisFACTS dataset over roughly 48 hours. That index isn’t available, so this one is built from the {number(about.records)} records the CrisisFACTS organizers publish on GitHub.</p>
        <div className="figures">
          <Bars title="Original, by event" about rows={about.events.filter((e) => ORIGINAL.events[e.id]).map((e) => [e.name, ORIGINAL.events[e.id]])} />
          <Bars title="This version, by event" rows={about.events.map((e) => [e.name, total(e)])} />
          <Bars title="Original, by source" about rows={Object.entries(ORIGINAL.sources)} />
          <Bars title="This version, by source" rows={Object.entries(bySource).sort((a, b) => b[1] - a[1])} />
        </div>
        <dl className="facts">
          <div><dt>Posts and news</dt><dd>Original sentences from Reddit, Twitter and news sites. The public files only include these for Hurricane Florence, and none come from Facebook.</dd></div>
          <div><dt>Extracted facts</dt><dd>Short statements that research systems pulled out of the full dataset in 2023, some written by language models. They can be wrong. Where a NIST assessor rated one, the rating is shown.</dd></div>
          <div><dt>Not verified</dt><dd>Everything here was said during a crisis, including rumors and mistakes. Read it as what people were saying, not as a record of what was true.</dd></div>
        </dl>
      </section>

      <footer className="band sign" id="team">
        <h2>The team</h2>
        <ul className="team">{TEAM.map((name) => <li key={name}>{name}</li>)}</ul>
        <p>Data: <a href="https://github.com/crisisfacts/utilities">CrisisFACTS utilities</a> (MIT license), from the <a href="https://crisisfacts.github.io">TREC CrisisFACTS track</a>. Search: <a href="https://github.com/AnswerDotAI/RAGatouille">RAGatouille</a> with <a href="https://huggingface.co/colbert-ir/colbertv2.0">ColBERTv2</a>.</p>
      </footer>
    </>
  );
}
