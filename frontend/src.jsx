import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

async function request(path, payload) {
  const options = payload ? {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  } : {}
  const response = await fetch('/api/' + path, options)
  const data = await response.json()
  if (!response.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Check your input and try again.')
  return data
}

function Report({ report }) {
  if (!report) return null
  return <section className="report"><h3>Specialist findings</h3><p>{report.recommendation}</p>
    <h4>Compensation</h4><p>{report.compensation}</p>
    {['alternatives', 'uncertainties'].map(field => report[field]?.length > 0 &&
      <div key={field}><h4>{field}</h4><ul>{report[field].map((line, i) => <li key={i}>{line}</li>)}</ul></div>)}
    <small>{report.citations.join(' · ')}</small></section>
}

function CaseDesk({ shipment, refresh }) {
  const [record, setRecord] = useState({})
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const path = 'cases/' + shipment.id
  useEffect(() => {
    let active = true
    request(path).then(data => { if (active) setRecord(data) })
      .catch(e => { if (active) setError(e.message) })
      .finally(() => { if (active) setBusy(false) })
    return () => { active = false }
  }, [path])

  async function submit(endpoint, payload) {
    setBusy(true)
    setError('')
    try {
      setRecord(await request(path + '/' + endpoint, payload))
      if (endpoint === 'ask') setInput('')
      await refresh()
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }
  const proposal = record.proposal
  return <main><header><small>SHIPMENT CASE</small><h1>{shipment.origin} <span>→</span> {shipment.destination}</h1>
    <p>{shipment.id} · {shipment.carrier} · {shipment.pallets} pallets</p></header>
    <div className="layout"><section className="panel"><h2>Investigation</h2>
      {!record.history?.length && <p className="empty">Ask about the last scan, the delivery commitment, or a possible resolution.</p>}
      {record.history?.map((message, i) => <article key={i}><h4>{message.role === 'user' ? 'Operator' : 'Dispatch desk'}</h4><p>{message.content}</p></article>)}
      <Report report={record.report}/>
      {proposal && <section className="approval"><small>APPROVAL REQUIRED</small><h3>{proposal.kind} · {proposal.target}</h3>
        <dl>{Object.entries(proposal.details).map(([key, value]) => <div key={key}><dt>{key.replaceAll('_',' ')}</dt><dd>{String(value)}</dd></div>)}</dl>
        {[true,false].map(approved => <button key={String(approved)} disabled={busy} onClick={() => submit('decision', {proposal_id:proposal.id,approved})}>{approved ? 'Approve action' : 'Reject'}</button>)}</section>}
      <form onSubmit={e => {e.preventDefault(); if (input.trim()) submit('ask', {text:input.trim()})}}>
        <label htmlFor="question">Ask the investigator</label>
        <textarea id="question" maxLength="2000" value={input} onChange={e => setInput(e.target.value)} placeholder="What happened to this shipment?" disabled={busy || !!proposal}/>
        <button disabled={busy || !!proposal || !input.trim()}>Send question</button>
        {busy && <span role="status">Working…</span>}</form>
      {error && <p role="alert">{error}</p>}
    </section><aside><section className="panel"><h2>Agent activity</h2>
      {record.trace?.length ? <ol>{record.trace.map((name,i) => <li key={i}>{name}</li>)}</ol> : <p className="empty">Tool calls appear after a turn.</p>}</section>
      <section className="panel"><h2>Evidence</h2>{Object.entries(record.evidence || {}).map(([id, body]) =>
        <details key={id}><summary>{id}</summary><p>{body}</p></details>)}
        {!Object.keys(record.evidence || {}).length && <p className="empty">Cited records appear here.</p>}</section></aside></div></main>
}

function App() {
  const [list, setList] = useState([])
  const [selected, setSelected] = useState('SHP-1042')
  const [clock, setClock] = useState('')
  const [error, setError] = useState('')
  async function refresh() {
    const data = await request('shipments')
    setList(data.items)
    setClock(data.clock.replace('T', ' '))
  }
  useEffect(() => { refresh().catch(e => setError(e.message)) }, [])
  const shipment = list.find(row => row.id === selected)
  return <><nav><strong>LogiResolve</strong><span>Dispatch desk</span><small>Synthetic operations · {clock} IST</small></nav>
    <div className="workspace"><section className="queue"><h2>Shipment queue</h2>{list.map(row =>
      <button className={selected === row.id ? 'selected' : ''} key={row.id} onClick={() => setSelected(row.id)}>
        <strong>{row.id}</strong><em>{row.status}</em><span>{row.origin} → {row.destination}</span></button>)}</section>
      {shipment && <CaseDesk key={selected} shipment={shipment} refresh={refresh}/>}
      {error && <p role="alert">Could not load the dispatch API. {error}</p>}</div></>
}
createRoot(document.getElementById('root')).render(<App/>)

