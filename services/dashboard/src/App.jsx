// Dashboard MineTrack AI — Theme: Mining Futuristic Tech (HUD Cyberpunk)
import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend
} from 'recharts';
import {
  Activity, Clock, Truck, ShieldAlert, Cpu, HardHat, AlertTriangle,
  Image as ImageIcon, LineChart as ChartIcon, Zap, AlertOctagon,
  MessageSquare, Send, Hexagon, TerminalSquare, Video, CheckCircle,
  UploadCloud, FileVideo, Loader
} from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const BI_AGENT_URL = import.meta.env.VITE_BI_AGENT_URL || "http://localhost:8100";

export default function App() {
  const [activeTab, setActiveTab] = useState('live'); // 'live' | 'fleet' | 'safety' | 'productivity' | 'askai'
  const [lang, setLang] = useState('en'); // 'id' | 'en'

  // Kamus Penjelasan Fungsi Bisnis (Dua Bahasa)
  const DESCRIPTIONS = {
    "tracking": {
      "id": "FLEET TRACKING: AI mendeteksi dan memberi ID unik pada setiap alat berat yang lewat. Fungsinya menggantikan GPS mahal untuk menghitung waktu aktif (utilization) dan posisi alat secara otomatis dari CCTV.",
      "en": "FLEET TRACKING: AI detects and assigns a unique ID to passing heavy equipment. It replaces expensive GPS systems by automatically calculating active time (utilization) and positions via CCTV."
    },
    "ppe": {
      "id": "PPE COMPLIANCE: AI memindai pekerja untuk memastikan mereka memakai Alat Pelindung Diri (Helm & Rompi). Sistem mencatat waktu & bukti foto untuk laporan audit Keselamatan dan Kesehatan Kerja (K3).",
      "en": "PPE COMPLIANCE: AI scans workers to ensure they are wearing Personal Protective Equipment (Hardhats & Vests). The system records timestamps & photo evidence for Health, Safety, and Environment (HSE) audits."
    },
    "phase_rule": {
      "id": "PHASE DETECTION (RULE-BASED): Menebak apa yang sedang dilakukan Ekskavator menggunakan aturan geometri sederhana. Ringan di komputer Edge, namun akurasinya kurang maksimal pada skenario kompleks.",
      "en": "PHASE DETECTION (RULE-BASED): Guesses excavator current activity using simple geometry rules. Very lightweight for Edge computers, but lacks maximum accuracy in complex scenarios."
    },
    "phase": {
      "id": "PHASE DETECTION (MACHINE LEARNING): Menggunakan Model Deep Learning khusus untuk mendeteksi gerakan (Confidence Score). Sangat penting bagi manajer tambang mengukur efisiensi 'Cycle Time' pengisian truk.",
      "en": "PHASE DETECTION (MACHINE LEARNING): Uses a custom Deep Learning model to detect precise movement (via Confidence Score). Crucial for mine managers to measure truck-loading 'Cycle Time' efficiency."
    },
    "telemetry": {
      "id": "FLEET TELEMETRY: Dasbor utama untuk memantau utilisasi (waktu aktif vs menganggur) seluruh armada secara real-time. Data murni ditarik dari hasil analisis Computer Vision di lapangan.",
      "en": "FLEET TELEMETRY: The main dashboard to monitor real-time utilization (active vs idle time) for the entire fleet. Data is purely extracted from Computer Vision analytics on-site."
    },
    "cycles": {
      "id": "PRODUCTIVITY CYCLES: Melacak waktu 'Loading' ekskavator. Jika waktu siklus melebihi ambang batas rata-rata, sistem mendeteksinya sebagai ANOMALI yang perlu diinvestigasi (masalah mesin/operator).",
      "en": "PRODUCTIVITY CYCLES: Tracks excavator 'Loading' times. If a cycle duration exceeds the average threshold, the system flags it as an ANOMALY requiring investigation (machine/operator issues)."
    },
    "compliance": {
      "id": "SAFETY COMPLIANCE: Rangkuman log pelanggaran keamanan (Helm & Rompi). Membantu petugas K3 memberikan tindakan disiplin yang berbasis data dan bukti valid (tanpa harus memantau monitor 24/7).",
      "en": "SAFETY COMPLIANCE: Summary of safety violation logs (Hardhats & Vests). Empowers HSE officers to take data-driven disciplinary actions backed by solid photo evidence (no 24/7 manual monitoring needed)."
    },
    "omniagent": {
      "id": "HYBRID OMNI-AGENT: Karyawan AI Anda. Tanyakan data kuantitatif (seperti performa) dan AI akan menggunakan SQL secara lokal. Tanyakan aturan perusahaan, dan AI akan membaca PDF Standar Operasional (RAG). 100% Offline.",
      "en": "HYBRID OMNI-AGENT: Your AI Employee. Ask for quantitative data (performance) and it writes SQL locally. Ask for corporate rules, and it reads Standard Operating Procedures via RAG. 100% Offline & Private."
    }
  };

  // State
  const [availableFeeds, setAvailableFeeds] = useState([]);
  const [selectedFeed, setSelectedFeed] = useState('phase');
  const [liveEvents, setLiveEvents] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null); // URL gambar untuk Modal HUD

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

  // State untuk Upload & Processing (Task 23)
  const [uploadFile, setUploadFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [jobStatus, setJobStatus] = useState(null); // { status, progress_pct, current_frame, total_frames }
  const [uploadError, setUploadError] = useState("");
  // State untuk modul selektif saat upload (4 modul)
  const [uploadModules, setUploadModules] = useState({
    fleet: true,
    phase_ml: true,
    phase_rule: false,
    ppe: false
  });
  const [resetting, setResetting] = useState(false);
  const fileInputRef = useRef(null);
  const pollRef = useRef(null);

  const chatEndRef = useRef(null);

  // Ambil daftar feed live (hanya yang file video-nya sudah ter-render di server).
  // Dipanggil saat load awal DAN setiap kali job upload selesai agar feed baru muncul.
  const fetchFeeds = async () => {
    try {
      const res = await axios.get(`${API_BASE_URL}/live/feeds`);
      setAvailableFeeds(res.data);
    } catch (err) { console.error("Gagal fetch feeds:", err); }
  };

  useEffect(() => {
    fetchFeeds();
  }, []);

  // Polling events dummy untuk memberi kesan "live ticker" (Opsi B)
  useEffect(() => {
    if (activeTab !== 'live') return;
    let interval = setInterval(async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/events`);
        // Ambil 30 event terbaru untuk ticker agar bisa discroll
        setLiveEvents(res.data.slice(0, 30));
      } catch (err) {}
    }, 2000);
    return () => clearInterval(interval);
  }, [activeTab]);

  useEffect(() => {
    const fetchUnits = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/units`);
        // Simpan sebagai array objek utuh agar bisa difilter tipe kendaraannya
        const fetchedUnits = Array.isArray(res.data) ? res.data : (res.data.units || []);

        if (fetchedUnits.length > 0) {
          setUnits(fetchedUnits);
          // Auto-select unit pertama jika belum ada
          if (!selectedUnit) setSelectedUnit(fetchedUnits[0].unit_id);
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

  // --- Upload & Processing Handlers (Task 23) ---
  const handleFileSelect = (file) => {
    if (!file) return;
    if (!file.type.startsWith('video/')) {
      setUploadError("File harus berupa video (mp4/mov/avi).");
      return;
    }
    setUploadError("");
    setUploadFile(file);
    setJobStatus(null);
  };

  const startProcessing = async () => {
    if (!uploadFile) return;
    setUploadError("");
    const formData = new FormData();
    formData.append("file", uploadFile);
    // Tambahkan flag 4 modul yang dipilih
    formData.append("run_fleet", uploadModules.fleet);
    formData.append("run_phase_ml", uploadModules.phase_ml);
    formData.append("run_phase_rule", uploadModules.phase_rule);
    formData.append("run_ppe", uploadModules.ppe);

    try {
      setJobStatus({ status: "uploading", progress_pct: 0, current_frame: 0, total_frames: 0 });
      const res = await axios.post(`${API_BASE_URL}/jobs/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      const jobId = res.data.job_id;
      // Mulai polling status
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = setInterval(async () => {
        try {
          const st = await axios.get(`${API_BASE_URL}/jobs/status/${jobId}`);
          setJobStatus(st.data);
          if (st.data.status === "completed" || st.data.status === "failed") {
            clearInterval(pollRef.current);
            // Refetch daftar feed: video hasil render baru kini tersedia di server
            if (st.data.status === "completed") fetchFeeds();
          }
        } catch (e) {}
      }, 1500);
    } catch (err) {
      setUploadError(err.response?.data?.detail || "Gagal mengunggah video.");
      setJobStatus(null);
    }
  };

  const resetUpload = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    setUploadFile(null);
    setJobStatus(null);
    setUploadError("");
  };

  const resetSystem = async () => {
    if (!window.confirm(lang === 'id'
      ? "Yakin ingin FACTORY RESET? Semua data & video hasil akan dihapus."
      : "Are you sure you want to FACTORY RESET? All data & rendered videos will be deleted.")) return;
    setResetting(true);
    try {
      await axios.post(`${API_BASE_URL}/system/reset`);
      resetUpload();
      // Kosongkan state dashboard di frontend
      setUnits([]); setSelectedUnit(null); setAnalytics(null);
      setViolations([]); setViolationSummary({});
      setCycles([]); setCycleSummary({}); setSelectedExcavator(null);
      setAvailableFeeds([]); setLiveEvents([]);
    } catch (e) {
      setUploadError("Gagal reset sistem.");
    }
    setResetting(false);
  };

  // Bersihkan interval polling saat komponen unmount
  useEffect(() => () => { if (pollRef.current) clearInterval(pollRef.current); }, []);

  const renderUploadTab = () => {
    const isProcessing = jobStatus && ["uploading", "queued", "processing", "rendering_fleet", "rendering_phase_ml", "rendering_phase_rule", "rendering_ppe"].includes(jobStatus.status);
    const isDone = jobStatus && jobStatus.status === "completed";
    const isFailed = jobStatus && jobStatus.status === "failed";

    const statusLabels = {
      uploading: lang === 'id' ? "MENGUNGGAH VIDEO..." : "UPLOADING VIDEO...",
      queued: lang === 'id' ? "MASUK ANTREAN..." : "QUEUED...",
      processing: lang === 'id' ? "MEMPROSES AI PIPELINE (DATA)..." : "PROCESSING AI PIPELINE (DATA)...",
      rendering_fleet: lang === 'id' ? "MERENDER VISUAL FLEET TRACKING..." : "RENDERING FLEET TRACKING VISUALS...",
      rendering_phase_ml: lang === 'id' ? "MERENDER VISUAL FASE (ML)..." : "RENDERING PHASE VISUALS (ML)...",
      rendering_phase_rule: lang === 'id' ? "MERENDER VISUAL FASE (RULE)..." : "RENDERING PHASE VISUALS (RULE)...",
      rendering_ppe: lang === 'id' ? "MERENDER VISUAL K3 (PPE)..." : "RENDERING PPE VISUALS...",
    };

    return (
      <div className="space-y-4 max-w-4xl mx-auto">
        {/* Info Module */}
        <div className="text-[11px] font-mono text-text-muted bg-bg-panel p-3 border-l-2 border-accent-base">
          <span className="text-accent-base font-bold">INFO MODULE: </span>
          {lang === 'id'
            ? "UPLOAD & AUTO-PROCESS: Unggah rekaman video CCTV tambang. Sistem AI akan otomatis menganalisis (deteksi alat berat, fase kerja, & pelanggaran K3), lalu menyimpan hasilnya ke database untuk ditampilkan di dashboard. Pemrosesan berjalan asinkron di server."
            : "UPLOAD & AUTO-PROCESS: Upload mining CCTV footage. The AI system automatically analyzes it (equipment detection, work phases, & safety violations), then stores results into the database for dashboard display. Processing runs asynchronously on the server."}
        </div>

        <div className="hud-panel p-8">
          {!jobStatus ? (
            <>
              {/* --- STATE 1: Drag & Drop Zone --- */}
              <div
                onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                onDragLeave={(e) => { e.preventDefault(); setIsDragging(false); }}
                onDrop={(e) => {
                  e.preventDefault();
                  setIsDragging(false);
                  handleFileSelect(e.dataTransfer.files[0]);
                }}
                onClick={() => fileInputRef.current?.click()}
                className={`border-2 border-dashed p-12 flex flex-col items-center justify-center gap-4 cursor-pointer transition-all duration-300 ${
                  isDragging ? "border-accent-base bg-accent-base/10 shadow-neon" : "border-accent-dim hover:border-accent-mid"
                }`}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={(e) => handleFileSelect(e.target.files[0])}
                  accept="video/*"
                  className="hidden"
                />
                {uploadFile ? (
                  <>
                    <FileVideo size={48} className="text-accent-base" />
                    <p className="font-mono text-accent-base text-sm">{uploadFile.name}</p>
                    <p className="font-mono text-text-muted text-xs">{(uploadFile.size / (1024 * 1024)).toFixed(1)} MB — {lang === 'id' ? 'Siap diproses' : 'Ready to process'}</p>
                  </>
                ) : (
                  <>
                    <UploadCloud size={48} className="text-accent-mid" />
                    <p className="font-mono text-text-primary text-sm">{lang === 'id' ? "SERET & LEPAS VIDEO DI SINI" : "DRAG & DROP VIDEO HERE"}</p>
                    <p className="font-mono text-text-muted text-xs">{lang === 'id' ? "atau klik untuk memilih file (.mp4)" : "or click to browse (.mp4)"}</p>
                  </>
                )}
              </div>

              {/* --- STATE 1.5: Module Selection (4 Modul) --- */}
              {uploadFile && (
                <div className="mt-6 font-mono text-sm">
                  <p className="text-accent-base mb-1 text-xs tracking-widest">{lang === 'id' ? "PILIH MODUL ANALISIS:" : "SELECT ANALYSIS MODULES:"}</p>
                  <p className="text-text-muted mb-3 text-[10px]">{lang === 'id' ? "Centang sesuai isi video. Alat berat → Fleet + Phase. Pekerja → Fleet + PPE." : "Check based on video content. Heavy equipment → Fleet + Phase. Workers → Fleet + PPE."}</p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {[
                      { key: 'fleet', icon: <Truck size={14}/>, label: 'Fleet Tracking', color: '#00F0FF' },
                      { key: 'phase_ml', icon: <Hexagon size={14}/>, label: 'Excavator Phase (ML)', color: '#00F0FF' },
                      { key: 'phase_rule', icon: <ChartIcon size={14}/>, label: 'Excavator Phase (Rule)', color: '#7C5CFF' },
                      { key: 'ppe', icon: <ShieldAlert size={14}/>, label: 'Worker PPE Compliance', color: '#FF3366' },
                    ].map(mod => {
                      const on = uploadModules[mod.key];
                      return (
                        <label key={mod.key}
                          className="flex items-center p-3 border cursor-pointer transition-colors"
                          style={{
                            borderColor: on ? mod.color : '#00F0FF26',
                            backgroundColor: on ? `${mod.color}1A` : 'transparent'
                          }}>
                          <input type="checkbox" className="hidden"
                            checked={on}
                            onChange={(e) => setUploadModules(p => ({...p, [mod.key]: e.target.checked}))}
                          />
                          <span className="w-4 h-4 mr-3 border flex justify-center items-center text-bg-primary font-bold"
                            style={{ borderColor: on ? mod.color : '#00F0FF26', backgroundColor: on ? mod.color : 'transparent' }}>
                            {on && "✓"}
                          </span>
                          <span className="flex items-center gap-2" style={{ color: on ? '#fff' : '#94A3B8' }}>
                            {mod.icon} {mod.label}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              )}
            </>
          ) : (
            // --- STATE 2: Processing Console ---
            <div className="font-mono">
              <div className="flex items-center gap-3 mb-6">
                {isProcessing && <Loader size={20} className="text-accent-base animate-spin" />}
                {isDone && <CheckCircle size={20} className="text-accent-base" />}
                {isFailed && <AlertOctagon size={20} className="text-[#FF3366]" />}
                <h3 className={`text-sm tracking-widest ${isFailed ? 'text-[#FF3366]' : 'text-accent-base'}`}>
                  {isDone ? (lang === 'id' ? "PEMROSESAN SELESAI - DATA TERSIMPAN" : "PROCESSING COMPLETE - DATA INGESTED")
                    : isFailed ? (lang === 'id' ? "PEMROSESAN GAGAL" : "PROCESSING FAILED")
                    : statusLabels[jobStatus.status]}
                </h3>
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-bg-primary border border-accent-dim h-6 relative overflow-hidden mb-2">
                <div
                  className={`h-full transition-all duration-500 ${isFailed ? 'bg-[#FF3366]/40' : 'bg-accent-base/40'}`}
                  style={{ width: `${jobStatus.progress_pct || 0}%` }}
                ></div>
                <div className="absolute inset-0 flex items-center justify-center text-xs text-white font-bold">
                  {jobStatus.progress_pct || 0}%
                </div>
              </div>

              {/* Frame Counter */}
              <div className="flex justify-between text-[11px] text-text-muted mb-6">
                <span>FRAME: {jobStatus.current_frame || 0} / {jobStatus.total_frames || '?'}</span>
                <span className="text-accent-base">{isProcessing ? 'ANALYZING...' : jobStatus.status?.toUpperCase()}</span>
              </div>

              {isFailed && (
                <p className="text-[#FF3366] text-xs mb-4">ERROR: {jobStatus.error || "Unknown error"}</p>
              )}

              {/* Actions */}
              <div className="flex gap-3">
                {isDone && (
                  <button onClick={() => setActiveTab('fleet')} className="hud-button hud-button-active">
                    <Activity size={16} /> {lang === 'id' ? "LIHAT HASIL" : "VIEW RESULTS"}
                  </button>
                )}
                {(isDone || isFailed) && (
                  <button onClick={resetUpload} className="hud-button hud-button-inactive">
                    <UploadCloud size={16} /> {lang === 'id' ? "UNGGAH LAGI" : "UPLOAD ANOTHER"}
                  </button>
                )}
              </div>
            </div>
          )}

          {uploadError && <p className="text-[#FF3366] text-xs font-mono mt-3">! {uploadError}</p>}

          {/* Tombol Execute (hanya saat file dipilih & belum diproses) */}
          {uploadFile && !jobStatus && (
            <div className="flex gap-3 mt-6">
              <button
                onClick={startProcessing}
                disabled={!Object.values(uploadModules).some(Boolean)}
                className="hud-button hud-button-active flex-1 justify-center disabled:opacity-40 disabled:cursor-not-allowed">
                <Zap size={16} /> {lang === 'id' ? "MULAI PROSES AI" : "EXECUTE AI PROCESSING"}
              </button>
              <button onClick={resetUpload} className="hud-button hud-button-inactive">
                {lang === 'id' ? "BATAL" : "CANCEL"}
              </button>
            </div>
          )}
        </div>

        {/* Factory Reset Zone */}
        <div className="hud-panel p-4 border-[#FF3366]/30 flex items-center justify-between">
          <div className="font-mono">
            <p className="text-[#FF3366] text-xs tracking-widest flex items-center gap-2"><AlertTriangle size={14}/> DANGER ZONE</p>
            <p className="text-text-muted text-[10px] mt-1">
              {lang === 'id' ? "Hapus semua data database & video hasil render untuk memulai demo dari nol." : "Wipe all database data & rendered videos to start a fresh demo."}
            </p>
          </div>
          <button
            onClick={resetSystem}
            disabled={resetting}
            className="hud-button border-[#FF3366]/50 text-[#FF3366] hover:bg-[#FF3366]/10 disabled:opacity-40">
            {resetting ? <Loader size={16} className="animate-spin" /> : <AlertOctagon size={16} />}
            {lang === 'id' ? "FACTORY RESET" : "FACTORY RESET"}
          </button>
        </div>
      </div>
    );
  };

  const renderLiveTab = () => {
    return (
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Panel Kiri: Live Feed Video */}
        <div className="lg:col-span-3 space-y-4">
          <div className="flex flex-col bg-bg-secondary p-3 border border-accent-dim gap-3">
            <div className="flex justify-between items-center">
              <div className="flex gap-4">
                {availableFeeds.map(f => (
                  <button
                    key={f.id}
                    onClick={() => setSelectedFeed(f.id)}
                    className={`px-3 py-1 text-xs font-mono border transition-colors ${
                      selectedFeed === f.id ? "bg-accent-dim text-accent-base border-accent-base" : "border-accent-dim text-text-muted hover:border-accent-mid"
                    }`}
                  >
                    {f.label.toUpperCase()}
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-[#FF3366] animate-pulse"></span>
                <span className="text-xs font-mono text-[#FF3366]">REC</span>
              </div>
            </div>
            {/* Teks Penjelasan Awam */}
            <div className="text-[11px] font-mono text-text-muted bg-bg-primary p-2 border-l-2 border-accent-base">
              <span className="text-accent-base font-bold">INFO MODULE: </span>
              {DESCRIPTIONS[selectedFeed]?.[lang] || "Loading..."}
            </div>
          </div>

          <div className="hud-panel p-1 relative group bg-black">
            {/* Sudut crosshair HUD */}
            <div className="absolute top-4 left-4 w-6 h-6 border-t-2 border-l-2 border-accent-base z-10 pointer-events-none"></div>
            <div className="absolute top-4 right-4 w-6 h-6 border-t-2 border-r-2 border-accent-base z-10 pointer-events-none"></div>
            <div className="absolute bottom-4 left-4 w-6 h-6 border-b-2 border-l-2 border-accent-base z-10 pointer-events-none"></div>
            <div className="absolute bottom-4 right-4 w-6 h-6 border-b-2 border-r-2 border-accent-base z-10 pointer-events-none"></div>

            {/* Teks HUD Overlay */}
            <div className="absolute top-6 left-12 text-accent-base font-mono text-xs z-10 opacity-70 pointer-events-none">CAM-01 / SECTOR-7G</div>
            <div className="absolute bottom-6 right-12 text-accent-base font-mono text-xs z-10 opacity-70 pointer-events-none">{new Date().toISOString().replace('T', ' ').substring(0, 19)}</div>
            <div className="absolute top-6 right-12 bg-black/50 text-text-muted px-2 py-1 text-[10px] font-mono border border-gray-800 z-10 pointer-events-none">SIMULATED FEED</div>

            {/* Video Player (HTTP Range) */}
            <video
              key={selectedFeed} // memaksa reload saat feed ganti
              controls
              autoPlay
              muted
              loop
              className="w-full aspect-video object-cover opacity-90 filter contrast-125"
            >
              <source src={`${API_BASE_URL}/live/stream/${selectedFeed}`} type="video/mp4" />
              Your browser does not support the video tag.
            </video>
          </div>
        </div>

        {/* Panel Kanan: Event Ticker (Opsi B) */}
        <div className="lg:col-span-1 hud-panel h-[600px] flex flex-col">
          <div className="p-4 border-b border-accent-dim bg-accent-dim/10">
            <h2 className="font-mono text-accent-base font-semibold flex items-center gap-2 text-sm"><Activity size={16}/> LIVE EVENT LOGS</h2>
          </div>
          <div className="flex-1 p-3 overflow-y-auto flex flex-col gap-2">
            {liveEvents.length === 0 ? (
              <div className="text-center text-text-muted text-xs font-mono mt-10 animate-pulse">Waiting for events...</div>
            ) : (
              liveEvents.map((ev, i) => (
                <div key={ev.id || i} className="p-2 border border-accent-dim/50 bg-black/40 text-[10px] font-mono animate-in slide-in-from-right-2">
                  <div className="text-text-muted flex justify-between">
                    <span>{new Date(ev.ts).toLocaleTimeString()}</span>
                    <span className="text-accent-base opacity-70">{ev.source}</span>
                  </div>
                  <div className="mt-1 flex items-start gap-2">
                    {ev.event_type.includes('violation') ? (
                       <ShieldAlert size={12} className="text-[#FF3366] shrink-0 mt-0.5" />
                    ) : ev.event_type.includes('phase') ? (
                       <Hexagon size={12} className="text-accent-base shrink-0 mt-0.5" />
                    ) : (
                       <CheckCircle size={12} className="text-accent-mid shrink-0 mt-0.5" />
                    )}
                    <div>
                      <span className="text-white font-bold">{ev.event_type.toUpperCase()}</span>
                      <div className="text-accent-base/80 truncate w-40">{ev.unit_id || 'UNKNOWN'}</div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    );
  };

  const renderFleetTab = () => {
    const chartData = analytics && analytics.zones_dwell
      ? Object.keys(analytics.zones_dwell).map(zone => ({ name: zone, waktu: analytics.zones_dwell[zone] }))
      : [];

    // Pengelompokan Unit berdasarkan Tipe
    const groupedUnits = units.reduce((acc, unit) => {
      const type = unit.unit_type || 'unclassified';
      if (!acc[type]) acc[type] = [];
      acc[type].push(unit);
      return acc;
    }, {});

    return (
      <div className="space-y-4">
        {/* Info Module */}
        <div className="text-[11px] font-mono text-text-muted bg-bg-panel p-3 border-l-2 border-accent-base">
          <span className="text-accent-base font-bold">INFO MODULE: </span>
          {DESCRIPTIONS["telemetry"][lang]}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <div className="lg:col-span-1 hud-panel h-[600px] flex flex-col">
            <div className="p-4 border-b border-accent-dim bg-accent-dim/10">
              <h2 className="font-mono text-accent-base font-semibold flex items-center gap-2 text-sm"><Truck size={16}/> ACTIVE UNITS</h2>
            </div>
            <div className="flex-1 p-2 overflow-y-auto">
              {units.length === 0 ? (
                <p className="p-4 text-sm text-text-muted text-center font-mono animate-pulse">[SCANNING_AREA]</p>
              ) : (
                Object.keys(groupedUnits).sort().map(type => (
                  <div key={type} className="mb-4">
                    <div className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 border-b border-gray-800 pb-1 flex items-center gap-2">
                       {type === 'excavator' ? <Hexagon size={12}/> : type === 'person' ? <HardHat size={12}/> : <Truck size={12}/>}
                       {type.replace('_', ' ')} ({groupedUnits[type].length})
                    </div>
                    {groupedUnits[type].map(u => {
                      const isExcavator = u.unit_type === 'excavator';
                      const isPerson = u.unit_type === 'person';
                      return (
                        <button key={u.unit_id} onClick={() => setSelectedUnit(u.unit_id)}
                          className={`w-full text-left p-2 rounded mb-1 font-mono text-xs transition-all duration-300 flex justify-between items-center ${
                            selectedUnit === u.unit_id ? "bg-accent-dim border-l-2 border-accent-base text-accent-base" : "hover:bg-accent-dim/30 text-text-muted hover:text-white"
                          }`}>
                          <span className="truncate w-32">{u.label || u.unit_id}</span>
                          <span className="flex gap-1">
                             {isExcavator && <span title="Has Cycle Data" className="text-accent-base"><ChartIcon size={12}/></span>}
                             {isPerson && <span title="Has Compliance Log" className="text-[#FF3366]"><ShieldAlert size={12}/></span>}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="lg:col-span-3 space-y-6">
          {loadingFleet ? (
            <div className="h-64 flex items-center justify-center font-mono text-accent-base animate-pulse">Establishing Uplink...</div>
          ) : analytics ? (
            <>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="hud-stat-box">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-mono tracking-widest text-text-muted mb-1">UTILIZATION</p>
                      <h3 className="text-3xl font-mono text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.5)]">{analytics.utilization_pct}%</h3>
                    </div>
                    <Activity className="text-accent-base shadow-neon opacity-80" />
                  </div>
                  <div className="mt-4 w-full bg-gray-900 rounded-full h-1 overflow-hidden border border-gray-800">
                    <div className="bg-accent-base h-1 rounded-full shadow-neon" style={{width: `${analytics.utilization_pct}%`}}></div>
                  </div>
                </div>

                <div className="hud-stat-box">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-mono tracking-widest text-text-muted mb-1">ACTIVE TIME</p>
                      <h3 className="text-3xl font-mono text-white">{analytics.active_time_sec} <span className="text-xs font-normal text-text-muted">SEC</span></h3>
                    </div>
                    <Clock className="accent-base opacity-80" />
                  </div>
                </div>

                <div className="hud-stat-box">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-mono tracking-widest text-text-muted mb-1">STATUS</p>
                      <h3 className="text-xl font-mono capitalize mt-2">
                        {analytics.status === 'active' ? (
                          <span className="text-accent-base drop-shadow-[0_0_5px_rgba(0,240,255,0.8)] flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-accent-base animate-ping"></span> ONLINE</span>
                        ) : (
                          <span className="text-accent-base drop-shadow-[0_0_5px_rgba(250,204,21,0.8)] flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-accent-base"></span> STANDBY</span>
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
      </div>
    );
  };

  const renderSafetyTab = () => {
    const pieData = Object.keys(violationSummary).map(key => ({
      name: key, value: violationSummary[key]
    }));
    // Palet neon sci-fi kontras: Cyan, Violet, Magenta, Mint, Amber
    const COLORS = ['#00F0FF', '#7C5CFF', '#FF2E97', '#00FF9C', '#FFB800'];

    return (
      <div className="space-y-6">
        {/* Info Module */}
        <div className="text-[11px] font-mono text-text-muted bg-bg-panel p-3 border-l-2 border-accent-base">
          <span className="text-accent-base font-bold">INFO MODULE: </span>
          {DESCRIPTIONS["compliance"][lang]}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="hud-stat-box flex items-center gap-4 border-accent-base/50">
            <div className="p-3 bg-accent-base/10 border border-accent-base/30 rounded-lg shadow-neon-critical">
              <ShieldAlert className="text-accent-base w-8 h-8" />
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
          <h3 className="text-xs font-mono tracking-widest text-accent-base mb-4 flex items-center gap-2"><AlertOctagon size={16}/> INCIDENT LOGS</h3>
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
                  <tr><td colSpan="5" className="p-8 text-center text-accent-base animate-pulse">Syncing...</td></tr>
                ) : violations.length === 0 ? (
                  <tr><td colSpan="5" className="p-8 text-center text-text-muted">[NO_LOGS_FOUND]</td></tr>
                ) : (
                  violations.map((v) => (
                    <tr key={v.id} className="hover:bg-gray-800/30 transition-colors">
                      <td className="p-3 text-gray-400">{new Date(v.ts).toLocaleTimeString()}</td>
                      <td className="p-3 text-white">{v.person_track_id}</td>
                      <td className="p-3"><span className="px-2 py-1 bg-accent-base/10 text-accent-base border border-accent-base/30 rounded-md text-xs">{v.violation_type}</span></td>
                      <td className="p-3 text-gray-400">{v.camera_id}</td>
                      <td className="p-3">
                        <button onClick={() => setSelectedEvidence(`${API_BASE_URL}/snapshots/${v.snapshot_path}`)} className="text-text-muted hover:text-accent-base transition-colors flex items-center gap-1">
                          <ImageIcon size={16} /> <span className="text-[10px]">VIEW</span>
                        </button>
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
      <div className="space-y-4">
        {/* Info Module */}
        <div className="text-[11px] font-mono text-text-muted bg-bg-panel p-3 border-l-2 border-accent-base">
          <span className="text-accent-base font-bold">INFO MODULE: </span>
          {DESCRIPTIONS["cycles"][lang]}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 hud-panel h-fit">
          <div className="p-4 border-b border-gray-800 bg-gray-900/50">
            <h2 className="font-mono text-accent-base font-semibold flex items-center gap-2"><Hexagon size={18}/> EXCAVATOR LOG</h2>
          </div>
          <div className="p-2">
            {Object.keys(cycleSummary).length === 0 ? (
              <p className="p-4 text-sm text-text-muted text-center font-mono">[NO_DATA]</p>
            ) : (
              Object.keys(cycleSummary).map(exc => (
                <button key={exc} onClick={() => setSelectedExcavator(exc)}
                  className={`w-full flex justify-between items-center p-3 rounded-md mb-1 font-mono text-sm transition-all duration-300 ${
                    selectedExcavator === exc ? "bg-accent-base/10 border-l-2 border-accent-base text-accent-base shadow-neon-warn" : "hover:bg-gray-800/50 text-text-muted hover:text-white"
                  }`}>
                  <span>{exc}</span>
                  <span className="text-xs px-2 py-1 bg-gray-800 rounded">{cycleSummary[exc].cycle_count} cycles</span>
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
                  <p className="text-2xl font-mono text-white">{(currentExData.avg_cycle_s ?? 0).toFixed(1)}s</p>
                </div>
                <div className="hud-stat-box p-4 border-b-2 border-b-[#00FF9C]">
                  <p className="text-[10px] font-mono text-text-muted mb-1">MIN CYCLE</p>
                  <p className="text-2xl font-mono text-white">{(currentExData.min_cycle_s ?? 0).toFixed(1)}s</p>
                </div>
                <div className="hud-stat-box p-4 border-b-2 border-b-[#7C5CFF]">
                  <p className="text-[10px] font-mono text-text-muted mb-1">MAX CYCLE</p>
                  <p className="text-2xl font-mono text-white">{(currentExData.max_cycle_s ?? 0).toFixed(1)}s</p>
                </div>
                <div className="hud-stat-box p-4 border-b-2 border-b-[#FF2E97]">
                  <p className="text-[10px] font-mono text-text-muted mb-1">ANOMALIES</p>
                  <p className="text-2xl font-mono text-white">{currentExData.anomaly_count ?? 0}</p>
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
                        contentStyle={{ backgroundColor: '#061215', borderColor: '#00F0FF', fontFamily: 'monospace' }}
                      />
                      <Legend wrapperStyle={{fontFamily: 'monospace', fontSize: '12px'}}/>
                      <Bar dataKey="digging" stackId="a" fill="#00F0FF" />
                      <Bar dataKey="swing" stackId="a" fill="#7C5CFF" />
                      <Bar dataKey="dumping" stackId="a" fill="#FF2E97" />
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
      </div>
    );
  };

  const renderAskAITab = () => {
    return (
      <div className="space-y-4 max-w-4xl mx-auto">
        {/* Info Module */}
        <div className="text-[11px] font-mono text-text-muted bg-bg-panel p-3 border-l-2 border-accent-base">
          <span className="text-accent-base font-bold">INFO MODULE: </span>
          {DESCRIPTIONS["omniagent"][lang]}
        </div>

        <div className="hud-panel h-[65vh] flex flex-col border-accent-base/30">
          <div className="p-4 border-b border-gray-800 bg-gray-900/60 flex items-center justify-between">
          <h2 className="font-mono text-accent-base font-semibold flex items-center gap-2">
            <TerminalSquare size={18}/> HYBRID OMNI-AGENT
          </h2>
          <span className="px-2 py-1 bg-accent-base/10 text-accent-base text-[10px] font-mono border border-accent-base/20 rounded">SECURE ON-PREMISE</span>
        </div>
        
        <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#0B0B0E]">
          {chatMessages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-lg p-4 font-mono text-sm leading-relaxed ${
                msg.role === 'user' 
                  ? 'bg-gray-800 text-white border border-gray-700' 
                  : msg.role === 'error'
                  ? 'bg-accent-base/10 text-accent-base border border-accent-base/30 shadow-neon-critical'
                  : 'bg-bg-panel text-cyan-50 border border-cyan-900/50 shadow-[0_0_15px_rgba(0,240,255,0.05)]'
              }`}>
                {msg.content}
              </div>
            </div>
          ))}
          {chatLoading && (
            <div className="flex justify-start">
              <div className="bg-bg-panel text-accent-base border border-cyan-900/50 rounded-lg p-4 font-mono text-sm flex items-center gap-2">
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
              className="flex-1 bg-[#050505] border border-gray-700 text-white rounded-lg px-4 py-3 font-mono text-sm focus:outline-none focus:border-accent-base focus:ring-1 focus:ring-accent-base transition-all"
              disabled={chatLoading}
            />
            <button 
              type="submit" 
              disabled={chatLoading || !chatInput.trim()}
              className="bg-accent-base/20 text-accent-base border border-accent-base hover:bg-accent-base hover:text-black hover:shadow-neon px-6 py-2 rounded-lg font-mono transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              <Send size={18} /> EXEC
            </button>
          </form>
        </div>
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
              <div className="w-8 h-8 bg-accent-base rounded-md flex items-center justify-center shadow-neon-warn">
                <HardHat className="text-black w-5 h-5" />
              </div>
              <span className="font-mono font-bold text-xl tracking-tight text-white">
                MINE<span className="text-accent-base">TRACK</span> <span className="text-xs px-1.5 py-0.5 border border-gray-700 rounded text-gray-400 align-top">OS v1.0</span>
              </span>
            </div>
            <div className="flex items-center gap-4">
               {/* Language Toggle */}
               <div className="flex bg-bg-panel border border-gray-800 rounded font-mono text-xs overflow-hidden">
                 <button onClick={() => setLang('en')} className={`px-2 py-1 transition-colors ${lang === 'en' ? 'bg-accent-base text-bg-primary font-bold' : 'text-text-muted hover:text-white'}`}>EN</button>
                 <button onClick={() => setLang('id')} className={`px-2 py-1 transition-colors ${lang === 'id' ? 'bg-accent-base text-bg-primary font-bold' : 'text-text-muted hover:text-white'}`}>ID</button>
               </div>
               {/* Node Status */}
               <span className="flex items-center gap-2 text-xs font-mono text-accent-base border border-accent-base/30 bg-accent-base/5 px-3 py-1.5 rounded-full shadow-neon hidden sm:flex">
                 <Cpu size={12} className="animate-pulse" /> EDGE NODE ONLINE
               </span>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative">
        <div className="flex flex-wrap gap-3 mb-8">
          <button onClick={() => setActiveTab('live')} className={`hud-button ${activeTab === 'live' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <Video size={16} className={activeTab === 'live' ? 'animate-pulse text-[#FF3366]' : ''} /> Live Feed
          </button>
          <button onClick={() => setActiveTab('fleet')} className={`hud-button ${activeTab === 'fleet' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <Activity size={16} /> Telemetry
          </button>
          <button onClick={() => setActiveTab('productivity')} className={`hud-button ${activeTab === 'productivity' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <ChartIcon size={16} /> Cycles
          </button>
          <button onClick={() => setActiveTab('safety')} className={`hud-button ${activeTab === 'safety' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <ShieldAlert size={16} /> Compliance
          </button>
          <button onClick={() => setActiveTab('askai')} className={`hud-button ${activeTab === 'askai' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <MessageSquare size={16} /> Omni-Agent
          </button>
          <button onClick={() => setActiveTab('upload')} className={`hud-button ${activeTab === 'upload' ? 'hud-button-active' : 'hud-button-inactive'}`}>
            <UploadCloud size={16} /> Upload Data
          </button>
        </div>

        <div className="animate-in fade-in duration-500">
          {activeTab === 'live' && renderLiveTab()}
          {activeTab === 'fleet' && renderFleetTab()}
          {activeTab === 'safety' && renderSafetyTab()}
          {activeTab === 'productivity' && renderProductivityTab()}
          {activeTab === 'askai' && renderAskAITab()}
          {activeTab === 'upload' && renderUploadTab()}
        </div>

        {/* Evidence Modal HUD */}
        {selectedEvidence && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in">
            <div className="hud-panel border-accent-base border-2 max-w-4xl w-full max-h-[90vh] flex flex-col shadow-neon-strong">

              {/* Modal Header */}
              <div className="flex justify-between items-center bg-accent-base text-bg-primary p-3">
                <div className="flex items-center gap-2 font-bold font-mono">
                  <AlertTriangle size={18} className="animate-pulse" />
                  EVIDENCE SECURED
                </div>
                <button
                  onClick={() => setSelectedEvidence(null)}
                  className="font-bold font-mono hover:text-white px-2"
                >
                  [ CLOSE ]
                </button>
              </div>

              {/* Modal Content (Image) */}
              <div className="p-1 bg-black flex-1 overflow-hidden relative flex justify-center items-center">
                 {/* Crosshairs & Borders HUD effect */}
                 <div className="absolute top-2 left-2 w-8 h-8 border-t-2 border-l-2 border-accent-base opacity-70"></div>
                 <div className="absolute top-2 right-2 w-8 h-8 border-t-2 border-r-2 border-accent-base opacity-70"></div>
                 <div className="absolute bottom-2 left-2 w-8 h-8 border-b-2 border-l-2 border-accent-base opacity-70"></div>
                 <div className="absolute bottom-2 right-2 w-8 h-8 border-b-2 border-r-2 border-accent-base opacity-70"></div>

                 <img
                   src={selectedEvidence}
                   alt="Violation Evidence"
                   className="max-w-full max-h-full object-contain filter contrast-125"
                 />
              </div>

            </div>
          </div>
        )}

      </main>
    </div>
  );
}
