import React, { useEffect, useRef, useState } from 'react'
import { get, streamUrl } from './api'
import { Stat } from './ui'

export default function App() {
  const [info, setInfo] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [events, setEvents] = useState([])
  const [running, setRunning] = useState(false)
  const [rate, setRate] = useState(5)
  const source = useRef(null)

  useEffect(() => { get('/model').then(setInfo) }, [])
  useEffect(() => {
    const id = setInterval(() => get('/metrics').then(setMetrics).catch(() => {}), 1000)
    return () => clearInterval(id)
  }, [])
  useEffect(() => () => source.current?.close(), [])

  function toggle() {
    if (running) { source.current.close(); setRunning(false); return }
    source.current = new EventSource(streamUrl(`/stream?rate=${rate}`))
    source.current.onmessage = (e) => setEvents((list) => [JSON.parse(e.data), ...list].slice(0, 14))
    source.current.onerror = () => { source.current.close(); setRunning(false) }
    setRunning(true)
  }

  return (
    <div className="page">
      <h1>Real-Time Fraud Scoring</h1>
      <p className="sub">Each transaction is scored the moment it arrives. Start the stream to watch.</p>
      {info?.is_sample && <p className="banner">Running on synthetic transactions. See the README to train on the real ULB dataset.</p>}
      <div className="card row">
        <button onClick={toggle}>{running ? 'Stop stream' : 'Start stream'}</button>
        <label>Rate <select value={rate} onChange={(e) => setRate(+e.target.value)} disabled={running}>
          {[2, 5, 20, 50].map((r) => <option key={r} value={r}>{r} per second</option>)}
        </select></label>
      </div>
      {metrics && (
        <div className="card row">
          <Stat label="Scored" value={metrics.scored.toLocaleString()} />
          <Stat label="Flagged" value={`${metrics.flagged} (${(metrics.flag_rate * 100).toFixed(1)}%)`} />
          <Stat label="Latency, median" value={`${metrics.latency_ms_p50.toFixed(2)} ms`} />
          <Stat label="Latency, 95th percentile" value={`${metrics.latency_ms_p95.toFixed(2)} ms`} />
        </div>
      )}
      <div className="card">
        <h2>Live feed</h2>
        <table>
          <thead><tr><th>#</th><th className="num">Amount</th><th className="num">Fraud probability</th><th>Decision</th><th>Truth</th><th className="num">Latency</th></tr></thead>
          <tbody>{events.map((e) => (
            <tr key={e.id}>
              <td>{e.id}</td><td className="num">${e.amount.toFixed(2)}</td><td className="num">{(e.probability * 100).toFixed(1)}%</td>
              <td><span className={`tag ${e.flagged ? 'bad' : ''}`}>{e.flagged ? 'FLAGGED' : 'ok'}</span></td>
              <td>{e.actual_fraud ? 'fraud' : 'legitimate'}</td><td className="num">{e.latency_ms.toFixed(2)} ms</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      {info && (
        <div className="card row">
          <Stat label="ROC AUC (hold-out)" value={info.roc_auc.toFixed(3)} />
          <Stat label="Precision at threshold" value={`${(info.precision * 100).toFixed(0)}%`} />
          <Stat label="Recall at threshold" value={`${(info.recall * 100).toFixed(0)}%`} />
          <Stat label="Threshold" value={info.threshold} />
        </div>
      )}
    </div>
  )
}
