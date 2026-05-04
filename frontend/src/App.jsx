import React, { useState } from 'react';
import axios from 'axios';
import ForceGraph2D from 'react-force-graph-2d';
import './App.css';

// Mapping dictionary to convert language codes to full English names
const languageMap = {
  'en': 'Modern English',
  'enm': 'Middle English',
  'ang': 'Old English',
  'gem-pro': 'Proto-Germanic',
  'ine-pro': 'Proto-Indo-European',
  'la': 'Latin',
  'la-med': 'Medieval Latin',
  'es': 'Spanish',
  'fr': 'French',
  'it': 'Italian',
  'ro': 'Romanian'
};

function App() {
  const [wordOne, setWordOne] = useState('');
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  

  const handleCheck = async () => {
    if (!wordOne) return;
    setLoading(true);
    setError(null);

    try {
      const response = await axios.get(`http://localhost:8000/api/ancestry/en/${wordOne.toLowerCase()}`);
      setGraphData(response.data);
    } catch (err) {
      console.error(err);
      setError("No documented ancestry found or server error.");
      setGraphData({ nodes: [], links: [] });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container" style={{ padding: '20px', fontFamily: 'sans-serif' }}>
      <header>
        <h1>CognaTree</h1>
        <p>Deterministic Etymological Verification</p>
      </header>
      
      <main className="search-panel" style={{ marginBottom: '20px' }}>
        <input 
          type="text" 
          placeholder="Enter a word (e.g., night)" 
          value={wordOne}
          onChange={(e) => setWordOne(e.target.value)}
          style={{ padding: '10px', marginRight: '10px' }}
        />
        <button onClick={handleCheck} disabled={loading} style={{ padding: '10px' }}>
          {loading ? 'Searching...' : 'Trace Ancestry'}
        </button>
      </main>

      {error && <p style={{ color: 'red' }}>{error}</p>}

      <section className="graph-container" style={{ border: '1px solid #ccc', height: '600px', width: '100%' }}>
        {graphData.nodes.length > 0 ? (
          <ForceGraph2D
            graphData={graphData}
            dagMode="td" // Forces Top-Down vertical ordering
            dagLevelDistance={40
            } // Spaces out the vertical generations
            nodeLabel={(node) => languageMap[node.lang] || node.lang}
            
            // 1. Tooltip: Show ONLY the full English language name on hover
            nodeLabel={(node) => languageMap[node.lang] || node.lang}
            
            // 2. Custom Node Rendering: Draw the word permanently inside
            nodeCanvasObject={(node, ctx, globalScale) => {
              const label = node.word;
              const fontSize = 14 / globalScale;
              ctx.font = `bold ${fontSize}px Sans-Serif`;
              
              // Calculate text width to size the background circle/pill
              const textWidth = ctx.measureText(label).width;
              const radius = Math.max(textWidth / 2, fontSize) + (4 / globalScale);

              // Draw white background circle for readability
              ctx.beginPath();
              ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI, false);
              ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
              ctx.fill();

              // Draw colored border based on language code
              ctx.strokeStyle = node.color || '#333';
              ctx.lineWidth = 2 / globalScale;
              ctx.stroke();

              // Draw the actual text word in the center
              ctx.textAlign = 'center';
              ctx.textBaseline = 'middle';
              ctx.fillStyle = '#111'; // Dark text
              ctx.fillText(label, node.x, node.y);
            }}
            
            // Allow the graph to auto-assign colors based on language groups
            nodeAutoColorBy="lang"
            
            // Maintain template auditability on edge hover
            linkLabel={(link) => `Template: ${link.template}`}
            
            // 3. Make the directional arrows blue
            linkDirectionalArrowColor={() => "#0052cc"}
            linkDirectionalArrowLength={5}
            linkDirectionalArrowRelPos={1}
            linkColor={() => "#b3b3b3"} // Light gray connecting lines
          />
        ) : (
          <p style={{ padding: '20px' }}>Enter a word to map its diachronic ancestry.</p>
        )}
      </section>
    </div>
  );
}

export default App;