import { useState } from 'react'
import { api, useApi } from '../api.js'

const EXAMPLES = ['What is the peak hour on working days?', 'How does weather affect demand?', 'When should we do maintenance?', 'What are the data quality issues?']
const MODES = { generated: 'Written by the language model from the sources', passages: 'Retrieved passages (no language model)', declined: 'Not enough evidence' }

export default function Assistant() {
  const { data: health } = useApi('/api/health')
  const [question, setQuestion] = useState('')
  const [chat, setChat] = useState([])
  const [busy, setBusy] = useState(false)

  async function ask(text) {
    const q = text.trim()
    if (q.length < 3 || busy) return
    setBusy(true); setQuestion('')
    try {
      const reply = await api('/api/ask', { body: { question: q } })
      setChat((c) => [...c, { q, ...reply }])
    } catch (e) { setChat((c) => [...c, { q, answer: e.message, sources: [] }]) }
    setBusy(false)
  }

  return (
    <>
      <h1>Mobility assistant</h1>
      {health && <p className="note">Model: {health.llm} · Search: {health.embeddings} · {health.chunks} document chunks</p>}
      <div className="examples">{EXAMPLES.map((e) => <button key={e} className="ghost" onClick={() => ask(e)}>{e}</button>)}</div>
      {chat.map((m, i) => (
        <section className="card" key={i}>
          <h2>{m.q}</h2>
          <p className="answer">{m.answer}</p>
          {m.mode && <p className="note">{MODES[m.mode]}</p>}
          {m.sources.length > 0 && (
            <details>
              <summary>Sources ({m.sources.length})</summary>
              <ol>{m.sources.map((s) => (
                <li key={s.n}><b>{s.source}</b>, {s.location}{s.score != null && ` · similarity ${s.score}`}<p className="note">{s.snippet}</p></li>
              ))}</ol>
            </details>
          )}
        </section>
      ))}
      <form className="ask" onSubmit={(e) => { e.preventDefault(); ask(question) }}>
        <input aria-label="Your question" value={question} maxLength={500} placeholder="Ask about demand, weather or operations" onChange={(e) => setQuestion(e.target.value)} />
        <button disabled={busy}>{busy ? 'Searching...' : 'Ask'}</button>
      </form>
    </>
  )
}
