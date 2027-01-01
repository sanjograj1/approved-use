import { StrictMode, useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { call, type Finding, type Model, type Overview, type Reply, type Status, type Use } from './api'
import './style.css'

const STATUS: Record<Status, string> = { open: 'Needs a decision', still_happening: 'Still happening', stopped: 'Stopped', review: 'Sent for review' }

function App() {
  const [data, setData] = useState<Overview>()
  const [model, setModel] = useState('')
  const [chosen, setChosen] = useState('')
  const [error, setError] = useState('')
  const load = useCallback(() => call<Overview>('/overview').then((d) => { setData(d); setModel((m) => m || d.models[0].id) }, (e: Error) => setError(e.message)), [])
  useEffect(() => { load() }, [load])

  const current = data?.models.find((m) => m.id === model)
  const finding = current?.findings.find((f) => f.id === chosen)
  return (
    <>
      <header>
        <strong>Approved Use</strong>
        <nav aria-label="Models">{data?.models.map((m) => (
          <button key={m.id} aria-current={m.id === model} onClick={() => { setModel(m.id); setChosen('') }}>{m.name}{m.open > 0 && <span className="n" aria-label={`${m.open} to decide`}>{m.open}</span>}</button>))}</nav>
      </header>
      {error && <p className="error" role="alert">{error}</p>}
      {data && current && (
        <main>
          <section className="happened">
            <h1>{headline(current)}</h1>
            <p className="lead">Checked against {current.uses.toLocaleString()} uses, March to June 2026. Harbourline is a made-up bank.</p>
            <ul className="findings">{current.findings.map((f) => (
              <li key={f.id} className={f.id === chosen ? 'chosen' : ''}>
                <button aria-expanded={f.id === chosen} onClick={() => setChosen(f.id === chosen ? '' : f.id)}>
                  <span><b>{f.title}</b><span>{f.detail}</span></span><span className={`status ${f.status}`}>{STATUS[f.status]}</span>
                </button>
                {f.id === chosen && <Detail finding={f} onDecided={load} />}
              </li>))}
            </ul>
            {current.not_checked.length > 0 && <div className="unchecked"><h2>What the log can't show</h2><p>A person has to check these.</p><ul>{current.not_checked.map((q) => <li key={q}>{q}</li>)}</ul></div>}
            {current.rejected.length > 0 && <div className="unchecked"><h2>Not used</h2><p>These quotes from the AI aren't in the memo.</p><ul>{current.rejected.map((q) => <li key={q}>{q}</li>)}</ul></div>}
            <Ask data={data} />
          </section>
          <article className="memo" aria-label="Approval memo">
            <p className="kind">What was approved</p>
            <h2>{current.name}</h2>
            {current.memo.map((s) => <section key={s.title}><h3>{s.title}</h3><p><Marked text={s.text} findings={current.findings} chosen={finding} onChoose={setChosen} /></p></section>)}
          </article>
        </main>)}
    </>
  )
}

function headline(m: Model) {
  const outside = m.findings.filter((f) => f.quote).length
  if (!outside) return m.findings.length ? 'It stays inside its approval, but the memo has a gap' : 'It stays inside its approval'
  return `It breaks its approval in ${outside} way${outside === 1 ? '' : 's'}`
}

/** Memo text, with the sentences behind each finding marked. */
function Marked({ text, findings, chosen, onChoose }: { text: string; findings: Finding[]; chosen?: Finding; onChoose: (id: string) => void }) {
  const marks = findings.filter((f) => f.quote).map((f) => ({ f, at: text.indexOf(f.quote) })).filter((m) => m.at >= 0).sort((a, b) => a.at - b.at)
  const parts: ReactNode[] = []
  let end = 0
  for (const { f, at } of marks) {
    if (at < end) continue
    parts.push(text.slice(end, at), <mark key={f.id} role="button" tabIndex={0} className={chosen?.quote === f.quote ? 'on' : ''} title={f.title} onClick={() => onChoose(f.id)} onKeyDown={(e) => { if (e.key === 'Enter') onChoose(f.id) }}>{f.quote}</mark>)
    end = at + f.quote.length
  }
  return <>{parts}{text.slice(end)}</>
}

function Detail({ finding: f, onDecided }: { finding: Finding; onDecided: () => Promise<void> }) {
  const [uses, setUses] = useState<Use[]>([])
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  useEffect(() => { call<Use[]>(`/findings/${f.id}/evidence`).then(setUses, (e: Error) => setError(e.message)) }, [f.id])
  const decide = async (decision: 'stopped' | 'review') => {
    try { await call(`/findings/${f.id}/decision`, { decision, note }); await onDecided() } catch (e) { setError((e as Error).message) }
  }
  const has = (k: 'amount' | 'score') => uses.some((u) => u[k] !== null)
  return (
    <div className="detail">
      {f.quote && <div><h3>The memo says</h3><blockquote>{f.quote}</blockquote></div>}
      <div><h3>Why it matters</h3><p>{f.rule.summary} <a href={f.rule.url} target="_blank" rel="noreferrer">OSFI E-23, {f.rule.title}</a></p></div>
      {uses.length > 0 && (
        <div><h3>Latest {uses.length} uses</h3><div className="scroll" tabIndex={0} role="region" aria-label="Uses behind this finding"><table>
          <thead><tr><th>When</th><th>Used to</th><th>Where</th><th>Customer</th>{has('amount') && <th>Amount</th>}<th>Decided by</th>{has('score') && <th>Score</th>}<th>Settings</th></tr></thead>
          <tbody>{uses.map((u) => <tr key={u.id}><td>{new Date(u.at).toLocaleString('en-CA', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })}</td><td>{u.purpose}</td><td>{u.province}</td><td>{u.customer_group}</td>{has('amount') && <td className="num">{u.amount === null ? '' : `$${u.amount.toLocaleString()}`}</td>}<td>{u.decided_by}</td>{has('score') && <td className="num">{u.score?.toFixed(2)}</td>}<td>{u.settings}</td></tr>)}</tbody>
        </table></div></div>)}
      {f.status === 'open' || f.status === 'still_happening' ? (
        <div className="decide">
          {f.status === 'still_happening' && <p className="error">This was marked as stopped, but it has happened again.</p>}
          <label>Note <input value={note} maxLength={500} placeholder="What was done, or why it should be allowed" onChange={(e) => setNote(e.target.value)} /></label>
          <div className="row"><button className="primary" onClick={() => decide('stopped')}>We stopped it</button><button onClick={() => decide('review')}>Send for review</button></div>
          <small>Only a new review can change what's approved. This page can't.</small>
        </div>
      ) : <p>{STATUS[f.status]} by {f.person}.{f.note && ` “${f.note}”`}{f.status === 'stopped' && ' If it happens again, this opens again.'}</p>}
      {error && <p className="error">{error}</p>}
    </div>
  )
}

function Ask({ data }: { data: Overview }) {
  const [text, setText] = useState('')
  const [reply, setReply] = useState<Reply>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const ask = async (question: string) => {
    setText(question); setBusy(true); setError(''); setReply(undefined)
    try { setReply(await call<Reply>('/questions', { question })) } catch (e) { setError((e as Error).message) }
    setBusy(false)
  }
  return (
    <div className="ask">
      <h2>Ask about the approvals</h2>
      <form className="row" onSubmit={(e: FormEvent) => { e.preventDefault(); if (text.trim().length > 2) ask(text) }}><input aria-label="Your question" value={text} maxLength={400} onChange={(e) => setText(e.target.value)} /><button disabled={busy}>Ask</button></form>
      <div aria-live="polite">
        {error && <p className="error">{error}</p>}
        {reply && <div className="reply">{!reply.settled && <b>The documents don't settle this.</b>}<p>{reply.answer}</p>{reply.quotes.map((q) => <blockquote key={q.quote}>{q.quote}<cite>{q.source}, {q.title}</cite></blockquote>)}</div>}
      </div>
      <div className="samples">{!data.live && <small>This demo knows these:</small>}{data.questions.map((q) => <button key={q} disabled={busy} onClick={() => ask(q)}>{q}</button>)}</div>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
