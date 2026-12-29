def edit(p,L):
    s=open(p,encoding='utf8',newline='').read()
    for a,b in L: assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
    open(p,'w',encoding='utf8',newline='').write(s)
edit('docs/network.js',[("  stopName(c) { const p = this.P[c];","""  /**
   * What the printed column has between two stops of a drawing that is on no map: Honey Creek, the junction of two roads, a post house. The buses stopped there, and the runs and drawings are made of towns with a place only, so it is looked up where it is
   * printed. -> [{ c, t }], in the minutes of the drawing
   */
  unplaced(a, b) {
    const m0 = this.start[this.printed], read = c => c < m0 ? c : this.from[c - m0], out = new Map(), wait = mod(b.arr - a.dep); if (a.p < 0 && b.p < 0) return [];
    for (const [q, r, d] of [[a, b, 1], [b, a, -1]]) {
      const i = read(q.c), x = this.tripOf[i], l = []; let c = i; while (c >= this.start[x] && c < this.start[x + 1] && this.P[c] === q.p) c += d; for (; c >= this.start[x] && c < this.start[x + 1] && this.P[c] < 0; c += d) l.push(c);
      if (!l.length || c < this.start[x] || c >= this.start[x + 1] || this.P[c] !== r.p) continue; const late = d > 0 ? a.dep - this.T[i] : b.arr - this.T[i];
      for (const c of l) { const t = a.dep + mod(this.T[c] + late - a.dep); if (t - a.dep <= wait) out.set(this.stopName(c) + t, { c, t }); }
      if (out.size) break;      // the one column has them all
    }
    return [...out.values()].sort((a, b) => a.t - b.t);
  }
  stopName(c) { const p = this.P[c];""")])
edit('docs/diagram.js',[
 ("({ ...r, h, more: h.c !== r.q.c })) : [r])","({ ...r, h, more: h.c !== r.q.c })) : [r]).flatMap((r, i, l) => { if (!r.q || l[i + 1]?.q === r.q) return [r]; const s = r.lane.nodes, b = s[s.indexOf(r.q) + 1]; return b && !b.by ? [r, ...net.unplaced(r.q, b).map(v => ({ lane: r.lane, off: v, a: r.q, b }))] : [r]; })"),
 ("list = all.filter(r => r.q ? see(r.q) : way < 0)","list = all.filter(r => r.q ? see(r.q) : r.off ? full && see(r.a) && see(r.b) : way < 0)"),
 ("  let since = null; const cells = r => {\n","  let since = null; const cells = r => {\n    if (r.off) return `<td>${esc(net.stopName(r.off.c))}${stopNotes(net.F[r.off.c])}</td><td class=\"tm\"></td><td class=\"tm\">${clock(r.off.t)}${dayMark(r.off.t, base)}</td><td class=\"el\"></td>`;      // a stop on no map, between two towns: without a dot of its own\n"),
 (".attr('class', r => r.head ?",".attr('class', r => r.off ? 'small_' : r.head ?")])
edit('docs/style.css',[(".sheet .joint_ td{font-weight:700}",".sheet .small_ td{color:#595959;font-size:14px}\n.sheet .joint_ td{font-weight:700}")])
