import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import { Activity, ArrowDownToLine, Check, ChevronDown, ImagePlus, LoaderCircle, ScanSearch, ShieldCheck, TriangleAlert, X } from 'lucide-react'
import './App.css'

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || '' })
const limit = 10 * 1024 * 1024
const formatBytes = (bytes) => `${(bytes / (1024 * 1024)).toFixed(1)} MB`

function App() {
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [confidence, setConfidence] = useState(0.35)
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [error, setError] = useState('')
  const [engineOnline, setEngineOnline] = useState(null)

  useEffect(() => {
    api.get('/api/v1/detection/health').then(({ data }) => setEngineOnline(data.available)).catch(() => setEngineOnline(false))
  }, [])
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  function chooseFile(nextFile) {
    if (!nextFile) return
    setError(''); setResult(null)
    if (!/\.(jpe?g|png)$/i.test(nextFile.name)) { setError('Choose a JPG, JPEG, or PNG image.'); return }
    if (nextFile.size > limit) { setError('This image exceeds the 10 MB upload limit.'); return }
    if (preview) URL.revokeObjectURL(preview)
    setFile(nextFile); setPreview(URL.createObjectURL(nextFile))
  }

  async function analyze() {
    if (!file || busy) return
    setBusy(true); setError(''); setResult(null)
    const body = new FormData(); body.append('image', file)
    try {
      const { data } = await api.post(`/api/v1/detection/analyze?confidence=${confidence}`, body, { headers: { 'Content-Type': 'multipart/form-data' } })
      setResult(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not reach the detection service. Check that the backend is running and YOLO is installed.')
    } finally { setBusy(false) }
  }

  const annotatedUrl = result?.annotated_image_url ? `${api.defaults.baseURL}${result.annotated_image_url}` : ''

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="Disaster Assessment & Emergency Response System home"><span className="brand-mark"><Activity size={21} strokeWidth={2.5} /></span><span className="brand-name">Disaster Assessment &amp; Emergency Response System</span></a>
        <div className="topbar-right"><span className="top-label">FIELD INTELLIGENCE</span><span className={`service-status ${engineOnline ? 'online' : engineOnline === false ? 'offline' : ''}`}><i />{engineOnline === null ? 'Connecting' : engineOnline ? 'Engine ready' : 'Engine offline'}</span></div>
      </header>
      <main id="top">
        <section className="intro"><div className="eyebrow"><span className="eyebrow-line" /> DISASTER RESPONSE · IMAGE ANALYSIS</div><h1>See the situation.<br /><em>Understand what matters.</em></h1><p className="intro-copy">Upload a scene image to identify people and vehicles in seconds. Every detection, clearly marked.</p></section>
        <section className="workspace" aria-label="Disaster image analyzer">
          <div className="section-heading"><div><span className="step-index">01</span><h2>Source imagery</h2></div><span className="heading-meta">JPEG OR PNG · UP TO 10 MB</span></div>
          <div className="work-grid">
            <div className="source-column">
              <div className={`upload-card ${dragging ? 'is-dragging' : ''} ${preview ? 'has-preview' : ''}`} onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); chooseFile(event.dataTransfer.files[0]) }}>
                {preview ? <><img className="preview-image" src={preview} alt={`Selected image: ${file?.name}`} /><div className="image-caption"><span><Check size={14} /> Image ready</span><button className="icon-button" type="button" onClick={() => { setFile(null); setPreview(''); setResult(null); setError('') }} aria-label="Remove selected image"><X size={17} /></button></div></> : <button className="upload-prompt" type="button" onClick={() => inputRef.current?.click()}><span className="upload-icon"><ImagePlus size={22} /></span><strong>Drop your image here</strong><span className="upload-sub">or <u>browse files</u> on your device</span><span className="upload-formats">JPG · JPEG · PNG</span></button>}
                <input ref={inputRef} className="sr-only" type="file" accept="image/jpeg,image/png,.jpg,.jpeg,.png" onChange={(event) => chooseFile(event.target.files?.[0])} aria-label="Choose an image to analyze" />
              </div>
              {file && <div className="file-meta"><span className="file-type">IMG</span><span className="file-name" title={file.name}>{file.name}</span><span className="file-size">{formatBytes(file.size)}</span></div>}
              <div className="controls"><label className="confidence-label" htmlFor="confidence">Confidence threshold <strong>{Math.round(confidence * 100)}%</strong></label><input id="confidence" type="range" min="0.1" max="0.8" step="0.05" value={confidence} onChange={(event) => setConfidence(Number(event.target.value))} /><div className="range-ends"><span>More detections</span><span>Higher certainty</span></div></div>
              <button className="analyze-button" type="button" disabled={!file || busy} onClick={analyze}>{busy ? <><LoaderCircle className="spin" size={17} /> Analyzing image</> : <><ScanSearch size={18} /> Analyze image <span>→</span></>}</button>
              <p className="privacy-note"><ShieldCheck size={14} /> Images are processed securely and aren’t retained in the repository.</p>
              {error && <div className="error-message" role="alert"><TriangleAlert size={17} /><span>{error}</span></div>}
            </div>
            <div className="output-card">
              <div className="output-top"><span>ANALYSIS OUTPUT</span>{result && <span className="complete-badge"><i /> COMPLETE</span>}</div>
              {busy ? <div className="empty-output"><LoaderCircle className="spin large-spin" size={30} /><strong>Reading the scene</strong><span>Detecting people and vehicles…</span></div> : result ? <div className="result-preview"><img src={annotatedUrl} alt="Image annotated with detected objects" /><a className="download-link" href={annotatedUrl} download="annotated-disaster-image.png"><ArrowDownToLine size={15} /> Download annotated image</a></div> : <div className="empty-output"><div className="scan-symbol"><ScanSearch size={28} /></div><strong>Your analysis will appear here</strong><span>Upload an image and run detection to begin</span><div className="supported"><span>DETECTING</span><span className="class-chip">Person</span><span className="class-chip">Car</span><span className="class-chip">Bus</span><span className="class-chip">Truck</span><span className="class-chip">+2</span></div></div>}
            </div>
          </div>
        </section>
        {result && <section className="results-section" aria-live="polite"><div className="section-heading"><div><span className="step-index">02</span><h2>Detection report</h2></div><span className="heading-meta">YOLO · COCO CLASSES</span></div><div className="summary-grid"><div className="summary-card"><span className="summary-label">TOTAL OBJECTS</span><strong>{result.total_objects}</strong><span className="summary-note">identified in this image</span></div><div className="summary-card class-summary"><span className="summary-label">OBJECTS BY CLASS</span>{Object.keys(result.counts_by_class).length ? Object.entries(result.counts_by_class).map(([name, count]) => <span className="count-chip" key={name}>{name}<b>{count}</b></span>) : <span className="summary-note no-detections">No supported objects detected</span>}</div></div><div className="table-wrap"><table><thead><tr><th>OBJECT</th><th>CONFIDENCE</th><th>BOUNDING BOX · PX</th></tr></thead><tbody>{result.detections.map((detection, index) => <tr key={`${detection.class_name}-${index}`}><td><span className="object-dot" />{detection.class_name}</td><td><span className="confidence-value">{(detection.confidence * 100).toFixed(1)}%</span><span className="confidence-track"><i style={{ width: `${detection.confidence * 100}%` }} /></span></td><td className="bbox">{Math.round(detection.bbox.x1)}, {Math.round(detection.bbox.y1)} — {Math.round(detection.bbox.x2)}, {Math.round(detection.bbox.y2)}</td></tr>)}</tbody></table>{result.detections.length === 0 && <p className="table-empty">Try a lower confidence threshold or a clearer image.</p>}</div></section>}
      </main>
      <footer><span>DISASTER ASSESSMENT &amp; EMERGENCY RESPONSE SYSTEM <span className="footer-separator">/</span> IMAGE ANALYZER</span><span>AI-ASSISTED VISUAL ASSESSMENT <ChevronDown size={13} /></span></footer>
    </div>
  )
}

export default App
