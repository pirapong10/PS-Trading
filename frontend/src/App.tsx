import React, { useState, useEffect, useRef } from 'react';
import {
Activity, BarChart2, ShieldAlert, Zap, Play, Settings, Terminal,
FileText, CheckCircle, Clock, TrendingUp, TrendingDown, RefreshCcw, Cpu, Server, Crosshair, Award, AlertTriangle, Database
} from 'lucide-react';
const BACKEND_URL = "http://localhost:8000";
const API_KEY = ""; // Provider credentials must remain server-side.
const MODEL_TEXT = "deepseek-chat";
type WorkflowState = 'IDLE' | 'FETCHING_DATA' | 'DATA_READY' | 'ANALYZING_ALPHA' | 'ALPHA_READY' | 'SCORING_RISK' | 'RISK_READY' | 'EXECUTING_ORDER' | 'ORDER_EXECUTED';
interface MarketData {
symbol: string; currentPrice: number; bid: number; ask: number; volume24h: number;
mt5_server_time?: number;
quant_summary?: string; ohlcv_h4: any[]; ohlcv_m15: any[]; news: any[];
is_trending?: boolean;
account?: { balance: number; equity: number; margin_free: number; };
}
interface RiskAssessment {
score: number; action: 'BUY' | 'SELL' | 'WAIT'; risk_percentage: number;
entry_price: number; stop_loss: number; take_profit: number; risk_reward_ratio: number; reasoning: string;
}
const DEFAULT_SNIPER_PROMPT = `Role: คุณคือ Institutional Quant Analyst สาย Smart Money Concepts (SMC)
Objective: หาจุดซุ่มยิง XAUUSD ด้วยความเสี่ยงต่ำที่สุด (High Probability Setup)
Rule: ห้ามสรุปผลการเทรด (Action) ก่อนที่จะวิเคราะห์จบกระบวนการเด็ดขาด! ให้คุณวิเคราะห์ทีละข้ออย่างเป็นระบบ (Step-by-step) ดังนี้:
1. Macro Alignment (H4): ตรวจสอบแนวโน้มหลัก หาก ADX ของ H4 ต่ำกว่า 25 (ตลาดเป็น Sideways) ให้พิจารณาตอบ WAIT ให้มากขึ้น
2. Liquidity Check: ตรวจสอบ M15 ว่ามีการกวาดสภาพคล่อง (Sweep) ของจุด High/Low ก่อนหน้าอย่างรุนแรงหรือไม่?
3. Market Structure Shift (MSS): เกิดการเบรกโครงสร้างเปลี่ยนเทรนด์อย่างรุนแรง (Displacement) พร้อมวอลุ่มหรือไม่?
4. Entry & Stop Loss Logic: หากพบ FVG/OB ให้กำหนดโซนเข้า และ บังคับ ให้วาง Stop Loss ห่างจากจุดเข้าอย่างน้อย 15-20 จุด (Pips) เพื่อเผื่อระยะสวิง ห้ามตั้ง SL แคบเกินไปเด็ดขาด
FINAL VERDICT (เขียนไว้บรรทัดสุดท้ายเสมอ):
* หากมั่นใจและสอดคล้องกับเทรนด์หลัก H4: ให้สรุป "ACTION: BUY" หรือ "ACTION: SELL" พร้อมระบุ Entry, SL, TP อย่างชัดเจน
* หากโครงสร้างไม่ชัดเจน, ADX ต่ำ, หรือระยะ SL แคบเกินไป: ให้สรุป "ACTION: WAIT" ทันที`;
export default function PSTradingSystem() {
const [currentView, setCurrentView] = useState<'TERMINAL' | 'ANALYTICS'>('TERMINAL');
const [workflowState, setWorkflowState] = useState('IDLE');
const [marketData, setMarketData] = useState<MarketData | null>(null);
const [systemPrompt, setSystemPrompt] = useState(DEFAULT_SNIPER_PROMPT);
const [alphaAnalysis, setAlphaAnalysis] = useState('');
const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
const [logs, setLogs] = useState<any[]>([]);
// Stats States
const [summary, setSummary] = useState(null);
const [equityCurve, setEquityCurve] = useState<any[]>([]);
const [maxDD, setMaxDD] = useState(0);
const [promptRanks, setPromptRanks] = useState<any[]>([]);
const [isDemoMode, setIsDemoMode] = useState(false);
// --- MT5 Virtual Clock States ---
const [serverOffset, setServerOffset] = useState<number | null>(null);
const [liveServerTime, setLiveServerTime] = useState<Date | null>(null);
const logEndRef = useRef(null);
const isInitialized = useRef(false);
const addLog = (msg: string, type: 'info'|'success'|'warn'|'error' = 'info') => {
const time = new Date().toISOString().split('T')[1].substring(0, 12);
setLogs(prev => [...prev, { time, msg, type }]);
};
useEffect(() => { if (logEndRef.current) logEndRef.current.scrollIntoView({ behavior: 'smooth' }); }, [logs]);
useEffect(() => {
if (!isInitialized.current) {
addLog("PS Trading Engine v4.6 (Holy Grail Edition) Active.", "success");
isInitialized.current = true;
}
}, []);
useEffect(() => {
const fetchMetrics = async () => {
try {
const [sRes, cRes, rRes] = await Promise.all([
fetch(`${BACKEND_URL}/api/analytics/summary`),
fetch(`${BACKEND_URL}/api/analytics/equity-curve`),
fetch(`${BACKEND_URL}/api/analytics/prompts-ranking`)
]);
if (sRes.ok && cRes.ok && rRes.ok) {
setSummary(await sRes.json());
const cData = await cRes.json(); setEquityCurve(cData.curve); setMaxDD(cData.max_drawdown_pct);
setPromptRanks(await rRes.json());
setIsDemoMode(false);
} else { throw new Error(); }
} catch {
setIsDemoMode(true);
}
};
fetchMetrics(); const interval = setInterval(fetchMetrics, 15000); return () => clearInterval(interval);
}, []);
// --- นาฬิกา MT5 เสมือน (เดินหน้าทุก 1 วินาที) ---
useEffect(() => {
const interval = setInterval(() => {
if (serverOffset !== null) {
setLiveServerTime(new Date(Date.now() + serverOffset));
}
}, 1000);
return () => clearInterval(interval);
}, [serverOffset]);
const getKillzoneStatus = () => {
if (!liveServerTime) return { active: false, name: 'AWAITING MT5 SYNC', color: 'text-zinc-500 border-zinc-800 bg-[#09090b]' };
const time = liveServerTime.getHours() + liveServerTime.getMinutes() / 60;

if (time >= 14 && time <= 16) return { active: true, name: 'London Killzone Active', color: 'text-fuchsia-400 border-fuchsia-500/30 bg-fuchsia-500/10 shadow-[0_0_10px_rgba(217,70,239,0.2)]' };
if (time >= 19.5 && time <= 22) return { active: true, name: 'New York Killzone Active', color: 'text-cyan-400 border-cyan-500/30 bg-cyan-500/10 shadow-[0_0_10px_rgba(6,182,212,0.2)]' };
return { active: false, name: 'Out of Session (Wait)', color: 'text-zinc-500 border-zinc-800 bg-[#09090b]' };

};
const killzone = getKillzoneStatus();
const fetchWithRetry = async (url: string, options: any, maxRetries = 3) => {
for (let i = 0; i < maxRetries; i++) {
try {
const response = await fetch(url, options);
if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
return await response.json();
} catch (error) {
if (i === maxRetries - 1) throw error;
await new Promise(resolve => setTimeout(resolve, 2000 * (i + 1)));
}
}
};
const handleFetchData = async () => {
setWorkflowState('FETCHING_DATA'); addLog("Connecting to MT5 liquidity layer...");
try {
const r = await fetch(`${BACKEND_URL}/api/market/XAUUSD`);
if (!r.ok) throw new Error();
const d = await r.json();
setMarketData(d);
  if (d.mt5_server_time) {
   const mt5Date = new Date(d.mt5_server_time * 1000);
   setServerOffset(mt5Date.getTime() - Date.now());
 }
 
 setWorkflowState('DATA_READY');
 addLog(`MTF Sync Complete. Quant Summary Generated.`, "success");
} catch {
 addLog("Gateway unreachable. Check Backend Connection.", "error");
 setWorkflowState('IDLE');
}

};
const handleAnalyze = async () => {
if (!marketData) return; setWorkflowState('ANALYZING_ALPHA'); addLog("Querying DeepSeek V3 Neural Engine...");
const payloadContent = `

=== Quant Pre-Processed Summary ===
${marketData.quant_summary}
=== M15 Candlesticks (Latest 24 bars) ===
${JSON.stringify(marketData.ohlcv_m15)}
`;
try {
 if (!API_KEY) {
    throw new Error("API Key Not Configured");
 }
 const res = await fetchWithRetry('https://api.deepseek.com/chat/completions', {
   method: 'POST',
   headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${API_KEY}` },
   body: JSON.stringify({ 
     model: MODEL_TEXT, 
     messages: [
       { role: "system", content: systemPrompt },
       { role: "user", content: payloadContent }
     ],
     temperature: 0.1
   })
 });
 const txt = res.choices?.[0]?.message?.content;
 if (!txt) throw new Error("No response from AI"); 
 setAlphaAnalysis(txt); setWorkflowState('ALPHA_READY'); addLog("Alpha Matrix mapped successfully.", "success");
} catch (e: any) { addLog(`AI Fault: ${e.message}`, "error"); setWorkflowState('DATA_READY'); }

};
const handleScore = async () => {
if (!marketData || !marketData.account) return;
setWorkflowState('SCORING_RISK'); addLog("Activating Asymmetric Risk Scaling Protocol...");
const balance = marketData.account.balance;
let riskRuleStr = "พอร์ตมีกำไรปกติ (Balance > 100k) ให้ใช้ความเสี่ยง 0.5% - 1.0%";
if (balance <= 98000) {
 riskRuleStr = `[CRITICAL DRAWDOWN] พอร์ตติดลบหนัก (Balance: $${balance}) บังคับลดความเสี่ยงสูงสุด ห้ามเกิน 0.25% ต่อไม้ เด็ดขาด!`;
} else if (balance < 100000) {
 riskRuleStr = `[WARNING DRAWDOWN] พอร์ตอยู่ในโซนอันตราย (Balance: $${balance}) ลดความเสี่ยงห้ามเกิน 0.5%`;
}

const riskPrompt = `คุณคือ Chief Risk Officer AI (CRO) ของกองทุนเทรดสอบ Prop Firm

หน้าที่: กำหนดจุด Entry, SL, TP
กฎการคำนวณ Risk (Dynamic Drawdown Guard):
${riskRuleStr}
ให้วิเคราะห์จากข้อความของ Alpha Analyst หากเขาสรุปว่า "ACTION: WAIT" ให้ปรับ action เป็น "WAIT"
ตอบกลับเป็นรูปแบบ JSON format เท่านั้น:
{
"score": (คะแนนความมั่นใจ 1-10), "action": ("BUY", "SELL", "WAIT"), "risk_percentage": (ตัวเลข),
"entry_price": (ตัวเลข), "stop_loss": (ตัวเลข), "take_profit": (ตัวเลข),
"risk_reward_ratio": (ตัวเลข R:R), "reasoning": "เหตุผลสั้นๆ"
}`;
try {
 if (!API_KEY) throw new Error("AI_PROXY_NOT_CONFIGURED");
 const res = await fetchWithRetry('https://api.deepseek.com/chat/completions', {
   method: 'POST',
   headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${API_KEY}` },
   body: JSON.stringify({
     model: MODEL_TEXT,
     response_format: { type: "json_object" }, 
     messages: [
       { role: "system", content: riskPrompt },
       { role: "user", content: `Alpha Analyst Setup:\n${alphaAnalysis}` }
     ],
     temperature: 0.1
   })
 });
 const rawContent = res.choices?.[0]?.message?.content || "{}";
 const cleanContent = rawContent.replace(/```json/g, '').replace(/```/g, '').trim();
 const json = JSON.parse(cleanContent);
 
 setRiskAssessment(json); setWorkflowState('RISK_READY'); addLog(`CRO Approved: ${json.action} Target with ${json.risk_percentage}% Risk.`, "success");
} catch (e: any) { addLog(`Risk modeling failed: ${e.message}`, "error"); setWorkflowState('ALPHA_READY'); }

};
const handleExecute = async () => {
if (!riskAssessment || !marketData?.account) return;
if (riskAssessment.action === 'WAIT') {
 addLog("[OEMS] สภาวะตลาดไม่เหมาะสม (WAIT) ยกเลิกการส่งคำสั่งอัตโนมัติ", "warn");
 setWorkflowState('RISK_READY');
 return;
}

setWorkflowState('EXECUTING_ORDER');
const riskAmt = marketData.account.balance * (riskAssessment.risk_percentage / 100);
const slDist = Math.abs(riskAssessment.entry_price - riskAssessment.stop_loss);
let lots = Math.max(0.01, Math.floor((riskAmt / (slDist * 100)) * 100) / 100);

try {
 const res = await fetch(`${BACKEND_URL}/api/execute`, {
   method: 'POST', headers: { 'Content-Type': 'application/json' },
   body: JSON.stringify({
     symbol: "XAUUSD", action: riskAssessment.action, volume: lots, entry_price: riskAssessment.entry_price,
     stop_loss: riskAssessment.stop_loss, take_profit: riskAssessment.take_profit, deviation: 10,
     system_prompt: systemPrompt, ai_analysis: alphaAnalysis, ai_reasoning: riskAssessment.reasoning,
     conviction_score: riskAssessment.score, risk_percentage: riskAssessment.risk_percentage
   })
 });
 const d = await res.json(); if (!res.ok) throw new Error(d.detail);
 addLog(`Order Dispatched. Ticket: ${d.ticket} Type: ${d.order_type}`, "success"); setWorkflowState('ORDER_EXECUTED');
} catch (e: any) { addLog(`Execution Halt: ${e.message}`, "error"); setWorkflowState('RISK_READY'); }

};
return (
  <div className="min-h-screen bg-zinc-950 text-zinc-300 font-mono p-4 flex flex-col gap-4">
    <header className="flex justify-between items-center bg-[#18181b] border border-zinc-800/80 rounded-xl p-4 shadow-2xl">
      <div className="flex flex-col">
        <h1 className="text-sm font-bold text-white tracking-widest flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-500 animate-pulse" /> PS TRADING v4.6
        </h1>
        <span className="text-[10px] text-zinc-500 font-mono uppercase tracking-widest mt-0.5">
          SMC Autonomous Multi-Agent Engine
        </span>
      </div>
      
      <div className="flex items-center gap-4">
        <div className="text-[10px] text-zinc-500 flex flex-col items-end">
          <span>MT5 SVR TIME</span>
          <span className="font-bold text-zinc-300">
            {liveServerTime ? liveServerTime.toLocaleTimeString('en-GB') : '--:--:--'}
          </span>
        </div>
        <div className={`px-3 py-1 rounded-md border flex items-center gap-2 font-mono text-[9px] uppercase tracking-widest ${killzone.color} transition-colors duration-1000`}>
          {killzone.name}
        </div>
        
        <div className="flex gap-2">
          <button onClick={() => setCurrentView('TERMINAL')} className={`px-4 py-2 text-xs font-mono rounded-lg border ${currentView === 'TERMINAL' ? 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30' : 'bg-transparent text-zinc-500 border-transparent hover:text-white'}`}>QUANT TERMINAL</button>
          <button onClick={() => setCurrentView('ANALYTICS')} className={`px-4 py-2 text-xs font-mono rounded-lg border ${currentView === 'ANALYTICS' ? 'bg-amber-500/10 text-amber-400 border-amber-500/30' : 'bg-transparent text-zinc-500 border-transparent hover:text-white'}`}>INTELLIGENCE PORTAL</button>
        </div>
      </div>
    </header>

 {currentView === 'TERMINAL' ? (
   <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 flex-1">
     <div className="lg:col-span-3 flex flex-col gap-4">
       <div className="bg-[#18181b] border border-zinc-800/80 rounded-xl p-5 shadow-2xl flex-1">
         <h2 className="text-xs font-bold text-zinc-400 uppercase tracking-widest mb-4 flex items-center gap-2"><Settings className="w-4 h-4 text-cyan-500" /> Pipeline Control</h2>
         <div className="flex flex-col gap-3 relative">
           <button onClick={handleFetchData} disabled={workflowState === 'FETCHING_DATA'} className="flex items-center justify-between p-3 rounded-xl bg-[#09090b] border border-zinc-800 hover:border-cyan-500/40 text-left transition-all">
             <div><div className="text-[9px] text-zinc-500">STEP 01</div><div className="text-sm font-semibold">MTF Liquidity Feed</div></div>
             {marketData && <CheckCircle className="w-4 h-4 text-cyan-400" />}
           </button>
           <button onClick={handleAnalyze} disabled={!marketData || workflowState === 'ANALYZING_ALPHA'} className="flex items-center justify-between p-3 rounded-xl bg-[#09090b] border border-zinc-800 hover:border-fuchsia-500/40 text-left transition-all disabled:opacity-40">
             <div><div className="text-[9px] text-zinc-500">STEP 02</div><div className="text-sm font-semibold">DeepSeek Compute</div></div>
             {alphaAnalysis && <CheckCircle className="w-4 h-4 text-fuchsia-400" />}
           </button>
           <button onClick={handleScore} disabled={!alphaAnalysis || workflowState === 'SCORING_RISK'} className="flex items-center justify-between p-3 rounded-xl bg-[#09090b] border border-zinc-800 hover:border-purple-500/40 text-left transition-all disabled:opacity-40">
             <div><div className="text-[9px] text-zinc-500">STEP 03</div><div className="text-sm font-semibold">Dynamic Risk Guard</div></div>
             {riskAssessment && <CheckCircle className="w-4 h-4 text-purple-400" />}
           </button>
           <button onClick={handleExecute} disabled={!riskAssessment || riskAssessment.action === 'WAIT' || workflowState === 'EXECUTING_ORDER' || workflowState === 'ORDER_EXECUTED'} className={`mt-4 w-full p-4 rounded-xl font-bold uppercase font-mono tracking-widest text-center transition-all ${workflowState === 'ORDER_EXECUTED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-500' : riskAssessment && riskAssessment.action !== 'WAIT' ? 'bg-[#09090b] border-emerald-500/50 text-white shadow-[0_0_15px_rgba(16,185,129,0.3)]' : 'bg-zinc-900 text-zinc-600 border border-zinc-800'}`}>
             {workflowState === 'ORDER_EXECUTED' ? 'ORDER SENT' : workflowState === 'EXECUTING_ORDER' ? 'EXECUTING...' : riskAssessment?.action === 'WAIT' ? 'CRO SUGGESTS: WAIT' : 'EXECUTE SNIPER PROTOCOL'}
           </button>
         </div>
       </div>
       <div className="bg-[#18181b] border border-zinc-800/80 rounded-xl p-4 h-56 flex flex-col">
         <h2 className="text-[10px] font-mono text-zinc-500 uppercase tracking-widest mb-2 flex items-center gap-1.5"><Terminal className="w-3 h-3 text-cyan-400" /> DeepSeek Master Prompt</h2>
         <textarea value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} className="flex-1 w-full bg-[#09090b] border border-zinc-800 rounded-lg p-2.5 text-[10px] text-zinc-400 font-mono resize-none focus:outline-none custom-scrollbar" />
       </div>
     </div>

     <div className="lg:col-span-6 flex flex-col gap-4">
       <div className="bg-[#18181b] border border-zinc-800/80 rounded-xl p-4 shadow-2xl">
         <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-3">
           <div className="bg-[#09090b] p-3 rounded-lg border border-zinc-800/60"><span className="text-[10px] text-zinc-500 block uppercase">Spot Price</span><span className="text-xl font-black text-emerald-400 font-mono">{marketData?.currentPrice ? marketData.currentPrice.toFixed(2) : '---'}</span></div>
           <div className="bg-[#09090b] p-3 rounded-lg border border-zinc-800/60"><span className="text-[10px] text-zinc-500 block uppercase">Bid/Ask</span><span className="text-sm font-mono text-zinc-300 block mt-1">{marketData ? `${marketData.bid?.toFixed(2)}/${marketData.ask?.toFixed(2)}` : '---'}</span></div>
           <div className="bg-[#09090b] p-3 rounded-lg border border-zinc-800/60"><span className="text-[10px] text-zinc-500 block uppercase">Account Equity</span><span className="text-sm font-mono text-white font-bold block mt-1">{marketData ? `$${marketData.account?.equity.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}` : '---'}</span></div>
           <div className="bg-[#09090b] p-3 rounded-lg border border-zinc-800/60">
             <span className="text-[10px] text-zinc-500 block uppercase">Market Regime (ADX)</span>
             <span className={`text-xs font-mono font-bold block mt-1 ${marketData ? (marketData.is_trending ? 'text-emerald-400' : 'text-amber-400') : ''}`}>
               {marketData ? (marketData.is_trending ? 'TRENDING (ACTIVE)' : 'RANGING (CAUTION)') : '---'}
             </span>
           </div>
         </div>
         {marketData?.quant_summary && (
           <div className="bg-cyan-950/20 border border-cyan-900/50 p-2.5 rounded-lg">
             <div className="text-[9px] text-cyan-500 font-bold uppercase font-mono tracking-widest mb-1">Pre-Processed Tech Logic</div>
             <div className="text-[10px] font-mono text-zinc-300 leading-relaxed whitespace-pre-wrap">{marketData.quant_summary}</div>
           </div>
         )}
       </div>
       
       <div className="bg-[#18181b] border border-zinc-800/80 rounded-xl p-5 shadow-2xl flex-1 flex flex-col">
         <h2 className="text-xs font-bold text-zinc-400 uppercase tracking-widest mb-3 flex items-center gap-2"><FileText className="w-4 h-4 text-fuchsia-500" /> DeepSeek V3 SMC Analysis Output</h2>
         <div className="bg-[#09090b] border border-zinc-800/80 rounded-lg p-4 flex-1 font-mono text-xs leading-relaxed text-zinc-300 overflow-y-auto h-[300px] min-h-[300px] max-h-[300px] custom-scrollbar block whitespace-pre-wrap">
           {workflowState === 'ANALYZING_ALPHA' ? <div className="text-fuchsia-400 animate-pulse uppercase tracking-widest text-[10px] flex items-center gap-2"><RefreshCcw className="w-3 h-3 animate-spin"/> DeepSeek Processing MTF Layers...</div> : alphaAnalysis || <div className="text-zinc-700 text-center uppercase tracking-widest text-[9px] mt-12">System Idle. Press Step 1 & 2</div>}
         </div>
       </div>
     </div>

     <div className="lg:col-span-3 flex flex-col gap-4">
       <div className="bg-[#18181b] border border-zinc-800/80 rounded-xl p-5 shadow-2xl flex-1 flex flex-col">
         <h2 className="text-xs font-bold text-zinc-400 uppercase tracking-widest mb-4 flex items-center gap-2"><Crosshair className="w-4 h-4 text-purple-400" /> Dynamic CRO Matrix</h2>
         <div className="bg-[#09090b] border border-zinc-800 rounded-lg p-4 flex-1 flex flex-col justify-between">
           {riskAssessment ? (
             <div className="flex flex-col h-full font-mono text-xs">
               <div className={`p-3 rounded-lg text-center border font-black text-xl mb-3 ${riskAssessment.action === 'WAIT' ? 'bg-zinc-800 text-zinc-400 border-zinc-700' : riskAssessment.action === 'BUY' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border-rose-500/20'}`}>{riskAssessment.action}</div>
               <div className="flex justify-between items-center mb-3"><span>Risk Config</span><span className="text-sm font-bold text-amber-400">{riskAssessment.risk_percentage}% Port</span></div>
               <div className="space-y-2 border-t border-b border-zinc-800/80 py-3 mb-3">
                 <div className="flex justify-between"><span className="text-zinc-500">Entry</span><span className="text-white font-bold">{riskAssessment.entry_price}</span></div>
                 <div className="flex justify-between"><span className="text-rose-500">StopLoss</span><span className="text-rose-400">{riskAssessment.stop_loss}</span></div>
                 <div className="flex justify-between"><span className="text-emerald-500">TakeProfit</span><span className="text-emerald-400">{riskAssessment.take_profit}</span></div>
                 <div className="flex justify-between"><span className="text-zinc-500">Score</span><span className="text-cyan-400 font-bold">{riskAssessment.score}/10</span></div>
               </div>
               <div className="text-[10px] text-zinc-400 bg-zinc-900/50 p-2 rounded max-h-32 overflow-auto custom-scrollbar">{riskAssessment.reasoning}</div>
             </div>
           ) : <div className="text-zinc-700 text-center uppercase tracking-widest text-[9px] mt-20">Awaiting Validation Parameters</div>}
         </div>
       </div>
     </div>
   </div>
 ) : (
   <div className="flex flex-col gap-4 flex-1">
     <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
       <div className="bg-[#18181b] border border-zinc-800 p-4 rounded-xl shadow-md"><span className="text-[10px] text-zinc-500 block uppercase font-mono tracking-wider">Win Rate Matrix</span><div className="text-2xl font-black text-emerald-400 font-mono mt-1">{summary ? `${summary.win_rate}%` : '---'}</div></div>
       <div className="bg-[#18181b] border border-zinc-800 p-4 rounded-xl shadow-md"><span className="text-[10px] text-zinc-500 block uppercase font-mono tracking-wider">Max Mathematical Drawdown</span><div className="text-2xl font-black text-cyan-400 font-mono mt-1">{maxDD.toFixed(2)}%</div></div>
       <div className="bg-[#18181b] border border-zinc-800 p-4 rounded-xl shadow-md"><span className="text-[10px] text-zinc-500 block uppercase font-mono tracking-wider">Profit Factor Score</span><div className="text-2xl font-black text-white font-mono mt-1">{summary ? summary.profit_factor : '---'}</div></div>
       <div className="bg-[#18181b] border border-zinc-800 p-4 rounded-xl shadow-md"><span className="text-[10px] text-zinc-500 block uppercase font-mono tracking-wider">Net Growth (USD)</span><div className={`text-2xl font-black font-mono mt-1 ${summary?.total_pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>{summary ? `$${summary.total_pnl.toLocaleString()}` : '---'}</div></div>
     </div>
     <div className="flex-1 flex items-center justify-center bg-[#18181b] border border-zinc-800 rounded-xl">
        <span className="text-zinc-600 font-mono uppercase tracking-widest text-xs">Analytics Core Online. Waiting for closed positions.</span>
     </div>
   </div>
 )}

 <footer className="bg-[#0a0a0a] border border-zinc-800 rounded-xl p-3 h-32 mt-4 relative font-mono text-[11px]">
   <span className="text-[10px] text-zinc-500 uppercase tracking-widest block mb-1">OEMS Operational Terminal Streams Log</span>
   <div className="absolute top-8 bottom-2 left-3 right-3 overflow-y-auto pl-1 custom-scrollbar">
     {logs.map((l, i) => (
       <div key={i} className="flex gap-2 py-0.5"><span className="text-zinc-600">[{l.time}]</span><span className={l.type==='success'?'text-emerald-400':l.type==='warn'?'text-amber-400':l.type==='error'?'text-rose-400':'text-cyan-400/80'}>{l.msg}</span></div>
     ))}
     <div ref={logEndRef} />
   </div>
 </footer>
 
 <style dangerouslySetInnerHTML={{__html: `
   .custom-scrollbar::-webkit-scrollbar { width: 4px; }
   .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
   .custom-scrollbar::-webkit-scrollbar-thumb { background: #3f3f46; border-radius: 4px; }
   .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #52525b; }
 `}} />
</div>

);
}