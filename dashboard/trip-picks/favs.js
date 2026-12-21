  // Heart, star and clover: one hotel per stay for each, saved for this reader only.
  const FAV = [{ k: 'heart', g: '♥', n: 'Heart', c: '#FF5C9D' }, { k: 'star', g: '★', n: 'Star', c: '#FFC547' }, { k: 'clover', g: '◆', n: 'Diamond', c: '#9DF0FF' }];
  const favKey = (icon, stay) => icon + '_' + String(stay).replace(/[^a-z0-9]/gi, '');
  let favPending = null;
  const favs = () => { if (favPending) return favPending; const d = dash.data('favs'); const r = d.status === 'ok' && Array.isArray(d.data) && d.data[0] ? d.data[0] : {}; const o = {}; Object.keys(r).forEach((k) => { if (FAV.some((f) => k.startsWith(f.k + '_'))) o[k] = r[k]; }); return o; };
  const isFav = (icon, stay, id) => favs()[favKey(icon, stay)] === id;
  const toggleFav = async (icon, stay, id) => {
    const cur = Object.assign({}, favs()), k = favKey(icon, stay);
    if (cur[k] === id) delete cur[k]; else cur[k] = id;
    favPending = cur; redraw();
    let saved = true;
    try { const [db, user] = await Promise.all([claude.use('db'), claude.use('user')]); await db.doc('data/users/' + (await user.id()) + '/favs').set(cur); } catch (e) { saved = false; }
    if (!saved) { favPending = null; redraw(); }
    document.querySelectorAll('.jp #fav-unsaved').forEach((p) => { p.hidden = saved; });
  };
  // The three icon toggles for one hotel in one stay.
  const favButtons = (stay, id, name) => {
    const w = el('span', 'fv');
    FAV.forEach((f) => { const on = isFav(f.k, stay, id), b = el('button', null, f.g); b.type = 'button'; b.style.setProperty('--ic', f.c); b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('aria-label', f.n + ' trip: ' + name); b.title = (on ? 'Remove from ' : 'Add to ') + f.n.toLowerCase() + ' trip';
      b.addEventListener('click', (ev) => { ev.stopPropagation(); toggleFav(f.k, stay, id); }); b.addEventListener('keydown', (ev) => ev.stopPropagation()); w.append(b); });
    return w;
  };
