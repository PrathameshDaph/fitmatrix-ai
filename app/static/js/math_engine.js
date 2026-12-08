(function () {
  // Tab switching
  const tabBtns = document.querySelectorAll('.tab-btn');
  const tabPanels = document.querySelectorAll('.tab-panel');
  tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      tabBtns.forEach((b) => b.classList.remove('active'));
      tabPanels.forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      const target = document.getElementById('tab-' + btn.dataset.tab);
      if (target) target.classList.add('active');
    });
  });

  // Render SVG dependency graph with Dijkstra path highlighting
  function renderDependencyGraph(graphData) {
    const svg = document.getElementById('dependencyGraphSvg');
    if (!svg || !graphData || !graphData.nodes) return;
    while (svg.firstChild) svg.removeChild(svg.firstChild);

    const nodes = graphData.nodes;
    const edges = graphData.edges || [];
    const pathNodes = (graphData.shortest_path && graphData.shortest_path.path) || [];
    const pathPairs = new Set();
    for (let i = 0; i + 1 < pathNodes.length; i++) {
      pathPairs.add(pathNodes[i] + '->' + pathNodes[i + 1]);
    }

    const phaseCols = { warmup: 95, main: 375, cooldown: 720 };
    const groups = { warmup: [], main: [], cooldown: [] };
    nodes.forEach((n) => {
      const p = groups[n.phase] ? n.phase : 'main';
      groups[p].push(n);
    });

    const pos = {};
    Object.keys(groups).forEach((phase) => {
      const arr = groups[phase];
      const stepY = 270 / Math.max(1, arr.length + 1);
      arr.forEach((n, idx) => {
        const xJitter = phase === 'main' && n.category === 'Cardio' ? 145 : 0;
        pos[n.id] = { x: phaseCols[phase] + xJitter, y: 25 + stepY * (idx + 1), node: n };
      });
    });

    const slotColors = ['#17664e', '#c9a64d', '#5d84a6', '#8d6aa6', '#4a9e82'];
    const ns = 'http://www.w3.org/2000/svg';

    // Arrow marker
    const defs = document.createElementNS(ns, 'defs');
    const marker = document.createElementNS(ns, 'marker');
    marker.setAttribute('id', 'arrow');
    marker.setAttribute('markerWidth', '7');
    marker.setAttribute('markerHeight', '7');
    marker.setAttribute('refX', '14');
    marker.setAttribute('refY', '3.5');
    marker.setAttribute('orient', 'auto');
    const poly = document.createElementNS(ns, 'polygon');
    poly.setAttribute('points', '0 0, 7 3.5, 0 7');
    poly.setAttribute('fill', '#87968d');
    marker.appendChild(poly);
    defs.appendChild(marker);
    svg.appendChild(defs);

    // Draw edges
    edges.forEach((e) => {
      const a = pos[e.from];
      const b = pos[e.to];
      if (!a || !b) return;
      const isHighlight = pathPairs.has(e.from + '->' + e.to);
      const line = document.createElementNS(ns, 'line');
      line.setAttribute('x1', a.x);
      line.setAttribute('y1', a.y);
      line.setAttribute('x2', b.x);
      line.setAttribute('y2', b.y);
      line.setAttribute('stroke', isHighlight ? '#c9a64d' : 'rgba(128,150,138,0.45)');
      line.setAttribute('stroke-width', isHighlight ? '3' : '1.4');
      line.setAttribute('marker-end', 'url(#arrow)');
      svg.appendChild(line);

      const lbl = document.createElementNS(ns, 'text');
      lbl.setAttribute('x', (a.x + b.x) / 2);
      lbl.setAttribute('y', (a.y + b.y) / 2 - 4);
      lbl.setAttribute('font-size', '9');
      lbl.setAttribute('fill', isHighlight ? '#c9a64d' : '#75857d');
      lbl.textContent = e.weight + 'm';
      svg.appendChild(lbl);
    });

    // Draw nodes
    Object.values(pos).forEach(({ x, y, node }) => {
      const isOnPath = pathNodes.includes(node.id);
      const g = document.createElementNS(ns, 'g');
      const circle = document.createElementNS(ns, 'circle');
      circle.setAttribute('cx', x);
      circle.setAttribute('cy', y);
      circle.setAttribute('r', isOnPath ? '13' : '10');
      circle.setAttribute('fill', slotColors[node.color_slot % slotColors.length]);
      circle.setAttribute('stroke', isOnPath ? '#c9a64d' : '#fff');
      circle.setAttribute('stroke-width', isOnPath ? '3' : '1.5');
      g.appendChild(circle);

      const text = document.createElementNS(ns, 'text');
      text.setAttribute('x', x);
      text.setAttribute('y', y + 23);
      text.setAttribute('text-anchor', 'middle');
      text.setAttribute('font-size', '10');
      text.setAttribute('font-weight', '700');
      text.setAttribute('fill', 'currentColor');
      text.textContent = node.id.length > 20 ? node.id.slice(0, 18) + '…' : node.id;
      g.appendChild(text);
      svg.appendChild(g);
    });
  }

  renderDependencyGraph(window.__GRAPH_DATA__);

  async function fetchMath(params = {}) {
    const qs = new URLSearchParams(params).toString();
    const out = document.getElementById('mathResult');
    if (out) out.textContent = 'Computing live discrete math outputs…';
    const res = await fetch('/api/mathematics/demo' + (qs ? '?' + qs : ''));
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (out) out.textContent = JSON.stringify(data, null, 2);
    return data;
  }

  const demoBtn = document.getElementById('runMathDemoBtn');
  if (demoBtn) {
    demoBtn.addEventListener('click', async () => {
      try {
        await fetchMath();
        window.FitMatrix.toast('Live discrete math API recomputed.');
      } catch (err) {
        window.FitMatrix.toast(err.message, 'error');
      }
    });
  }

  const graphBtn = document.getElementById('recomputeGraphBtn');
  if (graphBtn) {
    graphBtn.addEventListener('click', async () => {
      const start_node = document.getElementById('graphStartSelect').value;
      const end_node = document.getElementById('graphEndSelect').value;
      try {
        const data = await fetchMath({ start_node, end_node });
        renderDependencyGraph(data.graph);
        const sp = data.graph.shortest_path;
        document.getElementById('graphDijkstraOut').textContent = sp ? `${sp.path.join(' → ')} (cost: ${sp.cost} min)` : 'No directed path';
        document.getElementById('graphBfsOut').textContent = (data.graph.bfs_order || []).join(' → ');
        document.getElementById('graphDfsOut').textContent = (data.graph.dfs_order || []).join(' → ');
        window.FitMatrix.toast('Graph path updated.');
      } catch (err) {
        window.FitMatrix.toast(err.message, 'error');
      }
    });
  }

  const bstBtn = document.getElementById('bstSearchBtn');
  if (bstBtn) {
    bstBtn.addEventListener('click', async () => {
      const search_minutes = document.getElementById('bstSearchInput').value;
      try {
        const data = await fetchMath({ search_minutes });
        const bst = data.trees.bst;
        document.getElementById('bstSearchOut').textContent =
          `${bst.search_found ? 'Found' : 'Not found'} (${bst.search_target_minutes} min) → ${(bst.matched_exercises || []).join(', ') || 'None'}`;
        window.FitMatrix.toast('BST search completed.');
      } catch (err) {
        window.FitMatrix.toast(err.message, 'error');
      }
    });
  }

  const countBtn = document.getElementById('recomputeCountingBtn');
  if (countBtn) {
    countBtn.addEventListener('click', async () => {
      const select_k = document.getElementById('countKInput').value;
      const weekly_sessions = document.getElementById('countWeeklyInput').value;
      try {
        const data = await fetchMath({ select_k, weekly_sessions });
        const c = data.counting;
        document.getElementById('combOut').textContent = c.combinations_C_n_k;
        document.getElementById('combFormula').textContent = c.combination_formula;
        document.getElementById('permOut').textContent = c.permutations_P_n_k;
        document.getElementById('permFormula').textContent = c.permutation_formula;
        document.getElementById('derangeOut').textContent = c.derangements_D_k;
        document.getElementById('derangeNote').textContent = c.derangement_explanation;
        document.getElementById('pigeonOut').textContent = c.pigeonhole.minimum_repeated_group_sessions;
        document.getElementById('pigeonNote').textContent = c.pigeonhole.explanation;
        document.getElementById('sampleCombosOut').textContent = (c.sample_combinations || []).map(x => `[${x.join(', ')}]`).join(' | ');
        window.FitMatrix.toast('Combinatorics updated.');
      } catch (err) {
        window.FitMatrix.toast(err.message, 'error');
      }
    });
  }

  const modBtn = document.getElementById('recomputeModBtn');
  if (modBtn) {
    modBtn.addEventListener('click', async () => {
      const strength_period = document.getElementById('modP1Input').value;
      const mobility_period = document.getElementById('modP2Input').value;
      const day_number = document.getElementById('modDayInput').value;
      try {
        const data = await fetchMath({ strength_period, mobility_period, day_number });
        const m = data.modular;
        const box = document.getElementById('modularSummaryBox');
        box.innerHTML = `
          <div class="list-row"><b>Euclidean GCD &amp; LCM</b><small>gcd = ${m.gcd} · lcm = ${m.lcm} days</small></div>
          <div class="list-row"><b>Extended Euclid (Bézout)</b><small>${m.extended_euclid.identity}</small></div>
          <div class="list-row"><b>Modular Inverse</b><small>${m.modular_inverse.explanation}</small></div>
          <div class="list-row"><b>Chinese Remainder Theorem</b><small>${m.crt.explanation} (Upcoming: ${(m.crt.upcoming_days || []).join(', ')})</small></div>
        `;
        const tbody = document.querySelector('#modScheduleTable tbody');
        tbody.innerHTML = (m.schedule_preview || []).slice(0, 7).map(r => `<tr><td>Day ${r.day}</td><td>${r.focus}</td></tr>`).join('');
        window.FitMatrix.toast('Modular cycle schedule updated.');
      } catch (err) {
        window.FitMatrix.toast(err.message, 'error');
      }
    });
  }
})();
