// Dashboard MineTrack AI — Theme: Mining Futuristic Tech (HUD Cyberpunk)
import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend
} from 'recharts';
import { 
  Activity, Clock, Truck, ShieldAlert, Cpu, HardHat, AlertTriangle, 
  Image as ImageIcon, LineChart as ChartIcon, Zap, AlertOctagon, 
  MessageSquare, Send, Hexagon, TerminalSquare 
} from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const BI_AGENT_URL = import.meta.env.VITE_BI_AGENT_URL || "http://localhost:8100";

export default function App() {
  const [activeTab, setActiveTab] = useState('fleet'); // 'fleet' | 'safety' | 'productivity' | 'askai'

  // State
  const [units, setUnits] = useState([]);
  const [selectedUnit, setSelectedUnit] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [loadingFleet, setLoadingFleet] = useState(false);
  const [violations, setViolations] = useState([]);
  const [violationSummary, setViolationSummary] = useState({});
  const [loadingSafety, setLoadingSafety] = useState(false);
  const [cycles, setCycles] = useState([]);
  const [cycleSummary, setCycleSummary] = useState({});
  const [loadingProductivity, setLoadingProductivity] = useState(false);
  const [selectedExcavator, setSelectedExcavator] = useState(null);
  const [chatMessages, setChatMessages] = useState([
    { role: 'ai', content: 'Sistem Terhubung. BI Agent siap menganalisis data operasional dan SOP tambang.' }
  ]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  
  const chatEndRef = useRef(null);

  useEffect(() => {
    const fetchUnits = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/units`);
        if (res.data.units && res.data.units.length > 0) {
          setUnits(res.data.units);
          if (!selectedUnit) setSelectedUnit(res.data.units[0]);
        }
      } catch (err) { console.error("Gagal fetch units:", err); }
    };
    fetchUnits();
  }, [activeTab]);

  useEffect(() => {
    if (activeTab !== 'fleet' || !selectedUnit) return;
    const fetchAnalytics = async () => {
      setLoadingFleet(true);
      try {
        const res = await axios.get(`${API_BASE_URL}/analytics/utilization?unit_id=${selectedUnit}`);
        setAnalytics(res.data);
      } catch (err) { console.error(err); }
      setLoadingFleet(false);
    };
    fetchAnalytics();
  }, [selectedUnit, activeTab]);

  useEffect(() => {
    if (activeTab !== 'safety') return;
    const fetchSafetyData = async () => {
      setLoadingSafety(true);
      try {
        const [resList, resSummary] = await Promise.all([
          axios.get(`${API_BASE_URL}/violations`),
          axios.get(`${API_BASE_URL}/violations/summary`)
        ]);
        setViolations(resList.data);
        setViolationSummary(resSummary.data);
      } catch (err) { console.error(err); }
      setLoadingSafety(false);
    };
    fetchSafetyData();
  }, [activeTab]);

  useEffect(() => {
    if (activeTab !== 'productivity') return;
    const fetchProductivityData = async () => {
      setLoadingProductivity(true);
      try {
        const [resList, resSummary] = await Promise.all([
          axios.get(`${API_BASE_URL}/cycles`),
          axios.get(`${API_BASE_URL}/cycles/summary`)
        ]);
        setCycles(resList.data);
        setCycleSummary(resSummary.data);
        const excs = Object.keys(resSummary.data);
        if (excs.length > 0 && !selectedExcavator) setSelectedExcavator(excs[0]);
      } catch (err) { console.error(err); }
      setLoadingProductivity(false);
    };
    fetchProductivityData();
  }, [activeTab]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages]);

  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || chatLoading) return;
    const userMsg = chatInput.trim();
    setChatInput("");
    setChatMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setChatLoading(true);

    try {
      const res = await axios.post(`${BI_AGENT_URL}/ask`, { question: userMsg });
      setChatMessages(prev => [...prev, { role: 'ai', content: res.data.answer }]);
    } catch (err) {
      setChatMessages(prev => [...prev, { 
        role: 'error', 
        content: err.response?.data?.detail || "Koneksi ke Agent terputus."
      }]);
    }
    setChatLoading(false);
  };

  const renderFleetTab = () => {
    const chartData = analytics && analytics.zones_dwell
      ? Object.keys(analytics.zones_dwell).map(zone => ({ name: zone, waktu: analytics.zones_dwell[zone] }))
      : [];

    return (
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1 hud-panel h-fit">
          <div className="p-4 border-b border-gray-800 bg-gray-900/50">
            <h2 className="font-mono text-accent-active font-semibold flex items-center gap-2"><Truck size={18}/> ACTIVE UNITS</h2>
          </div>
          <div className="p-2 max-h-[500px] overflow-y-auto">
            {units.length === 0 ? (
              <p className="p-4 text-sm text-text-muted text-center font-mono">[NO_DATA]</p>
            ) : (
              units.map(u => (
                <button key={u} onClick={() => setSelectedUnit(u)}
                  className={`w-full text-left p-3 rounded-md mb-1 font-mono text-sm transition-all duration-300 ${
                    selectedUnit === u ? "bg-accent-active/10 border-l-2 border-accent-active text-accent-active shadow-[inset_0_0_10px_rgba(0,240,255,0.1)]" : "hover:bg-gray-800/50 text-text-muted hover:text-white"
                  }`}>
                  {u}
                </button>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-3 space-y-6">
          {loadingFleet ? (
            <div className="h-64 flex items-center justify-center font-mono text-accent-active animate-pulse">Establishing Uplink...</div>
          ) : analytics ? (
            <>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="hud-stat-box">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-mono tracking-widest text-text-muted mb-1">UTILIZATION</p>
                      <h3 className="text-3xl font-mono text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.5)]">{analytics.utilization_pct}%</h3>
                    </div>
                    <Activity className="text-accent-active shadow-neon opacity-80" />
                  </div>
                  <div className="mt-4 w-full bg-gray-900 rounded-full h-1 overflow-hidden border border-gray-800">
                    <div className="bg-accent-active h-1 rounded-full shadow-neon" style={{width: `${analytics.utilization_pct}%`}}></div>
                  </div>
                </div>

                <div className="hud-stat-box">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-mono tracking-widest text-text-muted mb-1">ACTIVE TIME</p>
                      <h3 className="text-3xl font-mono text-white">{analytics.active_time_sec} <span className="text-xs font-normal text-text-muted">SEC</span></h3>
                    </div>
                    <Clock className="text-cyan-400 opacity-80" />
                  </div>
                </div>

                <div className="hud-stat-box">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-mono tracking-widest text-text-muted mb-1">STATUS</p>
                      <h3 className="text-xl font-mono capitalize mt-2">
                        {analytics.status === 'active' ? (
                          <span className="text-accent-active drop-shadow-[0_0_5px_rgba(0,240,255,0.8)] flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-accent-active animate-ping"></span> ONLINE</span>
                        ) : (
                          <span className="text-accent-warn drop-shadow-[0_0_5px_rgba(250,204,21,0.8)] flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-accent-warn"></span> STANDBY</span>
                        )}
                      </h3>
                    </div>
                  </div>
                </div>
              </div>

              <div className="hud-panel p-5">
                <h3 className="text-xs font-mono tracking-widest text-text-muted mb-6">DWELL TIME BY ZONE (SEC)</h3>
                <div className="h-[300px]">
                  {chartData.length > 0 ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData} layout="vertical" margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" horizontal={false} opacity={0.5} />
                        <XAxis type="number" stroke="#8B949E" tick={{fontFamily: 'monospace', fontSize: 12}} />
                        <YAxis dataKey="name" type="category" stroke="#8B949E" width={100} tick={{fontFamily: 'monospace', fontSize: 12}} />
                        <RechartsTooltip 
                          contentStyle={{ backgroundColor: '#111114', borderColor: '#00F0FF', borderRadius: '8px', fontFamily: 'monospace' }} 
                          itemStyle={{ color: '#00F0FF' }}
                        />
                        <Bar dataKey="waktu" fill="#00F0FF" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full flex items-center justify-center font-mono text-text-muted">[NO_ZONE_DATA]</div>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div className="h-64 flex items-center justify-center font-mono text-text-muted">Pilih unit di sidebar untuk memuat telemetri.</div>
          )}
        </div>
      </div>
    );
  };

  const renderSafetyTab = () => {
    const pieData = Object.keys(violationSummary).map(key => ({
      name: key, value: violationSummary[key]
    }));
    const COLORS = ['#FF3366', '#FACC15', '#00F0FF', '#9B51E0'];

    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="hud-stat-box flex items-center gap-4 border-accent-critical/50">
            <div className="p-3 bg-accent-critical/10 border border-accent-critical/30 rounded-lg shadow-neon-critical">
              <ShieldAlert className="text-accent-critical w-8 h-8" />
            </div>
            <div>
              <p className="text-xs font-mono tracking-widest text-text-muted">CRITICAL INFRACTIONS</p>
              <h3 className="text-3xl font-mono text-white mt-1">{violations.length}</h3>
            </div>
          </div>
          
          <div className="md:col-span-2 hud-panel p-5 flex flex-col md:flex-row items-center">
            <div className="w-full md:w-1/2 h-32">
              {pieData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={pieData} cx="50%" cy="50%" innerRadius={30} outerRadius={50} paddingAngle={5} dataKey="value">
                      {pieData.map((entry, index) => <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />)}
                    </Pie>
                    <RechartsTooltip contentStyle={{ backgroundColor: '#111114', borderColor: '#374151', fontFamily: 'monospace' }} />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                 <div className="h-full flex items-center justify-center font-mono text-text-muted">[NO_INFRACTIONS]</div>
              )}
            </div>
            <div className="w-full md:w-1/2 mt-4 md:mt-0 font-mono text-sm space-y-2">
              {pieData.map((d, i) => (
                <div key={d.name} className="flex justify-between items-center border-b border-gray-800 pb-1">
                  <span className="flex items-center gap-2">
                    <span className="w-3 h-3 rounded-sm" style={{backgroundColor: COLORS[i % COLORS.length]}}></span>
                    <span className="uppercase">{d.name.replace('_', ' ')}</span>
                  </span>
                  <span className="font-bold">{d.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="hud-panel p-5">
          <h3 className="text-xs font-mono tracking-widest text-accent-critical mb-4 flex items-center gap-2"><AlertOctagon size={16}/> INCIDENT LOGS</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-sm">
              <thead className="text-text-muted border-b border-gray-800 bg-gray-900/30">
                <tr>
                  <th className="p-3 font-normal">TIMESTAMP</th>
                  <th className="p-3 font-normal">PERSON ID</th>
                  <th className="p-3 font-normal">TYPE</th>
                  <th className="p-3 font-normal">CAMERA</th>
                  <th className="p-3 font-normal">EVIDENCE</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800/50">
                {loadingSafety ? (
                  <tr><td colSpan="5" className="p-8 text-center text-accent-active animate-pulse">Syncing...</td></tr>
                ) : violations.length === 0 ? (
                  <tr><td colSpan="5" className="p-8 text-center text-text-muted">[NO_LOGS_FOUND]</td></tr>
                ) : (
                  violations.map((v) => (
                    <tr key={v.id} className="hover:bg-gray-800/30 transition-colors">
                      <td className="p-3 text-gray-400">{new Date(v.ts).toLocaleTimeString()}</td>
                      <td className="p-3 text-white">{v.person_track_id}</td>
                      <td className="p-3"><span className="px-2 py-1 bg-accent-critical/10 text-accent-critical border border-accent-critical/30 rounded-md text-xs">{v.violation_type}</span></td>
                      <td className="p-3 text-gray-400">{v.camera_id}</td>
                      <td className="p-3"><ImageIcon size={16} className="text-text-muted cursor-pointer hover:text-white" /></td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  };

  const renderProductivityTab = () => {
    let currentExData = null;
    let chartData = [];
    if (selectedExcavator && cycleSummary[selectedExcavator]) {
      currentExData = cycleSummary[selectedExcavator];
      chartData = cycles
        .filter(c => c.unit_id === selectedExcavator)
        .map((c, i) => ({
          name: `C${i+1}`,
          digging: c.digging_s,
          swing: c.swing_s,
          dumping: c.dumping_s,
          total: c.total_s
        }));
    }

    return (
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 hud-panel h-fit">
          <div className="p-4 border-b border-gray-800 bg-gray-900/50">
            <h2 className="font-mono text-accent-warn font-semibold flex items-center gap-2"><Hexagon size={18}/> EXCAVATOR LOG</h2>
          </div>
          <div className="p-2">
            {Object.keys(cycleSummary).length === 0 ? (
              <p className="p-4 text-sm text-text-muted text-center font-mono">[NO_DATA]</p>
            ) : (
              Object.keys(cycleSummary).map(exc => (
                <button key={exc} onClick={() => setSelectedExcavator(exc)}
                  className={`w-full flex justify-between items-center p-3 rounded-md mb-1 font-mono text-sm transition-all duration-300 ${
                    selectedExcavator === exc ? "bg-accent-warn/10 border-l-2 border-accent-warn text-accent-warn shadow-neon-warn" : "hover:bg-gray-800/50 text-text-muted hover:text-white"
                  }`}>
                  <span>{exc}</span>
                  <span className="text-xs px-2 py-1 bg-gray-800 rounded">{cycleSummary[exc].total_cycles} cycles</span>
                </button>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-6">
          {currentExData ? (
            <>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="hud-stat-box p-4">
                  <p className="text-[10px] font-mono text-text-muted mb-1">AVG CYCLE</p>
                  <p className="text-2xl font-mono text-white">{currentExData.avg_total_s.toFixed(1)}s</p>
                </div>
                <div className="hud-stat-box p-4 border-b-2 border-b-[#00A5FF]">
                  <p className="text-[10px] font-mono text-text-muted mb-1">AVG DIGGING</p>
                  <p className="text-2xl font-mono text-white">{currentExData.avg_digging_s.toFixed(1)}s</p>
                </div>
                <div className="hud-stat-box p-4 border-b-2 border-b-[#FFA028]">
                  <p className="text-[10px] font-mono text-text-muted mb-1">AVG SWING</p>
                  <p className="text-2xl font-mono text-white">{currentExData.avg_swing_s.toFixed(1)}s</p>
                </div>
                <div className="hud-stat-box p-4 border-b-2 border-b-[#71CC2E]">
                  <p className="text-[10px] font-mono text-text-muted mb-1">AVG DUMPING</p>
                  <p className="text-2xl font-mono text-white">{currentExData.avg_dumping_s.toFixed(1)}s</p>
                </div>
              </div>

              <div className="hud-panel p-5">
                <h3 className="text-xs font-mono tracking-widest text-text-muted mb-6 flex items-center gap-2"><ChartIcon size={16}/> CYCLE TIMELINE</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" vertical={false} opacity={0.5}/>
                      <XAxis dataKey="name" stroke="#8B949E" tick={{fontFamily: 'monospace', fontSize: 10}} />
                      <YAxis stroke="#8B949E" tick={{fontFamily: 'monospace', fontSize: 10}} />
                      <RechartsTooltip 
                        contentStyle={{ backgroundColor: '#111114', borderColor: '#FACC15', fontFamily: 'monospace' }}
                      />
                      <Legend wrapperStyle={{fontFamily: 'monospace', fontSize: '12px'}}/>
                      <Bar dataKey="digging" stackId="a" fill="#00A5FF" />
                      <Bar dataKey="swing" stackId="a" fill="#FFA028" />
                      <Bar dataKey="dumping" stackId="a" fill="#71CC2E" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </>
          ) : (
            <div className="hud-panel h-64 flex items-center justify-center font-mono text-text-muted border-dashed border-gray-700">
              [AWAITING_TELEMETRY]
            </div>
          )}
        </div>
      </div>
    );
  };

  const renderAskAITab = () => {
    return (
      <div className="max-w-4xl mx-auto hud-panel h-[70vh] flex flex-col border-accent-active/30">
        <div className="p-4 border-b border-gray-800 bg-gray-900/60 flex items-center justify-between">
          <h2 className="font-mono text-accent-active font-semibold flex items-center gap-2">
            <TerminalSquare size={18}/> HYBRID OMNI-AGENT
          </h2>
          <span className="px-2 py-1 bg-accent-active/10 text-accent-active text-[10px] font-mono border border-accent-active/20 rounded">SECURE ON-PREMISE</span>
        </div>
        
        <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#0B0B0E]">
          {chatMessages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-lg p-4 font-mono text-sm leading-relaxed ${
                msg.role === 'user' 
                  ? 'bg-gray-800 text-white border border-gray-700' 
                  : msg.role === 'error'
                  ? 'bg-accent-critical/10 text-accent-critical border border-accent-critical/30 shadow-neon-critical'
                  : 'bg-bg-panel text-cyan-50 border border-cyan-900/50 shadow-[0_0_15px_rgba(0,240,255,0.05)]'
              }`}>
                {msg.content}
              </div>
            </div>
          ))}
          {chatLoading && (
            <div className="flex justify-start">
              <div className="bg-bg-panel text-accent-active border border-cyan-900/50 rounded-lg p-4 font-mono text-sm flex items-center gap-2">
                <Zap size={14} className="animate-pulse" /> Processing Query...
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        <div className="p-4 border-t border-gray-800 bg-gray-900/40">
          <form onSubmit={handleSendChat} className="flex gap-3">
            <input 
              type="text" 
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Query database or safety protocols..."
              className="flex-1 bg-[#050505] border border-gray-700 text-white rounded-lg px-4 py-3 font-mono text-sm focus:outline-none focus:border-accent-active focus:ring-1 focus:ring-accent-active transition-all"
              disabled={chatLoading}
            />
            <button 
              type="submit" 
              disabled={chatLoading || !chatInput.trim()}
              className="bg-accent-active/20 text-accent-active border border-accent-active hover:bg-accent-active hover:text-black hover:shadow-neon px-6 py-2 rounded-lg font-mono transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              <Send size={18} /> EXEC
            </button>
          </form>
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen">
      <nav className="bg-bg-secondary/80 backdrop-blur-lg border-b border-gray-800 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-accent-warn rounded-md flex items-center justify-center shadow-neon-warn">
                <HardHat className="text-black w-5 h-5" />
              </div>
              <span className="font-mono font-bold text-xl tracking-tight text-white">
                MINE<span className="text-accent-warn">TRACK</span> <span className="text-xs px-1.5 py-0.5 border border-gray-700 rounded text-gray-400 align-top">OS v1.0</span>
              </span>
            </div>
            <div className="flex items-center gap-2">
               <span className="flex items-center gap-2 text-xs font-mono text-accent-active border border-accent-active/30 bg-accent-active/5 px-3 py-1.5 rounded-full shadow-neon">
                 <Cpu size={12} className="animate-pulse" /> EDGE NODE ONLINE
               </span>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-wrap gap-3 mb-8">
          <button onClick={() => setActiveTab('fleet')} className={`hud-button ${activeTab === 'fleet' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <Activity size={16} /> Telemetry
          </button>
          <button onClick={() => setActiveTab('productivity')} className={`hud-button ${activeTab === 'productivity' ? 'hud-button-active border-accent-warn text-accent-warn shadow-neon-warn' : 'hud-button-inactive'}`}>
            <ChartIcon size={16} /> Cycles
          </button>
          <button onClick={() => setActiveTab('safety')} className={`hud-button ${activeTab === 'safety' ? 'hud-button-active border-accent-critical text-accent-critical shadow-neon-critical' : 'hud-button-inactive'}`}>
            <ShieldAlert size={16} /> Compliance
          </button>
          <button onClick={() => setActiveTab('askai')} className={`hud-button ${activeTab === 'askai' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <MessageSquare size={16} /> Omni-Agent
          </button>
        </div>

        <div className="animate-in fade-in duration-500">
          {activeTab === 'fleet' && renderFleetTab()}
          {activeTab === 'safety' && renderSafetyTab()}
          {activeTab === 'productivity' && renderProductivityTab()}
          {activeTab === 'askai' && renderAskAITab()}
        </div>
      </main>
    </div>
  );
}
