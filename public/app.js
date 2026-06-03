// SoloScout HUD Controller Logic

// Core Memory Store for local filtering (under 0.2s)
let allSignals = [];
let activeCategoryFilter = "all";
let activeMinPainFilter = 1;
let systemStatus = "ACTIVE";
let statusPollerId = null;

// Sound Effects Engine using Web Audio API
class AudioSynthesizer {
    constructor() {
        this.ctx = null;
    }
    
    init() {
        if (!this.ctx) {
            this.ctx = new (window.AudioContext || window.webkitAudioContext)();
        }
    }
    
    playClick() {
        try {
            this.init();
            if (this.ctx.state === 'suspended') this.ctx.resume();
            
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            
            osc.type = "sine";
            osc.frequency.setValueAtTime(1200, this.ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(150, this.ctx.currentTime + 0.08);
            
            gain.gain.setValueAtTime(0.05, this.ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.08);
            
            osc.connect(gain);
            gain.connect(this.ctx.destination);
            
            osc.start();
            osc.stop(this.ctx.currentTime + 0.08);
        } catch (e) {
            // Audio context failed or blocked by browser policies
        }
    }
    
    playSuccess() {
        try {
            this.init();
            if (this.ctx.state === 'suspended') this.ctx.resume();
            
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            
            osc.type = "triangle";
            osc.frequency.setValueAtTime(600, this.ctx.currentTime);
            osc.frequency.setValueAtTime(900, this.ctx.currentTime + 0.08);
            osc.frequency.setValueAtTime(1400, this.ctx.currentTime + 0.16);
            
            gain.gain.setValueAtTime(0.08, this.ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.3);
            
            osc.connect(gain);
            gain.connect(this.ctx.destination);
            
            osc.start();
            osc.stop(this.ctx.currentTime + 0.3);
        } catch (e) {}
    }
    
    playPipelinePulse() {
        try {
            this.init();
            if (this.ctx.state === 'suspended') this.ctx.resume();
            
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            
            osc.type = "sawtooth";
            osc.frequency.setValueAtTime(100, this.ctx.currentTime);
            osc.frequency.linearRampToValueAtTime(800, this.ctx.currentTime + 0.6);
            
            gain.gain.setValueAtTime(0.03, this.ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.65);
            
            osc.connect(gain);
            gain.connect(this.ctx.destination);
            
            osc.start();
            osc.stop(this.ctx.currentTime + 0.65);
        } catch (e) {}
    }
}

const audio = new AudioSynthesizer();

// Initialize application on DOM load
window.addEventListener("DOMContentLoaded", () => {
    logger("[SYSTEM] Command Center initialized.", "green");
    
    // Register UI sound triggers
    document.querySelectorAll("button, .channel-badge, input").forEach(el => {
        el.addEventListener("mousedown", () => audio.playClick());
    });
    
    // Register category filters tab buttons
    document.querySelectorAll(".btn-tab").forEach(tab => {
        tab.addEventListener("click", (e) => {
            document.querySelectorAll(".btn-tab").forEach(t => t.classList.remove("active"));
            e.currentTarget.classList.add("active");
            activeCategoryFilter = e.currentTarget.dataset.filter;
            applyMemoryFilters();
        });
    });

    // Toggle active channel badges
    document.querySelectorAll(".channel-badge").forEach(badge => {
        badge.addEventListener("click", (e) => {
            e.currentTarget.classList.toggle("active");
            logger(`[CONFIG] Source toggle adjusted for ${e.currentTarget.dataset.channel}.`, "cyan");
        });
    });
    
    // Begin initial fetches
    fetchStatus();
    fetchSignals();
    
    // Standard status loop (polls state indicators every 5 seconds)
    statusPollerId = setInterval(fetchStatus, 5000);
});

// Logs messages into the HUD Cognitive Live Feed panel
function logger(msg, colorClass = "gray") {
    const term = document.getElementById("terminal-logs");
    if (!term) return;
    
    const time = new Date().toTimeString().split(' ')[0];
    const logLine = document.createElement("div");
    logLine.className = `log-line text-${colorClass}`;
    logLine.textContent = `[${time}] ${msg}`;
    
    term.appendChild(logLine);
    term.scrollTop = term.scrollHeight;
}

// Fetch active pipeline status
async function fetchStatus() {
    const t0 = performance.now();
    try {
        const response = await fetch("/api/v1/scout/status");
        if (!response.ok) throw new Error("HTTP error " + response.status);
        
        const data = await response.json();
        const latency = ((performance.now() - t0) / 1000).toFixed(2);
        
        document.getElementById("sys-latency").textContent = `${latency}s`;
        
        // Update System Status LED and Texts
        const statusText = document.getElementById("sys-status-text");
        const statusDot = document.querySelector(".status-dot");
        
        statusText.textContent = data.status;
        systemStatus = data.status;
        
        // Toggle specific color states for the status led block
        if (data.status === "ACTIVE") {
            statusText.style.color = "var(--color-green)";
            statusDot.style.backgroundColor = "var(--color-green)";
            document.getElementById("scan-overlay").classList.remove("active");
        } else if (data.status === "PROCESSING") {
            statusText.style.color = "var(--color-orange)";
            statusDot.style.backgroundColor = "var(--color-orange)";
            document.getElementById("scan-overlay").classList.add("active");
        } else if (data.status === "NODE PAUSED") {
            statusText.style.color = "var(--color-cyan)";
            statusDot.style.backgroundColor = "var(--color-cyan)";
        } else {
            statusText.style.color = "red";
            statusDot.style.backgroundColor = "red";
        }
        
        if (data.last_scan_at) {
            const dateStr = new Date(data.last_scan_at).toLocaleTimeString();
            document.getElementById("last-scan-time").textContent = dateStr;
        }
    } catch (e) {
        document.getElementById("sys-status-text").textContent = "DISCONNECTED";
        document.getElementById("sys-status-text").style.color = "red";
        document.querySelector(".status-dot").style.backgroundColor = "red";
        logger(`[NET_ERR] Server status lookup failed: ${e.message}`, "orange");
    }
}

// Fetch opportunity signals from DB API
async function fetchSignals() {
    try {
        const response = await fetch("/api/v1/scout/signals");
        if (!response.ok) throw new Error("HTTP error " + response.status);
        
        allSignals = await response.json();
        applyMemoryFilters();
        logger(`[DB] Fetched ${allSignals.length} active opportunities from historical database.`, "green");
    } catch (e) {
        logger(`[DB_ERR] Failed to pull opportunity signals: ${e.message}`, "orange");
    }
}

// Update value of visual slider filter
function updatePainFilter(val) {
    document.getElementById("pain-val").textContent = val;
    activeMinPainFilter = parseInt(val);
    applyMemoryFilters();
}

// Frontend memory filter processing (<0.2 seconds latency requirement)
function applyMemoryFilters() {
    const t0 = performance.now();
    const grid = document.getElementById("opportunity-grid");
    if (!grid) return;
    
    // Apply client-side search query
    let filtered = allSignals.filter(sig => {
        // Pain severity threshold filter
        if (sig.pain_score < activeMinPainFilter) return false;
        
        // Category filter
        if (activeCategoryFilter !== "all" && sig.category !== activeCategoryFilter) return false;
        
        return true;
    });
    
    // Sort by pain score descending and created date descending
    filtered.sort((a, b) => b.pain_score - a.pain_score || new Date(b.created_at) - new Date(a.created_at));
    
    renderOpportunityCards(filtered);
    
    const countBadge = document.getElementById("signals-counter");
    countBadge.textContent = `${filtered.length} SIGNALS MATCHED`;
    
    const duration = (performance.now() - t0).toFixed(3);
    logger(`[HUD] Memory filter applied in ${duration}ms.`, "cyan");
}

// Render opportunity list inside HUD layout
function renderOpportunityCards(signals) {
    const grid = document.getElementById("opportunity-grid");
    grid.innerHTML = "";
    
    if (signals.length === 0) {
        grid.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-title">NO SIGNALS MATCHED</div>
                <p class="status-label">Adjust your filters or run the data pipeline to fetch fresh signals.</p>
            </div>
        `;
        return;
    }
    
    signals.forEach(sig => {
        const isFriction = sig.category === "Workflow Friction";
        const themeClass = isFriction ? "friction-card" : "wall-card";
        const badgeClass = isFriction ? "friction-badge" : "wall-badge";
        
        const card = document.createElement("div");
        card.className = `op-card ${themeClass}`;
        
        // Format action recommendations
        const actionHtml = sig.action_item ? `
            <div class="recommendation-box">
                <div class="rec-title">RECOMMENDED ACTION</div>
                <div class="rec-desc">${sig.action_item}</div>
            </div>
        ` : '';

        const logBtnHtml = sig.is_logged 
            ? `<button class="btn-card btn-log-export saved">✓ EXPORTED</button>`
            : `<button class="btn-card btn-log-export" id="btn-export-${sig.id}" onclick="saveToResearchLog('${sig.id}')">EXPORT TO LOG</button>`;
        
        card.innerHTML = `
            <div>
                <div class="op-card-header">
                    <span class="op-badge ${badgeClass}">${sig.category.toUpperCase()}</span>
                    <span class="source-origin">r/${sig.source_url.split('/r/')[1]?.split('/')[0] || 'community'}</span>
                </div>
                <h3 class="op-title">${sig.title}</h3>
                <p class="op-desc">${sig.summary}</p>
                
                <div class="score-indicator-badge">
                    <span class="score-lbl">PAIN_SEVERITY:</span>
                    <div class="score-bubble">${sig.pain_score}</div>
                </div>
                
                ${actionHtml}
            </div>
            
            <div class="op-card-actions">
                <a href="${sig.source_url}" target="_blank" class="btn-card" onclick="audio.playClick()">VIEW SOURCE</a>
                ${logBtnHtml}
            </div>
        `;
        grid.appendChild(card);
    });
}

// Initiate Manual Pipeline Run
async function triggerPipelineRun() {
    audio.playPipelinePulse();
    logger("[COGNITION] Manual pipeline run requested across active sources.", "orange");
    
    // Read selected active badges to compile target sources
    const selectedSources = [];
    document.querySelectorAll(".channel-badge.active").forEach(badge => {
        selectedSources.push(badge.dataset.channel);
    });
    
    if (selectedSources.length === 0) {
        logger("[WARNING] Cannot run pipeline. No data sources selected.", "orange");
        return;
    }
    
    // Toggle manual scan transition HUD loader overlay
    document.getElementById("scan-overlay").classList.add("active");
    
    try {
        const response = await fetch("/api/v1/scout/scan/start", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ sources: selectedSources })
        });
        
        if (response.status === 423) {
            // RESOURCE_LOCKED handler
            const errData = await response.json();
            showModal(errData.detail.error_code, errData.detail.message);
            document.getElementById("scan-overlay").classList.remove("active");
            logger("[ERROR] Pipeline lock triggered. Already processing.", "orange");
            return;
        }
        
        if (!response.ok) {
            throw new Error(`HTTP Error ${response.status}`);
        }
        
        const scanRes = await response.json();
        logger(`[COGNITION] Cognitive pipeline processing started. Expected duration ${scanRes.expected_duration_sec}s.`, "orange");
        
        // Poll status rapidly during processing
        let scanPollCount = 0;
        const scanPoller = setInterval(async () => {
            await fetchStatus();
            scanPollCount++;
            
            if (systemStatus === "ACTIVE" || scanPollCount > 10) {
                clearInterval(scanPoller);
                document.getElementById("scan-overlay").classList.remove("active");
                audio.playSuccess();
                // Refresh signals list
                await fetchSignals();
            }
        }, 1500);
        
    } catch (e) {
        document.getElementById("scan-overlay").classList.remove("active");
        logger(`[ERROR] Pipeline initialization failed: ${e.message}`, "orange");
    }
}

// Save opportunity card to research logs (PATCH endpoint with idempotency checks)
async function saveToResearchLog(id) {
    audio.playClick();
    logger(`[DB] Registering save action for opportunity signal ID: ${id}...`, "cyan");
    
    try {
        const response = await fetch(`/api/v1/scout/signals/${id}/log`, {
            method: "PATCH"
        });
        
        if (!response.ok) throw new Error("HTTP error " + response.status);
        
        const data = await response.json();
        if (data.is_logged) {
            audio.playSuccess();
            logger(`[SUCCESS] Opportunity signal registered into production research log.`, "green");
            
            // Update local memory list item
            const idx = allSignals.findIndex(s => s.id === id);
            if (idx !== -1) {
                allSignals[idx].is_logged = true;
            }
            
            // Re-render
            applyMemoryFilters();
        }
    } catch (e) {
        logger(`[ERROR] Save log operation failed: ${e.message}`, "orange");
    }
}

// Brutalist Error Alert Modal Controls
function showModal(title, msg) {
    document.getElementById("modal-title").textContent = title;
    document.getElementById("modal-desc").textContent = msg;
    document.getElementById("alert-modal").classList.add("active");
}

function closeModal() {
    audio.playClick();
    document.getElementById("alert-modal").classList.remove("active");
}
