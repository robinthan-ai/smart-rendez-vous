import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { api } from './api';
import './styles.css';

const statuses = [
  { value: '', label: 'Tous' },
  { value: 'ready_for_approval', label: 'Prêts' },
  { value: 'needs_review', label: 'À vérifier' },
  { value: 'duplicate', label: 'Doublons' },
  { value: 'published', label: 'Publiés' },
  { value: 'rejected', label: 'Rejetés' },
];

function App() {
  const [drafts, setDrafts] = useState([]);
  const [selected, setSelected] = useState(null);
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [forwardText, setForwardText] = useState('');

  const selectedDraft = useMemo(() => drafts.find((draft) => draft.id === selected) || drafts[0], [drafts, selected]);

  async function loadDrafts(nextStatus = status) {
    setLoading(true);
    setError('');
    try {
      const data = await api.listDrafts(nextStatus);
      setDrafts(data);
      if (!selected && data[0]) setSelected(data[0].id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadDrafts(); }, []);

  async function updateSelected(fields) {
    const updated = await api.updateDraft(selectedDraft.id, fields);
    setDrafts((items) => items.map((item) => (item.id === updated.id ? updated : item)));
  }

  async function approve() {
    const updated = await api.approveDraft(selectedDraft.id);
    setDrafts((items) => items.map((item) => (item.id === updated.id ? updated : item)));
  }

  async function reject() {
    const updated = await api.rejectDraft(selectedDraft.id, 'Rejected from admin dashboard');
    setDrafts((items) => items.map((item) => (item.id === updated.id ? updated : item)));
  }

  async function submitForward(event) {
    event.preventDefault();
    await api.submitForward({
      source_group_name: 'Manual private-bot forward',
      sender_display_name: 'Admin',
      message_text: forwardText,
      media: [],
      payload: { fallback: true },
    });
    setForwardText('');
    await loadDrafts();
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Input-only WhatsApp & Viber monitor</p>
          <h1>MarcheTamil AI Classifieds</h1>
        </div>
        <button className="ghost" onClick={() => loadDrafts()} disabled={loading}>↻ Actualiser</button>
      </header>

      <section className="guardrail">
        <span aria-hidden="true">🛡️</span>
        <strong>Règle obligatoire:</strong> WhatsApp et Viber servent uniquement à lire les annonces. La publication finale se fait seulement sur www.MarcheTamil.fr.
      </section>

      {error && <div className="error">{error}</div>}

      <main className="layout">
        <aside className="sidebar">
          <div className="filters">
            {statuses.map((item) => (
              <button key={item.value} className={status === item.value ? 'active' : ''} onClick={() => { setStatus(item.value); loadDrafts(item.value); }}>{item.label}</button>
            ))}
          </div>

          <form className="forward-box" onSubmit={submitForward}>
            <h2>💬 Fallback bot privé</h2>
            <textarea value={forwardText} onChange={(event) => setForwardText(event.target.value)} placeholder="Collez ici un message WhatsApp/Viber transféré..." />
            <button disabled={!forwardText.trim()}>↗ Extraire</button>
          </form>

          <div className="draft-list">
            {drafts.map((draft) => (
              <button key={draft.id} className={`draft-card ${selectedDraft?.id === draft.id ? 'selected' : ''}`} onClick={() => setSelected(draft.id)}>
                <span className={`status ${draft.status}`}>{draft.status}</span>
                <strong>{draft.title || 'Sans titre'}</strong>
                <small>{draft.category || 'Catégorie ?'} · {draft.city || 'Ville ?'}</small>
              </button>
            ))}
          </div>
        </aside>

        <section className="detail-panel">
          {!selectedDraft ? <EmptyState /> : <DraftEditor draft={selectedDraft} onChange={updateSelected} onApprove={approve} onReject={reject} />}
        </section>
      </main>
    </div>
  );
}

function EmptyState() {
  return <div className="empty"><span className="empty-icon">🌐</span><h2>Aucune annonce à modérer</h2><p>Les annonces détectées depuis WhatsApp/Viber apparaîtront ici.</p></div>;
}

function DraftEditor({ draft, onChange, onApprove, onReject }) {
  const [form, setForm] = useState(draft);
  useEffect(() => setForm(draft), [draft]);
  const update = (field, value) => setForm((current) => ({ ...current, [field]: value }));

  return (
    <article className="editor">
      <div className="editor-header">
        <div>
          <span className={`confidence ${draft.confidence_level}`}>{draft.confidence_level} · {Math.round(draft.confidence_score * 100)}%</span>
          <h2>{draft.title || 'Annonce à compléter'}</h2>
          <p>{draft.source_group_name || 'Source inconnue'}</p>
        </div>
        <div className="actions">
          <button className="secondary" onClick={() => onChange(form)}>✎ Enregistrer</button>
          <button className="danger" onClick={onReject}>🗑 Rejeter</button>
          <button className="primary" onClick={onApprove}>✓ Approuver & publier</button>
        </div>
      </div>

      <div className="columns">
        <section className="card">
          <h3>Message original</h3>
          <pre>{draft.original_message || 'Aucun texte original'}</pre>
          <h3>Images</h3>
          <div className="images">{draft.images.map((image) => <img key={image.id} src={image.storage_url} alt="Annonce" />)}</div>
        </section>

        <section className="card form-grid">
          <Field label="Titre" value={form.title || ''} onChange={(value) => update('title', value)} />
          <Field label="Prix" value={form.price || ''} onChange={(value) => update('price', value)} />
          <Field label="Téléphone" value={form.phone_number || ''} onChange={(value) => update('phone_number', value)} />
          <Field label="Ville" value={form.city || ''} onChange={(value) => update('city', value)} />
          <Field label="Catégorie" value={form.category || ''} onChange={(value) => update('category', value)} />
          <Textarea label="Description FR" value={form.description_fr || ''} onChange={(value) => update('description_fr', value)} />
          <Textarea label="Description EN" value={form.description_en || ''} onChange={(value) => update('description_en', value)} />
          <Textarea label="Texte Tamil" value={form.description_ta || form.tamil_text || ''} onChange={(value) => update('description_ta', value)} />
        </section>
      </div>

      <div className="meta">
        <span>Langue: {draft.original_language || 'inconnue'}</span>
        <span>Doublon: {Math.round(draft.duplicate_score * 100)}%</span>
        <span>Champs manquants: {draft.missing_fields?.join(', ') || 'aucun'}</span>
      </div>
    </article>
  );
}

function Field({ label, value, onChange }) {
  return <label><span>{label}</span><input value={value} onChange={(event) => onChange(event.target.value)} /></label>;
}

function Textarea({ label, value, onChange }) {
  return <label className="wide"><span>{label}</span><textarea value={value} onChange={(event) => onChange(event.target.value)} /></label>;
}

createRoot(document.getElementById('root')).render(<App />);
