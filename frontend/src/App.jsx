import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import * as d3 from 'd3';
import './App.css';

const languageMap = {
  'en': 'English', 'fr': 'French', 'de': 'German', 'it': 'Italian',
  'es': 'Spanish', 'ro': 'Romanian', 'nl': 'Dutch', 
};

const languageOptions = Object.entries(languageMap).sort((a, b) => a[1].localeCompare(b[1]));

const ROOT_FILL    = '#c4a0e8';
const DEFAULT_FILL = '#f5f4f7';
const TEXT_COLOR   = '#1a1625';
const STROKE_COLOR = '#e0dce6';
const LINK_COLOR   = '#c9c3d4';
const ARROW_COLOR  = '#a78bce';
const FONT_SIZE    = 13;
const PX           = 14;
const PY           = 7;
const V_GAP        = 110;
const H_GAP        = 160;


function estimateTextWidth(text) {
  return (text ? text.length : 0) * FONT_SIZE * 0.62;
}

function buildHierarchy(graphData) {
  if (!graphData || !graphData.nodes || graphData.nodes.length === 0) return null;

  const nodeMap = {};
  graphData.nodes.forEach(n => {
    nodeMap[n.id] = { ...n, children: [] };
  });

  const hasParent = new Set();
  graphData.links.forEach(l => {
    const srcId = typeof l.source === 'object' ? l.source.id : l.source;
    const tgtId = typeof l.target === 'object' ? l.target.id : l.target;
    if (nodeMap[srcId] && nodeMap[tgtId]) {
      nodeMap[srcId].children.push(nodeMap[tgtId]);
      hasParent.add(tgtId);
    }
  });

  const roots = graphData.nodes.filter(n => !hasParent.has(n.id));
  if (roots.length === 0) return null;
  if (roots.length === 1) return d3.hierarchy(nodeMap[roots[0].id]);

  return d3.hierarchy({
    id: '__root__', word: '', lang: '',
    children: roots.map(r => nodeMap[r.id])
  });
}

function EtymologyTree({ graphData }) {
  const svgRef  = useRef(null);
  const wrapRef = useRef(null);

  const render = useCallback(() => {
    if (!svgRef.current || !wrapRef.current) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll('*').remove();

    const root = buildHierarchy(graphData);
    if (!root) return;

    root.each(d => {
      const tw    = estimateTextWidth(d.data.word);
      d._pillW    = Math.max(tw + PX * 2, 60);
      d._pillH    = FONT_SIZE + PY * 2;
    });

    const treeLayout = d3.tree()
      .nodeSize([H_GAP, V_GAP])
      .separation((a, b) => a.parent === b.parent ? 1 : 1.3);

    treeLayout(root);

    // Find bounds (excluding synthetic root)
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    root.each(d => {
      if (d.data.id === '__root__') return;
      if (d.x < minX) minX = d.x;
      if (d.x > maxX) maxX = d.x;
      if (d.y < minY) minY = d.y;
      if (d.y > maxY) maxY = d.y;
    });

    const PAD  = 60;
    const cW   = wrapRef.current.clientWidth || 600;
    const svgW = Math.max(maxX - minX + H_GAP * 2, cW);
    const svgH = maxY - minY + V_GAP * 2 + PAD + 20;

    const offsetX = svgW / 2 - (minX + maxX) / 2;
    const offsetY = PAD - minY;

    svg.attr('width', svgW).attr('height', svgH);

    const ARROW_SIZE = 8;
    svg.append('defs')
      .append('marker')
        .attr('id', 'arr')
        .attr('viewBox', `0 -${ARROW_SIZE / 2} ${ARROW_SIZE} ${ARROW_SIZE}`)
        .attr('refX', 0)         
        .attr('refY', 0)
        .attr('markerWidth', ARROW_SIZE)
        .attr('markerHeight', ARROW_SIZE)
        .attr('orient', 'auto')
      .append('path')
        .attr('d', `M0,-${ARROW_SIZE / 2}L${ARROW_SIZE},0L0,${ARROW_SIZE / 2}Z`)
        .attr('fill', ARROW_COLOR);

    const gNodes = svg.append('g');
    const gLinks = svg.append('g');

    const visibleLinks = root.links().filter(
      l => l.source.data.id !== '__root__' && l.target.data.id !== '__root__'
    );

    const ARROW_PULLBACK = ARROW_SIZE + 5;

    gLinks.selectAll('.link')
      .data(visibleLinks)
      .join('path')
        .attr('class', 'link')
        .attr('fill', 'none')
        .attr('stroke', LINK_COLOR)
        .attr('stroke-width', 1.5)
        .attr('marker-end', 'url(#arr)')
        .attr('d', l => {
          const sx = l.source.x + offsetX;
          const sy = l.source.y + offsetY + l.source._pillH / 2 + 26;
          const tx = l.target.x + offsetX;
          // stop the line just above the pill, then pullback for arrowhead
          const ty = l.target.y + offsetY - l.target._pillH / 2 - ARROW_PULLBACK;
          const my = (sy + ty) / 2;
          return `M${sx},${sy} C${sx},${my} ${tx},${my} ${tx},${ty}`;
        });

    // Nodes
    const visibleNodes = root.descendants().filter(d => d.data.id !== '__root__');
    const isRoot = d => !d.parent || d.parent.data.id === '__root__';

    const node = gNodes.selectAll('.node')
      .data(visibleNodes)
      .join('g')
        .attr('class', 'node')
        .attr('transform', d => `translate(${d.x + offsetX},${d.y + offsetY})`);

    node.append('rect')
      .attr('rx', 20)
      .attr('ry', 20)
      .attr('x', d => -d._pillW / 2)
      .attr('y', d => -d._pillH / 2)
      .attr('width',  d => d._pillW)
      .attr('height', d => d._pillH)
      .attr('fill',   d => isRoot(d) ? ROOT_FILL : DEFAULT_FILL)
      .attr('stroke', STROKE_COLOR)
      .attr('stroke-width', 1);

    node.append('text')
      .attr('text-anchor', 'middle')
      .attr('dominant-baseline', 'middle')
      .style('font', `bold ${FONT_SIZE}px system-ui, sans-serif`)
      .style('fill', TEXT_COLOR)
      .style('pointer-events', 'none')
      .text(d => d.data.word || '');

    node.append('text')
      .attr('text-anchor', 'middle')
      .attr('y', d => d._pillH / 2 + 16)
      .style('font', '10px system-ui, sans-serif')
      .style('fill', '#9b8fac')
      .style('pointer-events', 'none')
      .text(d => languageMap[d.data.lang] || d.data.lang || '');

  }, [graphData]);

  useEffect(() => { render(); }, [render]);

  useEffect(() => {
    if (!wrapRef.current) return;
    const ro = new ResizeObserver(render);
    ro.observe(wrapRef.current);
    return () => ro.disconnect();
  }, [render]);

  return (
    <div ref={wrapRef} style={{ width: '100%', height: '100%', overflow: 'auto' }}>
      <svg ref={svgRef} style={{ display: 'block' }} />
    </div>
  );
}

function DisambigList({ word, senses, onSelect }) {
  return (
    <div style={{ marginTop: '14px', padding: '12px', border: '1px solid var(--accent-border)', borderRadius: '8px', background: 'var(--accent-bg)' }}>
      <h4 style={{ margin: '0 0 8px', color: 'var(--text-h)', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
        Pick a meaning for <em>{word}</em>
      </h4>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0, maxHeight: '240px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '5px' }}>
        {senses.map(s => (
          <li key={s.uid}>
            <button onClick={() => onSelect(s.uid)} style={{
              textAlign: 'left', width: '100%', padding: '8px 10px',
              cursor: 'pointer', background: 'var(--bg)', color: 'var(--text)',
              border: '1px solid var(--border)', borderRadius: '6px',
              display: 'flex', flexDirection: 'column', gap: '2px',
              fontSize: '12px', fontFamily: 'inherit'
            }}>
              <div>
                <strong style={{ color: 'var(--text-h)' }}>{s.word}</strong>
                {(s.pos_list || s.pos) && (
                  <span style={{ background: 'var(--border)', color: 'var(--text-h)', padding: '1px 5px', borderRadius: '3px', fontSize: '0.72em', marginLeft: '6px', textTransform: 'uppercase' }}>
                    {s.pos_list ? s.pos_list.join(', ') : s.pos}
                  </span>
                )}
              </div>
              <span style={{ color: 'var(--text)', lineHeight: 1.4 }}>
                {s.def_list?.[0] ?? s.definition ?? 'No definition available'}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function App() {
  const [mode, setMode]           = useState('dual');
  const [langA, setLangA]         = useState('en');
  const [wordA, setWordA]         = useState('');
  const [langB, setLangB]         = useState('fr');
  const [wordB, setWordB]         = useState('');
  const [sensesA, setSensesA]     = useState([]);
  const [sensesB, setSensesB]     = useState([]);
  const [uidA, setUidA]           = useState(null);
  const [uidB, setUidB]           = useState(null);
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState(null);

  const resetResults = () => {
    setSensesA([]); setSensesB([]);
    setUidA(null);  setUidB(null);
    setGraphData({ nodes: [], links: [] });
  };

  const handleModeChange = (nextMode) => {
    setMode(nextMode);
    setError(null);
    resetResults();
  };

  const handleCheck = async () => {
    if (!wordA.trim()) { setError('Please enter a word to trace.'); return; }
    if (mode === 'dual' && !wordB.trim()) { setError('Please enter both words to compare.'); return; }

    setLoading(true); setError(null);
    resetResults();
    try {
      if (mode === 'single') {
        const resA = await axios.get(`${import.meta.env.VITE_API_URL}/api/senses/${langA}/${wordA.trim()}`);
        const avA = resA.data.senses;
        if (avA.length === 1) handleSelectA(avA[0].uid); else setSensesA(avA);
        return;
      }

      const [resA, resB] = await Promise.all([
        axios.get(`${import.meta.env.VITE_API_URL}/api/senses/${langA}/${wordA.trim()}`),
        axios.get(`${import.meta.env.VITE_API_URL}/api/senses/${langB}/${wordB.trim()}`)
      ]);
      const avA = resA.data.senses, avB = resB.data.senses;
      const nextUidA = avA.length === 1 ? avA[0].uid : null;
      const nextUidB = avB.length === 1 ? avB[0].uid : null;

      if (nextUidA) setUidA(nextUidA); else setSensesA(avA);
      if (nextUidB) setUidB(nextUidB); else setSensesB(avB);
      if (nextUidA && nextUidB) fetchDualGraph(nextUidA, nextUidB);
    } catch {
      setError(mode === 'single' ? 'This word was not found in the database.' : 'One or both words were not found in the database.');
    } finally {
      setLoading(false);
    }
  };

  const fetchDualGraph = useCallback(async (a, b) => {
    setLoading(true);
    try {
      const res = await axios.get(`${import.meta.env.VITE_API_URL}/api/compare/by-uid`, {
        params: { uid1: a, uid2: b }
      });
      setGraphData(res.data);
      setSensesA([]); setSensesB([]);
    } catch {
      setError('No shared historical ancestry found between these specific meanings.');
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchSingleGraph = useCallback(async (uid) => {
    setLoading(true);
    try {
      const res = await axios.get(`${import.meta.env.VITE_API_URL}/api/ancestry/by-uid`, {
        params: { uid }
      });
      setGraphData(res.data);
      setSensesA([]); setSensesB([]);
    } catch {
      setError('No documented ancestry found for this specific meaning.');
    } finally {
      setLoading(false);
    }
  }, []);

  const handleSelectA = (uid) => {
    setUidA(uid);
    if (mode === 'single') {
      fetchSingleGraph(uid);
    } else if (uidB) {
      fetchDualGraph(uid, uidB);
    }
  };

  const handleSelectB = (uid) => {
    setUidB(uid);
    if (uidA) fetchDualGraph(uidA, uid);
  };


  const inputStyle = {
    padding: '8px 10px', width: '100%', boxSizing: 'border-box',
    borderRadius: '6px', border: '1px solid var(--border)',
    background: 'var(--bg)', color: 'var(--text-h)',
    fontSize: '13px', fontFamily: 'inherit'
  };

  return (
    <div style={{
      display: 'flex', gap: '20px', padding: '20px',
      height: '100vh', boxSizing: 'border-box',
      fontFamily: 'system-ui, sans-serif'
    }}>
      {/* Sidebar */}
      <div style={{ width: '300px', flexShrink: 0, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '12px' }}>
        <div>
          <h1 style={{ margin: '0 0 2px', fontSize: '22px', fontWeight: '600', color: 'var(--text-h)' }}>CognaTree</h1>
          <p style={{ margin: 0, fontSize: '12px', color: 'var(--text)' }}>Dual comparison and single-word ancestry tracker</p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
          <button type="button" onClick={() => handleModeChange('dual')} style={{
            padding: '8px', cursor: 'pointer',
            background: mode === 'dual' ? '#7c3aed' : 'var(--bg)',
            color: mode === 'dual' ? 'white' : 'var(--text-h)',
            border: '1px solid var(--border)', borderRadius: '6px',
            fontSize: '12px', fontWeight: '600', fontFamily: 'inherit'
          }}>
            Dual mode
          </button>
          <button type="button" onClick={() => handleModeChange('single')} style={{
            padding: '8px', cursor: 'pointer',
            background: mode === 'single' ? '#7c3aed' : 'var(--bg)',
            color: mode === 'single' ? 'white' : 'var(--text-h)',
            border: '1px solid var(--border)', borderRadius: '6px',
            fontSize: '12px', fontWeight: '600', fontFamily: 'inherit'
          }}>
            Single ancestry
          </button>
        </div>

        <div style={{ border: '1px solid var(--border)', borderRadius: '8px', padding: '10px', display: 'flex', flexDirection: 'column', gap: '7px' }}>
          <span style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--text)' }}>Word A</span>
          <select value={langA} onChange={e => setLangA(e.target.value)} style={inputStyle}>
            {languageOptions.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
          </select>
          <input type="text" placeholder="e.g. bank" value={wordA}
            onChange={e => setWordA(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleCheck()}
            style={inputStyle} />
        </div>

        {mode === 'dual' && (
          <div style={{ border: '1px solid var(--border)', borderRadius: '8px', padding: '10px', display: 'flex', flexDirection: 'column', gap: '7px' }}>
            <span style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--text)' }}>Word B</span>
            <select value={langB} onChange={e => setLangB(e.target.value)} style={inputStyle}>
              {languageOptions.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
            <input type="text" placeholder="e.g. banque" value={wordB}
              onChange={e => setWordB(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleCheck()}
              style={inputStyle} />
          </div>
        )}

        <button onClick={handleCheck} disabled={loading} style={{
          padding: '9px', cursor: loading ? 'not-allowed' : 'pointer',
          background: loading ? 'var(--border)' : '#7c3aed',
          color: 'white', fontWeight: '600', border: 'none',
          borderRadius: '6px', fontSize: '13px', fontFamily: 'inherit'
        }}>
          {loading ? 'Analysing...' : (mode === 'single' ? 'Trace Ancestry' : 'Find Intersection')}
        </button>

        {error && (
          <p style={{ margin: 0, color: '#d9534f', fontSize: '12px', fontWeight: '600' }}>{error}</p>
        )}

        {sensesA.length > 1 && !uidA && <DisambigList word={wordA} senses={sensesA} onSelect={handleSelectA} />}
        {mode === 'dual' && sensesB.length > 1 && !uidB && <DisambigList word={wordB} senses={sensesB} onSelect={handleSelectB} />}
      </div>

      {/* Graph panel */}
      <div style={{
        flex: 1, border: '1px solid var(--border)', borderRadius: '10px',
        background: 'var(--bg)', overflow: 'hidden',
        display: 'flex', alignItems: 'center', justifyContent: 'center'
      }}>
        {graphData.nodes.length > 0
          ? <EtymologyTree graphData={graphData} />
          : <p style={{ color: 'var(--text)', fontSize: '13px', margin: 0 }}>
              {mode === 'single' ? 'Enter one word to trace its ancestry.' : 'Enter two words to map their shared intersection.'}
            </p>
        }
      </div>
    </div>
  );
}

export default App;
