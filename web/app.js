(function () {
  const D = window.TRACKER_DATA, $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const norm = s => String(s ?? '').trim();
  let sortKey = 'datum', sortDir = -1, selected = null;

  const b = D.importbatches[0];
  $('#meta').textContent = `Bron: ${b.bestand} · gebouwd ${D.gebouwd_op.replace('T', ' ')} · sha256 ${b.sha256.slice(0, 12)}…`;
  const m = $('#meld');
  m.querySelector('summary').textContent = `${b.meldingen.length} importmeldingen`;
  m.querySelector('ul').innerHTML = b.meldingen.map(x => `<li>${esc(x)}</li>`).join('');

  const fill = (sel, vals) => [...new Set(vals.filter(Boolean).map(norm))].sort().forEach(v => sel.insertAdjacentHTML('beforeend', `<option>${esc(v)}</option>`));
  fill($('#f-project'), D.issues.map(i => i.project));
  fill($('#f-type'), D.issues.map(i => i.machinetype));
  fill($('#f-cat'), D.issues.map(i => i.categorie));

  function filtered() {
    const q = $('#q').value.toLowerCase(), bron = $('#f-bron').value, st = $('#f-status').value,
      pr = $('#f-project').value, ty = $('#f-type').value, cat = $('#f-cat').value,
      rel = $('#f-rel').checked, vd = $('#f-vd').checked;
    return D.issues.filter(i =>
      (!bron || i.bron === bron) && (!st || (st === 'open') === i.open) &&
      (!pr || norm(i.project) === pr) && (!ty || norm(i.machinetype) === ty) && (!cat || i.categorie === cat) &&
      (!rel || i.relevant) && (!vd || i.vd_kandidaat) &&
      (!q || (i.bron_id + ' ' + (i.omschrijving || i.titel)).toLowerCase().includes(q)));
  }

  function kpis(rows) {
    const open = rows.filter(i => i.open).length, major = rows.filter(i => i.open && norm(i.ernst) === 'Major').length;
    const vd = rows.filter(i => i.vd_kandidaat).length;
    const oud = rows.filter(i => i.open && i.datum && (Date.now() - Date.parse(i.datum)) / 864e5 > D.config.oud_na_dagen).length;
    $('#kpis').innerHTML = [[rows.length, 'issues in selectie'], [open, 'open'], [major, 'open Major (FIT)'],
      [oud, `open, ouder dan ${D.config.oud_na_dagen} dagen`], [vd, 'VD-kandidaten']]
      .map(([n, l]) => `<div class="kpi"><b>${n}</b><span>${l}</span></div>`).join('');
  }

  const COLS = [['bron_id', 'Nummer'], ['bron', 'Bron'], ['project', 'Project'], ['machinetype', 'Type'],
    ['titel', 'Omschrijving'], ['categorie', 'Categorie'], ['bron_status', 'Status'], ['datum', 'Datum']];

  function render() {
    const rows = filtered().sort((a, b) => String(a[sortKey] ?? '').localeCompare(String(b[sortKey] ?? ''), 'nl', {numeric: true}) * sortDir);
    kpis(rows);
    if (!rows.length) { $('#list').innerHTML = '<div class="empty">Geen issues voor deze filters.</div>'; return; }
    $('#list').innerHTML = `<table><thead><tr>${COLS.map(([k, l]) => `<th data-k="${k}">${l}${k === sortKey ? (sortDir > 0 ? ' ▲' : ' ▼') : ''}</th>`).join('')}</tr></thead><tbody>` +
      rows.slice(0, 1000).map(i => `<tr class="row${i.key === selected ? ' sel' : ''}" data-key="${esc(i.key)}">
        <td>${esc(i.bron_id)}</td><td>${esc(i.bron)}</td><td>${esc(i.project)}</td><td>${esc(i.machinetype)}</td>
        <td>${esc(i.titel)} ${i.vd_kandidaat ? '<span class="badge b-vd">VD</span>' : ''} ${norm(i.ernst) === 'Major' ? '<span class="badge b-major">Major</span>' : ''}</td>
        <td>${esc(i.categorie)}</td><td><span class="badge ${i.open ? 'b-open' : ''}">${esc(i.bron_status || '–')}</span></td>
        <td>${esc((i.datum || '').slice(0, 10))}</td></tr>`).join('') + '</tbody></table>';
  }

  function detail(i) {
    const f = [['Bron', `${i.bron} ${i.bron_id}`], ['Project', i.project], ['Machine', i.machine_id], ['Type', i.machinetype],
      ['Serienummer', i.serienummer], ['Klant', i.klant], ['Categorie', `${i.categorie} (${i.hoofdgroep || '–'} / ${i.subgroep || '–'})`],
      ['Item', i.item], ['Ernst', i.ernst], ['Verantwoordelijk', i.verantwoordelijke], ['Status bron', i.bron_status],
      ['Oplossing', i.oplossing], ['Eng.-feedback', i.engineering_feedback], ['Garantie', i.garantie],
      ['Datum', (i.datum || '').replace('T', ' ')], ['Gemeld door', i.gemeld_door], ['Omschrijving', i.omschrijving]];
    $('#detail').innerHTML = `<h3 style="margin-top:0">${esc(i.bron_id)}</h3>` +
      (i.vd_kandidaat ? '<p><span class="badge b-vd">VD-kandidaat</span> Bevinding over de VD-specificatie; koppelen aan VD-paragraaf volgt in stap 2.</p>' : '') +
      '<dl>' + f.filter(([, v]) => v).map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('') + '</dl>' +
      '<p class="meta" style="margin-top:14px">Alleen-lezen: brondata komt uit de feedback-werkmap. Besluit, commentaar en foto\'s komen in de volgende stap.</p>';
  }

  document.addEventListener('input', e => { if (e.target.closest('.filters')) render(); });
  $('#list').addEventListener('click', e => {
    const th = e.target.closest('th');
    if (th) { const k = th.dataset.k; sortDir = k === sortKey ? -sortDir : 1; sortKey = k; return render(); }
    const tr = e.target.closest('tr.row');
    if (tr) { selected = tr.dataset.key; detail(D.issues.find(i => i.key === selected)); render(); }
  });
  // Verversen en Instellingen werken alleen via serve.ps1 (http); als los bestand blijven de knoppen verborgen.
  const post = (u, b) => fetch(u, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(b)})
    .then(r => r.json());
  async function refresh(btn) {
    const label = btn.textContent;
    btn.disabled = true; btn.textContent = 'Bezig met verversen…';
    try { const j = await post('api/refresh', {}); if (!j.ok) throw new Error(j.fout); location.reload(); }
    catch (e) { alert('Verversen mislukt: ' + e.message); btn.disabled = false; btn.textContent = label; }
  }
  if (location.protocol.startsWith('http') && window.SAVED) {
    const btn = $('#refresh'), sb = $('#settings-btn'), panel = $('#settings');
    btn.hidden = sb.hidden = false;
    btn.addEventListener('click', () => refresh(btn));
    let paths = {};
    try { paths = JSON.parse(window.SAVED.settings['vdi-paths'] || '{}') || {}; } catch (e) {}
    $('#set-pad').value = paths.feedback || window.SAVED.bron || '';
    sb.addEventListener('click', () => { panel.hidden = !panel.hidden; });
    $('#set-save').addEventListener('click', async () => {
      const v = $('#set-pad').value.trim();
      await post('api/settings', {'vdi-paths': v ? JSON.stringify({feedback: v}) : null});
      refresh($('#set-save'));
    });
    $('#set-reset').addEventListener('click', async () => {
      await post('api/settings', {'vdi-paths': null});
      refresh($('#set-reset'));
    });
  }
  render();
})();
