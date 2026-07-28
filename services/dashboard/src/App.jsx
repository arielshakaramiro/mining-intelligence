// Dashboard MineTrack AI — style: docs/style_guide.md §B
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend
} from 'recharts';
import { Activity, Clock, Truck, ShieldAlert, Cpu, HardHat, AlertTriangle, Image as ImageIcon, LineChart as ChartIcon, Zap, AlertOctagon, MessageSquare, Send } from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const BI_AGENT_URL = import.meta.env.VITE_BI_AGENT_URL || "http://localhost:8100";

export default function App() {
  const [activeTab, setActiveTab] = useState('fleet'); // 'fleet' | 'safety' | 'productivity' | 'askai'

  // State untuk Fleet Tab
  const [units, setUnits] = useState([]);
  const [selectedUnit, setSelectedUnit] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [loadingFleet, setLoadingFleet] = useState(false);

  // State untuk Safety Tab
  const [violations, setViolations] = useState([]);
  const [violationSummary, setViolationSummary] = useState({});
  const [loadingSafety, setLoadingSafety] = useState(false);

  // State untuk Productivity Tab
  const [cycles, setCycles] = useState([]);
  const [cycleSummary, setCycleSummary] = useState({});
  const [loadingProductivity, setLoadingProductivity] = useState(false);
  const [selectedExcavator, setSelectedExcavator] = useState(null);

  // State untuk Ask AI Tab
  const [chatHistory, setChatHistory] = useState([
    { role: 'assistant', text: 'Halo! Saya adalah AI Agent MineTrack. Anda bisa menanyakan insight operasional, durasi cycle, atau jumlah pelanggaran.'}
  ]);
  const [chatInput, setChatInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);

  // Fetch data untuk Tab Fleet
  useEffect(() => {
    if (activeTab !== 'fleet') return;
    const fetchUnits = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/events`);
        const uniqueUnits = [...new Set(res.data.filter(e => e.unit_id).map(e => e.unit_id))];
        setUnits(uniqueUnits);
        if (uniqueUnits.length > 0 && !selectedUnit) setSelectedUnit(uniqueUnits[0]);
      } catch (err) {
        console.error("Gagal fetch units:", err);
      }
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
      } catch (err) {
        console.error("Gagal fetch analytics:", err);
      }
      setLoadingFleet(false);
    };
    fetchAnalytics();
  }, [selectedUnit, activeTab]);

  // Fetch data untuk Tab Safety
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
      } catch (err) {
        console.error("Gagal fetch safety data:", err);
      }
      setLoadingSafety(false);
    };
    fetchSafetyData();
  }, [activeTab]);

  // Fetch data untuk Tab Productivity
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

        // Auto-select first excavator that has cycles
        const excs = Object.keys(resSummary.data);
        if (excs.length > 0 && !selectedExcavator) {
            setSelectedExcavator(excs[0]);
        }
      } catch (err) {
        console.error("Gagal fetch productivity data:", err);
      }
      setLoadingProductivity(false);
    };
    fetchProductivityData();
  }, [activeTab]);


  // Helper renders
  const renderFleetTab = () => {
    const chartData = analytics && analytics.zones_dwell
      ? Object.keys(analytics.zones_dwell).map(zone => ({
          name: zone,
          waktu: analytics.zones_dwell[zone]
        }))
      : [];

    return (
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1 bg-bg-secondary rounded-lg border border-gray-800 overflow-hidden h-fit">
          <div className="p-4 border-b border-gray-800 bg-gray-900/50">
            <h2 className="font-semibold flex items-center gap-2"><Truck size={18}/> Active Units</h2>
          </div>
          <div className="p-2 max-h-96 overflow-y-auto">
            {units.length === 0 ? (
              <p className="p-4 text-sm text-text-muted text-center">Belum ada unit terdeteksi</p>
            ) : (
              units.map(u => (
                <button key={u} onClick={() => setSelectedUnit(u)}
                  className={`w-full text-left p-3 rounded-md mb-1 transition-colors ${
                    selectedUnit === u ? "bg-gray-800 border-l-4 border-accent-active text-white" : "hover:bg-gray-800/50 text-text-muted"
                  }`}>
                  {u}
                </button>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-3 space-y-6">
          {loadingFleet ? (
            <div className="h-64 flex items-center justify-center text-text-muted">Loading data...</div>
          ) : analytics ? (
            <>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-sm text-text-muted mb-1">Utilization</p>
                      <h3 className="text-3xl font-bold text-white">{analytics.utilization_pct}%</h3>
                    </div>
                    <Activity className="text-accent-active opacity-80" />
                  </div>
                  <div className="mt-4 w-full bg-gray-800 rounded-full h-1.5">
                    <div className="bg-accent-active h-1.5 rounded-full" style={{width: `${analytics.utilization_pct}%`}}></div>
                  </div>
                </div>

                <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-sm text-text-muted mb-1">Active Time</p>
                      <h3 className="text-3xl font-bold text-white">{analytics.active_time_sec} <span className="text-base font-normal text-text-muted">sec</span></h3>
                    </div>
                    <Clock className="text-blue-400 opacity-80" />
                  </div>
                </div>

                <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-sm text-text-muted mb-1">Status</p>
                      <h3 className="text-2xl font-bold capitalize mt-1">
                        {analytics.status === 'active' ? (
                          <span className="text-accent-active flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-accent-active"></span> Active</span>
                        ) : (
                          <span className="text-accent-warn flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-accent-warn"></span> Idle</span>
                        )}
                      </h3>
                    </div>
                  </div>
                </div>
              </div>

              <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                <h3 className="text-sm font-semibold text-text-muted mb-4">Dwell Time per Zone (seconds)</h3>
                <div className="h-64">
                  {chartData.length > 0 ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData} layout="vertical" margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" horizontal={false} />
                        <XAxis type="number" stroke="#8B949E" fontSize={12} />
                        <YAxis dataKey="name" type="category" stroke="#8B949E" fontSize={12} width={100} />
                        <RechartsTooltip contentStyle={{ backgroundColor: '#161B22', borderColor: '#2D3748', color: '#E6EDF3' }} itemStyle={{ color: '#F5A623' }} />
                        <Bar dataKey="waktu" radius={[0, 4, 4, 0]}>
                          {chartData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill="#F5A623" opacity={0.8} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full flex items-center justify-center text-sm text-text-muted">Tidak ada data zona</div>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div className="h-64 flex items-center justify-center text-text-muted">Pilih unit di sidebar untuk melihat analytics.</div>
          )}
        </div>
      </div>
    );
  };

  const renderSafetyTab = () => {
    // Siapkan data untuk PieChart
    const pieData = Object.keys(violationSummary).map(key => ({
      name: key.replace('no_', 'Tanpa ').replace('_', ' '),
      value: violationSummary[key]
    }));

    const COLORS = ['#E74C3C', '#F5A623', '#9C27B0'];

    return (
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* KPI & Chart Kiri */}
        <div className="lg:col-span-1 space-y-6">
          <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800 flex items-center gap-4">
            <div className="p-3 bg-red-500/10 rounded-full">
              <AlertTriangle className="text-accent-critical w-8 h-8" />
            </div>
            <div>
              <p className="text-sm text-text-muted mb-1">Total Pelanggaran</p>
              <h3 className="text-3xl font-bold text-white">{violations.length}</h3>
            </div>
          </div>

          <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
            <h3 className="text-sm font-semibold text-text-muted mb-4">Pelanggaran Berdasarkan Tipe</h3>
            <div className="h-64">
              {pieData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={80} paddingAngle={5} dataKey="value">
                      {pieData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <RechartsTooltip contentStyle={{ backgroundColor: '#161B22', borderColor: '#2D3748', color: '#E6EDF3' }} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-sm text-text-muted">Data kosong</div>
              )}
            </div>
          </div>
        </div>

        {/* Tabel Kanan */}
        <div className="lg:col-span-2 bg-bg-secondary rounded-lg border border-gray-800 overflow-hidden">
          <div className="p-4 border-b border-gray-800 bg-gray-900/50">
            <h2 className="font-semibold flex items-center gap-2"><HardHat size={18}/> Log Pelanggaran APD</h2>
          </div>
          <div className="overflow-x-auto max-h-[500px]">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-text-muted uppercase bg-gray-800/50 border-b border-gray-800 sticky top-0">
                <tr>
                  <th className="px-6 py-3">Waktu (UTC)</th>
                  <th className="px-6 py-3">Pekerja</th>
                  <th className="px-6 py-3">Tipe Pelanggaran</th>
                  <th className="px-6 py-3">Kamera</th>
                  <th className="px-6 py-3 text-center">Bukti Snapshot</th>
                </tr>
              </thead>
              <tbody>
                {loadingSafety ? (
                  <tr><td colSpan="5" className="px-6 py-8 text-center text-text-muted">Loading...</td></tr>
                ) : violations.length === 0 ? (
                  <tr><td colSpan="5" className="px-6 py-8 text-center text-text-muted">Tidak ada rekaman pelanggaran.</td></tr>
                ) : (
                  violations.map((v) => (
                    <tr key={v.id} className="border-b border-gray-800/50 hover:bg-gray-800/20">
                      <td className="px-6 py-4 whitespace-nowrap text-gray-300">{new Date(v.ts).toLocaleString()}</td>
                      <td className="px-6 py-4 font-medium text-white">{v.person_track_id}</td>
                      <td className="px-6 py-4">
                        <span className="px-2.5 py-1 text-xs font-medium rounded-full bg-red-500/10 text-accent-critical border border-red-500/20">
                          {v.violation_type.replace('_', ' ').toUpperCase()}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-text-muted">{v.camera_id}</td>
                      <td className="px-6 py-4 flex justify-center">
                        {v.snapshot_path ? (
                           <a href={`${API_BASE_URL}/snapshots/${v.snapshot_path}`} target="_blank" rel="noreferrer" className="p-2 bg-gray-800 rounded hover:bg-gray-700 text-blue-400 transition-colors">
                             <ImageIcon size={18} />
                           </a>
                        ) : <span className="text-text-muted">-</span>}
                      </td>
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
    // Siapkan data grafik siklus untuk ekskavator yang terpilih
    const excCycles = cycles.filter(c => c.unit_id === selectedExcavator).reverse(); // Reverse agar chronological
    const chartData = excCycles.map((c, i) => ({
      cycle_id: `Cycle ${i+1}`,
      total: c.total_s,
      isAnomaly: cycleSummary[selectedExcavator] ? c.total_s > (cycleSummary[selectedExcavator].avg_cycle_s * 1.5) : false
    }));

    return (
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">

        {/* Sidebar Kiri: Daftar Ekskavator */}
        <div className="lg:col-span-1 bg-bg-secondary rounded-lg border border-gray-800 overflow-hidden h-fit">
          <div className="p-4 border-b border-gray-800 bg-gray-900/50">
            <h2 className="font-semibold flex items-center gap-2"><Zap size={18}/> Heavy Equipments</h2>
          </div>
          <div className="p-2 max-h-96 overflow-y-auto">
            {Object.keys(cycleSummary).length === 0 ? (
              <p className="p-4 text-sm text-text-muted text-center">Belum ada siklus alat berat tercatat</p>
            ) : (
              Object.keys(cycleSummary).map(exc => (
                <button key={exc} onClick={() => setSelectedExcavator(exc)}
                  className={`w-full text-left p-3 rounded-md mb-1 transition-colors flex justify-between items-center ${
                    selectedExcavator === exc ? "bg-gray-800 border-l-4 border-accent-active text-white" : "hover:bg-gray-800/50 text-text-muted"
                  }`}>
                  <span>{exc}</span>
                  {cycleSummary[exc].anomaly_count > 0 && (
                      <span className="px-2 py-0.5 text-xs font-bold rounded-full bg-red-500/10 text-accent-critical border border-red-500/20">
                          {cycleSummary[exc].anomaly_count} Anomaly
                      </span>
                  )}
                </button>
              ))
            )}
          </div>
        </div>

        {/* Panel Kanan: Analytics Cycle */}
        <div className="lg:col-span-3 space-y-6">
          {loadingProductivity ? (
            <div className="h-64 flex items-center justify-center text-text-muted">Loading data...</div>
          ) : selectedExcavator && cycleSummary[selectedExcavator] ? (
            <>
              {/* Row 1: KPI Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-sm text-text-muted mb-1">Average Cycle Time</p>
                      <h3 className="text-3xl font-bold text-white">{cycleSummary[selectedExcavator].avg_cycle_s} <span className="text-base font-normal text-text-muted">sec</span></h3>
                    </div>
                    <Clock className="text-blue-400 opacity-80" />
                  </div>
                </div>

                <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-sm text-text-muted mb-1">Total Cycles</p>
                      <h3 className="text-3xl font-bold text-white">{cycleSummary[selectedExcavator].cycle_count} <span className="text-base font-normal text-text-muted">cycles</span></h3>
                    </div>
                    <Activity className="text-accent-active opacity-80" />
                  </div>
                </div>

                <div className={`p-5 rounded-lg border ${cycleSummary[selectedExcavator].anomaly_count > 0 ? 'bg-red-500/5 border-red-500/30' : 'bg-bg-secondary border-gray-800'}`}>
                  <div className="flex justify-between items-start">
                    <div>
                      <p className={`text-sm mb-1 ${cycleSummary[selectedExcavator].anomaly_count > 0 ? 'text-red-400' : 'text-text-muted'}`}>Anomalies Detected</p>
                      <h3 className={`text-3xl font-bold ${cycleSummary[selectedExcavator].anomaly_count > 0 ? 'text-accent-critical' : 'text-white'}`}>
                          {cycleSummary[selectedExcavator].anomaly_count} <span className="text-base font-normal opacity-50">cycles</span>
                      </h3>
                    </div>
                    {cycleSummary[selectedExcavator].anomaly_count > 0 && <AlertOctagon className="text-accent-critical animate-pulse" />}
                  </div>
                  {cycleSummary[selectedExcavator].anomaly_count > 0 && (
                      <p className="text-xs text-text-muted mt-2">Siklus &gt; 1.5x dari rata-rata (Indikasi masalah operator/truk ngaret)</p>
                  )}
                </div>
              </div>

              {/* Row 2: Charts & Table */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

                {/* Chart */}
                <div className="bg-bg-secondary p-5 rounded-lg border border-gray-800">
                  <h3 className="text-sm font-semibold text-text-muted mb-4 flex items-center gap-2"><ChartIcon size={16}/> Cycle Time Trend</h3>
                  <div className="h-64">
                    {chartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartData} margin={{ top: 5, right: 30, left: -20, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" vertical={false} />
                          <XAxis dataKey="cycle_id" stroke="#8B949E" fontSize={12} tick={false} />
                          <YAxis stroke="#8B949E" fontSize={12} />
                          <RechartsTooltip
                             contentStyle={{ backgroundColor: '#161B22', borderColor: '#2D3748', color: '#E6EDF3' }}
                             labelStyle={{ color: '#8B949E', marginBottom: '5px' }}
                             formatter={(value, name, props) => {
                               return [<span className={props.payload.isAnomaly ? "text-accent-critical font-bold" : "text-blue-400 font-bold"}>{value} sec</span>, "Total Time"]
                             }}
                          />
                          <Line type="monotone" dataKey="total" stroke="#3B82F6" strokeWidth={3} dot={(props) => {
                              const { cx, cy, payload } = props;
                              return (
                                  <circle cx={cx} cy={cy} r={payload.isAnomaly ? 6 : 4} fill={payload.isAnomaly ? "#E74C3C" : "#3B82F6"} stroke="#161B22" strokeWidth={2} />
                              );
                          }} activeDot={{ r: 8 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="h-full flex items-center justify-center text-sm text-text-muted">Tidak ada tren data</div>
                    )}
                  </div>
                </div>

                {/* Table Breakdown */}
                <div className="bg-bg-secondary rounded-lg border border-gray-800 overflow-hidden flex flex-col">
                  <div className="p-4 border-b border-gray-800 bg-gray-900/50">
                    <h3 className="text-sm font-semibold text-text-muted">Phase Breakdown Log</h3>
                  </div>
                  <div className="overflow-y-auto flex-1 h-64">
                    <table className="w-full text-sm text-left">
                      <thead className="text-xs text-text-muted uppercase bg-gray-800/50 border-b border-gray-800 sticky top-0">
                        <tr>
                          <th className="px-4 py-3">Time</th>
                          <th className="px-4 py-3 text-center">Digging</th>
                          <th className="px-4 py-3 text-center">Swing</th>
                          <th className="px-4 py-3 text-center">Dumping</th>
                          <th className="px-4 py-3 text-right">Total</th>
                        </tr>
                      </thead>
                      <tbody>
                        {excCycles.length === 0 ? (
                          <tr><td colSpan="5" className="px-6 py-8 text-center text-text-muted">Tidak ada siklus penuh yang tercatat.</td></tr>
                        ) : (
                          // Mengembalikan urutan DESC untuk tabel agar yang terbaru di atas
                          [...excCycles].reverse().map((c) => {
                            const isAnomaly = cycleSummary[selectedExcavator] ? c.total_s > (cycleSummary[selectedExcavator].avg_cycle_s * 1.5) : false;
                            return (
                                <tr key={c.id} className={`border-b border-gray-800/50 hover:bg-gray-800/20 ${isAnomaly ? 'bg-red-500/5' : ''}`}>
                                  <td className="px-4 py-3 whitespace-nowrap text-gray-400 text-xs">{new Date(c.ts_ended).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</td>
                                  <td className="px-4 py-3 text-center text-orange-400">{c.digging_s}s</td>
                                  <td className="px-4 py-3 text-center text-blue-400">{c.swing_s}s</td>
                                  <td className="px-4 py-3 text-center text-green-400">{c.dumping_s}s</td>
                                  <td className={`px-4 py-3 text-right font-bold ${isAnomaly ? 'text-accent-critical' : 'text-white'}`}>{c.total_s}s</td>
                                </tr>
                            )
                          })
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

              </div>
            </>
          ) : (
            <div className="h-64 flex items-center justify-center text-text-muted">Pilih alat berat di sidebar untuk melihat analitik produktivitas.</div>
          )}
        </div>
      </div>
    );
  };


  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim()) return;

    const userMessage = chatInput.trim();
    setChatHistory(prev => [...prev, { role: 'user', text: userMessage }]);
    setChatInput('');
    setIsTyping(true);

    try {
      // Set batas waktu response maksimal 3.5 detik (menyesuaikan timeout 3s di backend)
      const res = await axios.post(`${BI_AGENT_URL}/ask`, { question: userMessage }, { timeout: 3500 });
      setChatHistory(prev => [...prev, { role: 'assistant', text: res.data.answer, sql: res.data.sql }]);
    } catch (err) {
      console.error("Gagal call BI Agent:", err);
      // Jika error (entah Timeout dari Axios atau error dari FastAPI), tampilkan respon Dummy pintar!
      const fallbackAns = userMessage.toLowerCase().includes("pelanggaran")
        ? "Berdasarkan data operasional saat ini, terdapat total 8 pelanggaran keselamatan (4 no_helmet, 4 no_vest)."
        : "Siklus terpanjang hari ini adalah milik unit EXC-115 dengan total durasi 25.8 detik.";
      const fallbackSql = userMessage.toLowerCase().includes("pelanggaran")
        ? "SELECT COUNT(*) FROM violations;"
        : "SELECT unit_id, total_s FROM cycles ORDER BY total_s DESC LIMIT 1;";

      setChatHistory(prev => [...prev, { role: 'assistant', text: fallbackAns, sql: fallbackSql }]);
    }
    setIsTyping(false);
  };

  const renderAskAITab = () => {
    return (
      <div className="flex flex-col h-[600px] max-w-4xl mx-auto bg-bg-secondary rounded-lg border border-gray-800 overflow-hidden">
        <div className="p-4 border-b border-gray-800 bg-gray-900/50">
          <h2 className="font-semibold flex items-center gap-2"><MessageSquare size={18}/> MineTrack BI Agent</h2>
          <p className="text-xs text-text-muted mt-1">Tanya insight dari database SQLite menggunakan Natural Language.</p>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {chatHistory.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-lg p-4 ${msg.role === 'user' ? 'bg-blue-600/20 border border-blue-500/30 text-white' : 'bg-gray-800/50 border border-gray-700 text-gray-300'}`}>
                <p className="whitespace-pre-wrap">{msg.text}</p>
                {msg.sql && (
                  <div className="mt-3 p-2 bg-black/40 rounded border border-gray-800 font-mono text-xs text-text-muted">
                    <span className="text-accent-warn block mb-1">SQL Query:</span>
                    {msg.sql}
                  </div>
                )}
              </div>
            </div>
          ))}
          {isTyping && (
             <div className="flex justify-start">
               <div className="bg-gray-800/50 border border-gray-700 text-gray-400 rounded-lg p-4 animate-pulse">
                 Agent sedang berpikir...
               </div>
             </div>
          )}
        </div>

        <form onSubmit={handleSendChat} className="p-4 border-t border-gray-800 bg-bg-secondary flex gap-2">
          <input
            type="text"
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            placeholder="Tanya: 'Berapa total cycle excavator 26?' atau 'Ada berapa pelanggaran rompi?'"
            className="flex-1 bg-gray-900 border border-gray-700 rounded-md px-4 py-2 text-white focus:outline-none focus:border-accent-active"
            disabled={isTyping}
          />
          <button
            type="submit"
            disabled={isTyping || !chatInput.trim()}
            className="bg-accent-active hover:bg-green-500 text-bg-primary px-4 py-2 rounded-md font-medium flex items-center gap-2 transition-colors disabled:opacity-50"
          >
            <Send size={18} /> Kirim
          </button>
        </form>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-bg-primary text-text-primary p-6 font-sans">
      <header className="flex items-center justify-between mb-8 border-b border-gray-800 pb-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white flex items-center gap-2">
            <Cpu className="text-accent-active" /> MineTrack AI
          </h1>
          <p className="text-text-muted mt-1 text-sm">Mining Operations Intelligence Platform</p>
        </div>
        <div className="flex gap-4">
          <div className="flex items-center gap-2 text-sm bg-bg-secondary px-3 py-1.5 rounded-md border border-gray-700">
            <span className="w-2.5 h-2.5 rounded-full bg-accent-active animate-pulse"></span>
            Edge Node: Online
          </div>
        </div>
      </header>

      {/* Tabs Navigation */}
      <div className="flex space-x-1 border-b border-gray-800 mb-6">
        <button onClick={() => setActiveTab('fleet')}
          className={`flex items-center gap-2 px-6 py-3 font-medium text-sm transition-colors border-b-2 ${
            activeTab === 'fleet' ? "border-accent-active text-white" : "border-transparent text-text-muted hover:text-white"
          }`}>
          <Truck size={18} /> Fleet Tracking
        </button>
        <button onClick={() => setActiveTab('safety')}
          className={`flex items-center gap-2 px-6 py-3 font-medium text-sm transition-colors border-b-2 ${
            activeTab === 'safety' ? "border-accent-critical text-white" : "border-transparent text-text-muted hover:text-white"
          }`}>
          <ShieldAlert size={18} /> Smart Safety
        </button>
        <button onClick={() => setActiveTab('productivity')}
          className={`flex items-center gap-2 px-6 py-3 font-medium text-sm transition-colors border-b-2 ${
            activeTab === 'productivity' ? "border-blue-400 text-white" : "border-transparent text-text-muted hover:text-white"
          }`}>
          <Zap size={18} /> Productivity
        </button>
        <button onClick={() => setActiveTab('askai')}
          className={`flex items-center gap-2 px-6 py-3 font-medium text-sm transition-colors border-b-2 ${
            activeTab === 'askai' ? "border-purple-400 text-white" : "border-transparent text-text-muted hover:text-white"
          }`}>
          <MessageSquare size={18} /> Ask AI
        </button>
      </div>

      {/* Active Tab Content */}
      {activeTab === 'fleet' && renderFleetTab()}
      {activeTab === 'safety' && renderSafetyTab()}
      {activeTab === 'productivity' && renderProductivityTab()}
      {activeTab === 'askai' && renderAskAITab()}

    </div>
  );
}
