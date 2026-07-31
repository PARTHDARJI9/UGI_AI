let backend = null;
let uptimeSeconds = 0;

// Tab Switching Logic
function updateSlider(target) {
    const slider = document.getElementById('tab-slider');
    if (!slider || !target) return;
    slider.style.width = target.offsetWidth + 'px';
    slider.style.left = target.offsetLeft + 'px';
    
    // Ensure ONLY the button with the slider is white, preventing hover clashes
    const tabs = document.querySelectorAll('.nav-tab');
    tabs.forEach(t => t.style.color = 'var(--text-muted)');
    target.style.color = '#fff';
}

function switchTab(tabId, btn) {
    // Hide all pages
    const pages = document.querySelectorAll('.page-content');
    pages.forEach(p => p.classList.remove('active'));
    
    // Deactivate all tabs
    const tabs = document.querySelectorAll('.nav-tab');
    tabs.forEach(t => t.classList.remove('active'));
    
    // Show selected page
    const selectedPage = document.getElementById('page-' + tabId);
    if (selectedPage) {
        selectedPage.classList.add('active');
    }
    
    // Activate selected tab
    if (btn) {
        btn.classList.add('active');
        updateSlider(btn);
    }
}

// Slider Hover Logic
setTimeout(() => {
    const tabs = document.querySelectorAll('.nav-tab');
    tabs.forEach(tab => {
        tab.addEventListener('mouseenter', (e) => {
            updateSlider(e.currentTarget);
        });
        tab.addEventListener('mouseleave', () => {
            const activeTab = document.querySelector('.nav-tab.active');
            if (activeTab) updateSlider(activeTab);
        });
    });
    
    // Initial setup
    const activeTab = document.querySelector('.nav-tab.active');
    if (activeTab) updateSlider(activeTab);
    
    // Update on window resize to prevent slider shifting off-center
    window.addEventListener('resize', () => {
        const currentActive = document.querySelector('.nav-tab.active');
        if (currentActive) updateSlider(currentActive);
    });
}, 500);

// Clock & Date (Real Time)
setInterval(() => {
    const now = new Date();
    document.getElementById('clock').innerText = now.toLocaleTimeString('en-US');
    document.getElementById('date').innerText = now.toLocaleDateString('en-US', {month: 'short', day: '2-digit', year: 'numeric'});
}, 1000);

// Fetch Weather (Open-Meteo API - No Key Required)
async function fetchWeather() {
    try {
        const lat = 23.0225; // Ahmedabad
        const lon = 72.5714;
        const res = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current_weather=true&hourly=relative_humidity_2m`);
        const data = await res.json();
        if (data.current_weather) {
            const temp = Math.round(data.current_weather.temperature);
            const humidity = data.hourly.relative_humidity_2m[0] || '--';
            document.getElementById('temp-main').innerText = `${temp}°C`;
            document.getElementById('weather-desc').innerText = "Clear / Sunny";
            document.getElementById('weather-feels').innerText = `Feels like ${temp + 2}°C`;
            document.getElementById('weather-humidity').innerText = `Humidity: ${humidity}%`;
        }
    } catch (e) {
        document.getElementById('weather-desc').innerText = "API Error";
    }
}

// Fetch News Mock (Because real news without key is hard, we use a public free one if possible, or static for now)
function fetchNews() {
    const list = document.getElementById('news-list');
    list.innerHTML = `
        <li>OpenAI announces new model</li>
        <li>Tech stocks hit all-time high</li>
        <li>Quantum computing breakthrough</li>
    `;
}

// Call initially
setTimeout(fetchWeather, 2000);
setTimeout(fetchNews, 1000);

// Setup QWebChannel Bridge
window.onload = function() {
    if (typeof qt != 'undefined') {
        new QWebChannel(qt.webChannelTransport, function (channel) {
            backend = channel.objects.backend;
            
            // Listen for signals from Python
            if (backend.stats_updated) backend.stats_updated.connect(updateStats);
            if (backend.network_battery_updated) backend.network_battery_updated.connect(updateNetworkBattery);
            if (backend.chat_message_received) backend.chat_message_received.connect(updateChat);
            if (backend.terminal_log_received) backend.terminal_log_received.connect(updateTerminalLog);
            if (backend.mobile_connection_info_received) backend.mobile_connection_info_received.connect(updateMobileConnectionInfo);
            
            // Request mobile connection info on start
            if (backend.request_mobile_connection_info) backend.request_mobile_connection_info();
        });
    }
};

function quickAction(action) {
    if (backend) {
        backend.execute_quick_action(action);
    }
}

function sendMessage() {
    const input = document.getElementById('chat-input');
    const text = input.value.trim();
    if (text !== "" && backend) {
        backend.receive_text_command(text);
        updateChat("User", text); // Show locally
        input.value = "";
    }
}

function updateStats(cpu, ram, disk, load) {
    document.getElementById('cpu-val').innerText = cpu + '% Normal';
    
    // Convert RAM GB used to percentage assuming 16GB total for display
    let ramPct = Math.round(Math.min((ram / 16) * 100, 100)); 
    document.getElementById('ram-val').innerText = ramPct + '% Normal';
}

function updateNetworkBattery(dl, ul, batt) {
    document.getElementById('battery-val').innerText = batt + '%';
    document.getElementById('dl-speed').innerText = "Connected";
}

function updateTerminalLog(log_text) {
    const consoleOutput = document.getElementById('console-output');
    if (consoleOutput) {
        const cursor = document.getElementById('console-cursor');
        const newLog = document.createElement('div');
        newLog.style.marginTop = "2px";
        newLog.innerHTML = `<span style="color: #4caf50;">></span> ${log_text}`;
        
        if (cursor) {
            consoleOutput.insertBefore(newLog, cursor);
        } else {
            consoleOutput.appendChild(newLog);
        }
        consoleOutput.scrollTop = consoleOutput.scrollHeight;
    }
}

function updateMobileConnectionInfo(ip_port, pin) {
    const ipElem = document.getElementById('mobile-ip-val');
    if (ipElem) ipElem.innerText = ip_port;
    const pinElem = document.getElementById('mobile-pin-val');
    if (pinElem) pinElem.innerText = pin;
}

function updateChat(sender, text) {
    const bubble = document.getElementById('chat-bubble');
    if (bubble) {
        if (sender.toLowerCase() === 'user' || sender.toLowerCase() === 'me') {
            bubble.innerText = "Me: " + text;
            bubble.style.color = "#a38ba6"; // Muted color for user
        } else {
            bubble.innerText = "UGI: " + text;
            bubble.style.color = "#fff"; // Bright for AI
        }
    }
}

// Ignore unimplemented signals cleanly
window.append_log = function(msg) {};
window.update_state = function(state) {};
window.update_uptime = function(uptime, cmds, load) {};
window.update_voice = function(amplitude) {
    targetOrbScale = 1.0 + (amplitude * 0.5); // Pulse effect based on audio
};

// ==========================================
// PURE CANVAS 3D HOLOGRAM ORB
// ==========================================
let orbScale = 1.0;
let targetOrbScale = 1.0;

function initHologram() {
    const container = document.getElementById('hologram-container');
    if (!container) return;
    
    // Hide placeholder
    const placeholder = document.getElementById('orb-placeholder');
    if (placeholder) placeholder.style.display = 'none';

    // Create Canvas with High DPI Support for Perfect Sharpness
    const canvas = document.createElement('canvas');
    const size = 450;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.maxWidth = size + 'px';
    canvas.style.maxHeight = size + 'px';
    canvas.style.objectFit = 'contain';
    container.appendChild(canvas);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);

    // Generate Particles (Increased density for a perfect look)
    const particles = [];
    const particleCount = 1800;
    for(let i=0; i<particleCount; i++) {
        const theta = Math.random() * 2 * Math.PI;
        const phi = Math.acos(Math.random() * 2 - 1);
        const r = 160; 
        
        const x = r * Math.sin(phi) * Math.cos(theta);
        const y = r * Math.sin(phi) * Math.sin(theta);
        const z = r * Math.cos(phi);
        
        particles.push({x, y, z});
    }

    let angleX = 0;
    let angleY = 0;

    function render() {
        ctx.clearRect(0, 0, size, size);
        
        angleX += 0.002;
        angleY += 0.003;
        
        // Smooth scale interpolation for pulse effect
        orbScale += (targetOrbScale - orbScale) * 0.1;
        targetOrbScale += (1.0 - targetOrbScale) * 0.05;

        const cx = size / 2;
        const cy = size / 2;
        const fov = 350;

        // Parse theme color dynamically for perfect integration
        const themeColor = getComputedStyle(document.documentElement).getPropertyValue('--pink').trim() || '#0A84FF';
        let r_val = 10, g_val = 132, b_val = 255;
        if (themeColor.startsWith('#')) {
            let hex = themeColor.replace('#', '');
            if (hex.length === 3) hex = hex.split('').map(c => c + c).join('');
            if (hex.length === 6) {
                r_val = parseInt(hex.substring(0, 2), 16);
                g_val = parseInt(hex.substring(2, 4), 16);
                b_val = parseInt(hex.substring(4, 6), 16);
            }
        } else if (themeColor.startsWith('rgb')) {
            const rgbMatches = themeColor.match(/\d+/g);
            if (rgbMatches && rgbMatches.length >= 3) {
                r_val = parseInt(rgbMatches[0]);
                g_val = parseInt(rgbMatches[1]);
                b_val = parseInt(rgbMatches[2]);
            }
        }

        // Draw glowing core
        const rad = 130 * orbScale;
        const gradient = ctx.createRadialGradient(cx, cy, 0, cx, cy, rad);
        gradient.addColorStop(0, `rgba(${r_val}, ${g_val}, ${b_val}, 0.5)`);
        gradient.addColorStop(1, `rgba(${r_val}, ${g_val}, ${b_val}, 0)`);
        
        ctx.fillStyle = gradient;
        ctx.beginPath();
        ctx.arc(cx, cy, rad, 0, Math.PI * 2);
        ctx.fill();

        // Draw 3D particles
        for(let i=0; i<particles.length; i++) {
            let p = particles[i];
            
            // Rotate Y
            let cosY = Math.cos(angleY);
            let sinY = Math.sin(angleY);
            let x1 = p.x * cosY - p.z * sinY;
            let z1 = p.z * cosY + p.x * sinY;
            
            // Rotate X
            let cosX = Math.cos(angleX);
            let sinX = Math.sin(angleX);
            let y2 = p.y * cosX - z1 * sinX;
            let z2 = z1 * cosX + p.y * sinX;
            
            // Apply Audio Scale
            let x3 = x1 * orbScale;
            let y3 = y2 * orbScale;
            let z3 = z2 * orbScale;
            
            // 3D to 2D Projection
            const scale = fov / (fov + z3 + 100);
            const px = cx + x3 * scale;
            const py = cy + y3 * scale;
            
            // Size mapping based on depth
            const pSize = Math.max(0.5, ((z3 + 200) / 100) * 0.9);
            
            // Draw dot
            ctx.fillStyle = `rgba(${r_val}, ${g_val}, ${b_val}, ${scale})`;
            ctx.beginPath();
            ctx.arc(px, py, pSize, 0, Math.PI * 2);
            ctx.fill();
        }
        
        requestAnimationFrame(render);
    }
    render();
}

// Memory Modal Logic
function openMemoryModal() {
    const modal = document.getElementById('memory-modal');
    if(modal) {
        modal.style.display = 'flex';
        setTimeout(() => modal.classList.add('active'), 10);
    }
}

function closeMemoryModal() {
    const modal = document.getElementById('memory-modal');
    if(modal) {
        modal.classList.remove('active');
        setTimeout(() => modal.style.display = 'none', 300);
    }
}

// Logs Modal Logic
function openLogsModal() {
    const modal = document.getElementById('logs-modal');
    if(modal) {
        modal.style.display = 'flex';
        setTimeout(() => modal.classList.add('active'), 10);
    }
}

function closeLogsModal() {
    const modal = document.getElementById('logs-modal');
    if(modal) {
        modal.classList.remove('active');
        setTimeout(() => modal.style.display = 'none', 300);
    }
}

// Neural Visualizer Modal Logic
function openNeuralModal() {
    const modal = document.getElementById('neural-modal');
    if(modal) {
        modal.style.display = 'flex';
        setTimeout(() => modal.classList.add('active'), 10);
    }
}

function closeNeuralModal() {
    const modal = document.getElementById('neural-modal');
    if(modal) {
        modal.classList.remove('active');
        setTimeout(() => modal.style.display = 'none', 300);
    }
}

// Override Protocols Modal Logic
function openOverrideModal() {
    const modal = document.getElementById('override-modal');
    if(modal) {
        modal.style.display = 'flex';
        setTimeout(() => modal.classList.add('active'), 10);
    }
}

function closeOverrideModal() {
    const modal = document.getElementById('override-modal');
    if(modal) {
        modal.classList.remove('active');
        setTimeout(() => modal.style.display = 'none', 300);
    }
}

// Features Modal Logic
function openFeaturesModal() {
    const modal = document.getElementById('features-modal');
    if(modal) {
        modal.style.display = 'flex';
        setTimeout(() => modal.classList.add('active'), 10);
    }
}

function closeFeaturesModal() {
    const modal = document.getElementById('features-modal');
    if(modal) {
        modal.classList.remove('active');
        setTimeout(() => modal.style.display = 'none', 300);
    }
}

// Vision Modal Logic
function openVisionModal() {
    const modal = document.getElementById('vision-modal');
    if(modal) { modal.style.display = 'flex'; setTimeout(() => modal.classList.add('active'), 10); }
}
function closeVisionModal() {
    const modal = document.getElementById('vision-modal');
    if(modal) { modal.classList.remove('active'); setTimeout(() => modal.style.display = 'none', 300); }
}

// Agent Modal Logic
function openAgentModal() {
    const modal = document.getElementById('agent-modal');
    if(modal) { modal.style.display = 'flex'; setTimeout(() => modal.classList.add('active'), 10); }
}
function closeAgentModal() {
    const modal = document.getElementById('agent-modal');
    if(modal) { modal.classList.remove('active'); setTimeout(() => modal.style.display = 'none', 300); }
}

function spawnAgent() {
    const input = document.getElementById('agent-task-input');
    const task = input.value.trim();
    if (task === '') return;
    
    // Update UI
    const list = document.getElementById('active-agents-list');
    list.innerHTML = `<div style="color: #4caf50; padding: 10px; background: rgba(76,175,80,0.1); border: 1px solid rgba(76,175,80,0.3); border-radius: 6px; margin-bottom: 10px;">🟢 <b>Agent-Alpha:</b> ${task} (Running...)</div>` + list.innerHTML.replace('<i>No sub-agents currently active.</i>', '');
    input.value = '';
    
    // Send to Python
    if (backend) {
        backend.spawn_agent(task);
    }
}

// Development Agent Modal Logic
function openDevAgentModal() {
    const modal = document.getElementById('dev-agent-modal');
    if(modal) { modal.style.display = 'flex'; setTimeout(() => modal.classList.add('active'), 10); }
}
function closeDevAgentModal() {
    const modal = document.getElementById('dev-agent-modal');
    if(modal) { modal.classList.remove('active'); setTimeout(() => modal.style.display = 'none', 300); }
}

function spawnDevAgent() {
    const input = document.getElementById('dev-agent-task-input');
    const task = input.value.trim();
    if (task === '') return;
    
    // Update UI
    const list = document.getElementById('active-dev-agents-list');
    list.innerHTML = `<div style="color: #00bcd4; padding: 10px; background: rgba(0,188,212,0.1); border: 1px solid rgba(0,188,212,0.3); border-radius: 6px; margin-bottom: 10px;">🛠️ <b>Dev-Agent:</b> ${task} (Coding...)</div>` + list.innerHTML.replace('<i>No dev agents currently coding.</i>', '');
    input.value = '';
    
    // Send to Python (re-using the same backend endpoint but prefixing it)
    if (backend) {
        backend.spawn_agent("CODE DEVELOPMENT TASK: " + task);
    }
}

// Business Agent Modal Logic
function openBusinessAgentModal() {
    const modal = document.getElementById('business-agent-modal');
    if(modal) { modal.style.display = 'flex'; setTimeout(() => modal.classList.add('active'), 10); }
}
function closeBusinessAgentModal() {
    const modal = document.getElementById('business-agent-modal');
    if(modal) { modal.classList.remove('active'); setTimeout(() => modal.style.display = 'none', 300); }
}

function spawnBusinessAgent() {
    const input = document.getElementById('biz-agent-task-input');
    const task = input.value.trim();
    if (task === '') return;
    
    // Update UI
    const list = document.getElementById('active-biz-agents-list');
    list.innerHTML = `<div style="color: #ffc107; padding: 10px; background: rgba(255,193,7,0.1); border: 1px solid rgba(255,193,7,0.3); border-radius: 6px; margin-bottom: 10px;">📊 <b>Biz-Agent:</b> ${task} (Analyzing...)</div>` + list.innerHTML.replace('<i>No business agents currently working.</i>', '');
    input.value = '';
    
    // Send to Python
    if (backend) {
        backend.spawn_agent("BUSINESS ANALYSIS TASK: " + task);
    }
}

// Console Modal Logic
function openConsoleModal() {
    const modal = document.getElementById('console-modal');
    if(modal) { modal.style.display = 'flex'; setTimeout(() => modal.classList.add('active'), 10); }
}
function closeConsoleModal() {
    const modal = document.getElementById('console-modal');
    if(modal) { modal.classList.remove('active'); setTimeout(() => modal.style.display = 'none', 300); }
}

// Proactive Modal Logic
function openProactiveModal() {
    const modal = document.getElementById('proactive-modal');
    if(modal) { modal.style.display = 'flex'; setTimeout(() => modal.classList.add('active'), 10); }
}
function closeProactiveModal() {
    const modal = document.getElementById('proactive-modal');
    if(modal) { modal.classList.remove('active'); setTimeout(() => modal.style.display = 'none', 300); }
}

// Initialize Hologram slightly after load
setTimeout(initHologram, 500);

function saveSettings() {
    const themeSelect = document.getElementById('theme-select');
    const statusMsg = document.getElementById('settings-status');
    const root = document.documentElement;

    if (themeSelect.value === 'cyan') {
        root.style.setProperty('--pink', '#00ffff');
        root.style.setProperty('--purple', '#0077ff');
    } else if (themeSelect.value === 'sivi') {
        root.style.setProperty('--pink', '#ff2a70');
        root.style.setProperty('--purple', '#b026ff');
    } else {
        root.style.setProperty('--pink', '#0A84FF');
        root.style.setProperty('--purple', '#5E5CE6');
    }

    statusMsg.style.display = 'block';
    setTimeout(() => {
        statusMsg.style.display = 'none';
    }, 2000);
}

// NEXUS CORE: Live Neural Feed Simulation
const nexusLogs = [
    "Establishing multi-threaded quantum tunnel...",
    "Bypassing standard heuristic filters...",
    "Allocating 4096 qubit processing clusters.",
    "WARN: Unidentified anomaly detected in sector 7G.",
    "Auto-resolving conflicting neural weights...",
    "Syncing temporal data streams -> 100% complete.",
    "Activating deep-learning subroutines...",
    "Optimizing matrix multiplication tensors...",
    "Connection to UGI mainframe: SECURE."
];

let nexusLogIndex = 0;
setInterval(() => {
    const terminal = document.getElementById('nexus-terminal');
    if(terminal && document.getElementById('page-nexus').classList.contains('active')) {
        const p = document.createElement('div');
        const timestamp = new Date().toISOString().substring(11, 23);
        const logLine = nexusLogs[Math.floor(Math.random() * nexusLogs.length)];
        const hexCode = "[0x" + Math.floor(Math.random()*16777215).toString(16).toUpperCase().padStart(6, '0') + "]";
        
        p.innerHTML = `<span style="color:#888;">${timestamp}</span> <span style="color:var(--pink);">${hexCode}</span> ${logLine}`;
        p.style.marginBottom = "5px";
        p.style.opacity = "0";
        p.style.transition = "opacity 0.3s";
        
        terminal.appendChild(p);
        
        if(terminal.children.length > 15) terminal.removeChild(terminal.firstChild);
        terminal.scrollTop = terminal.scrollHeight;
        setTimeout(() => p.style.opacity = "1", 50);
    }
}, 1500);

// Elite Protocols Trigger
function triggerProtocol(type) {
    const terminal = document.getElementById('nexus-terminal');
    if(!terminal) return;
    
    let logs = [];
    if(type === 'bio') {
        logs = [
            "INITIATING BIO-METRIC HANDSHAKE...",
            "Connecting to wearable devices [Apple Watch / Oura]...",
            "Heart Rate: 78 BPM | Stress Level: NORMAL",
            "Cortisol baseline established.",
            "UGI Empathy Protocol: ACTIVATED."
        ];
    } else if(type === 'predict') {
        logs = [
            "CALIBRATING PREDICTIVE ENGINE...",
            "Analyzing user micro-expressions and keystroke dynamics.",
            "Pattern recognition confidence: 99.8%",
            "Pre-caching likely user queries...",
            "Predictive Engine: ACTIVE."
        ];
    } else if(type === 'orbital') {
        logs = [
            "ESTABLISHING ORBITAL UPLINK...",
            "Routing through secure Starlink satellite cluster X-4...",
            "Global Threat Map: NOMINAL",
            "Local firewall fortified against external pings.",
            "Orbital Sentry: STANDBY."
        ];
    } else if(type === 'override') {
        logs = [
            "WARNING: NEURAL OVERRIDE INITIATED",
            "Bypassing hardware safety limits...",
            "Allocating 100% Core VRAM to UGI Matrix.",
            "Clock speeds pushed to 5.4GHz. Cooling fans engaged.",
            "ROOT ACCESS GRANTED."
        ];
    }

    logs.forEach((log, index) => {
        setTimeout(() => {
            const p = document.createElement('div');
            const timestamp = new Date().toISOString().substring(11, 23);
            p.innerHTML = `<span style="color:#888;">${timestamp}</span> <span style="color:#fff; background:var(--pink); padding:0 4px;">SYS_OVERRIDE</span> <span style="color:#fff; font-weight:bold;">${log}</span>`;
            p.style.marginBottom = "5px";
            terminal.appendChild(p);
            if(terminal.children.length > 15) terminal.removeChild(terminal.firstChild);
            terminal.scrollTop = terminal.scrollHeight;
        }, index * 800);
    });
}

// =========================================================================
// ADVANCED SCI-FI FEATURES: PARTICLES, WEBCAM, AUDIO VISUALIZER
// =========================================================================

// 1. Interactive Particle Background
function initParticles() {
    const canvas = document.getElementById('particles-bg');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let width = canvas.width = window.innerWidth;
    let height = canvas.height = window.innerHeight;
    
    window.addEventListener('resize', () => {
        width = canvas.width = window.innerWidth;
        height = canvas.height = window.innerHeight;
    });

    const particles = [];
    for(let i=0; i<80; i++) {
        particles.push({
            x: Math.random() * width,
            y: Math.random() * height,
            vx: (Math.random() - 0.5) * 1.5,
            vy: (Math.random() - 0.5) * 1.5,
            radius: Math.random() * 2 + 1
        });
    }

    let mouse = { x: null, y: null };
    window.addEventListener('mousemove', e => { mouse.x = e.x; mouse.y = e.y; });
    window.addEventListener('mouseout', () => { mouse.x = null; mouse.y = null; });

    function animateParticles() {
        ctx.clearRect(0, 0, width, height);
        ctx.fillStyle = 'rgba(0, 229, 255, 0.5)';
        
        for(let i=0; i<particles.length; i++) {
            let p = particles[i];
            p.x += p.vx; p.y += p.vy;
            
            if(p.x < 0 || p.x > width) p.vx *= -1;
            if(p.y < 0 || p.y > height) p.vy *= -1;
            
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
            ctx.fill();
            
            // Connect to mouse
            if(mouse.x != null) {
                let dx = mouse.x - p.x;
                let dy = mouse.y - p.y;
                let dist = Math.sqrt(dx*dx + dy*dy);
                if(dist < 150) {
                    ctx.beginPath();
                    ctx.strokeStyle = `rgba(0, 229, 255, ${1 - dist/150})`;
                    ctx.lineWidth = 1;
                    ctx.moveTo(p.x, p.y);
                    ctx.lineTo(mouse.x, mouse.y);
                    ctx.stroke();
                }
            }
            
            // Connect to other particles
            for(let j=i+1; j<particles.length; j++) {
                let p2 = particles[j];
                let dx = p2.x - p.x;
                let dy = p2.y - p.y;
                let dist = Math.sqrt(dx*dx + dy*dy);
                if(dist < 100) {
                    ctx.beginPath();
                    ctx.strokeStyle = `rgba(255, 42, 112, ${0.5 - dist/200})`;
                    ctx.lineWidth = 0.5;
                    ctx.moveTo(p.x, p.y);
                    ctx.lineTo(p2.x, p2.y);
                    ctx.stroke();
                }
            }
        }
        requestAnimationFrame(animateParticles);
    }
    animateParticles();
}

// 2. Audio Visualizer (Auto-starts)
async function initAudio() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const audioCanvas = document.getElementById('audio-visualizer');
        if (audioCanvas) {
            const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const analyser = audioCtx.createAnalyser();
            const source = audioCtx.createMediaStreamSource(stream);
            source.connect(analyser);
            
            analyser.fftSize = 64;
            const bufferLength = analyser.frequencyBinCount;
            const dataArray = new Uint8Array(bufferLength);
            
            const canvasCtx = audioCanvas.getContext('2d');
            audioCanvas.width = audioCanvas.offsetWidth;
            audioCanvas.height = audioCanvas.offsetHeight;

            function drawAudio() {
                requestAnimationFrame(drawAudio);
                analyser.getByteFrequencyData(dataArray);
                
                canvasCtx.clearRect(0, 0, audioCanvas.width, audioCanvas.height);
                
                const barWidth = (audioCanvas.width / bufferLength) * 2.5;
                let barHeight;
                let x = 0;
                
                for(let i = 0; i < bufferLength; i++) {
                    barHeight = dataArray[i] / 2;
                    canvasCtx.fillStyle = `rgb(${barHeight + 100}, 42, 112)`;
                    canvasCtx.fillRect(x, audioCanvas.height - barHeight/2, barWidth, barHeight/2);
                    x += barWidth + 2;
                }
            }
            drawAudio();
        }
    } catch (err) {
        console.warn("Audio access denied: ", err);
    }
}

// 3. Web-Camera Scanner (Manual Start)
async function startWebcam() {
    const startScreen = document.getElementById('webcam-start-screen');
    const video = document.getElementById('webcam-feed');
    const hud = document.getElementById('webcam-hud');
    const rec = document.getElementById('rec-indicator');
    const status = document.getElementById('webcam-status');
    
    if(startScreen) startScreen.style.display = 'none';
    if(hud) hud.style.opacity = '1';
    
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        if (video) {
            video.srcObject = stream;
            await video.play();
            video.style.opacity = '0.8';
            if(rec) rec.style.display = 'inline';
            
            // Fake "Identification" process
            if(status) status.innerText = "SCANNING VITAL SIGNATURES...";
            
            setTimeout(() => {
                if(status) {
                    status.innerText = "USER IDENTIFIED: ADMIN";
                    status.style.color = "#fff";
                    status.style.background = "var(--pink)";
                }
            }, 3000);
        }
    } catch (err) {
        console.warn("Camera access denied: ", err);
        if(status) {
            status.innerText = "CAMERA ACCESS DENIED";
            status.style.color = "red";
        }
    }
}

// ==========================================
// 3D QUANTUM NEURAL NEXUS (Three.js)
// ==========================================
let nexusScene, nexusCamera, nexusRenderer, nexusParticles, nexusCore;

function initNexus3D() {
    const container = document.getElementById('nexus-3d-container');
    if (!container || typeof THREE === 'undefined') return;

    container.innerHTML = ''; // Clear existing

    nexusScene = new THREE.Scene();
    nexusScene.fog = new THREE.FogExp2(0x020308, 0.001);

    nexusCamera = new THREE.PerspectiveCamera(75, container.clientWidth / container.clientHeight, 0.1, 2000);
    nexusCamera.position.z = 400;

    nexusRenderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    nexusRenderer.setSize(container.clientWidth, container.clientHeight);
    nexusRenderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(nexusRenderer.domElement);

    // 1. The Core (Icosahedron)
    const coreGeometry = new THREE.IcosahedronGeometry(60, 1);
    const coreMaterial = new THREE.MeshBasicMaterial({ 
        color: 0x00e5ff, 
        wireframe: true, 
        transparent: true, 
        opacity: 0.3 
    });
    nexusCore = new THREE.Mesh(coreGeometry, coreMaterial);
    nexusScene.add(nexusCore);

    // Glow for core
    const glowGeo = new THREE.SphereGeometry(70, 32, 32);
    const glowMat = new THREE.MeshBasicMaterial({
        color: 0xff2a70,
        transparent: true,
        opacity: 0.1,
        blending: THREE.AdditiveBlending
    });
    const glowMesh = new THREE.Mesh(glowGeo, glowMat);
    nexusCore.add(glowMesh);

    // 2. Neural Cloud Particles
    const particleCount = 3000;
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);
    
    const color1 = new THREE.Color(0x00e5ff); // Cyan
    const color2 = new THREE.Color(0xff2a70); // Pink

    for(let i = 0; i < particleCount * 3; i += 3) {
        // Spherical distribution
        const r = 100 + Math.random() * 300;
        const theta = 2 * Math.PI * Math.random();
        const phi = Math.acos(2 * Math.random() - 1);
        
        positions[i] = r * Math.sin(phi) * Math.cos(theta);
        positions[i+1] = r * Math.sin(phi) * Math.sin(theta);
        positions[i+2] = r * Math.cos(phi);

        // Mix colors based on radius
        const mixRatio = Math.random();
        const mixedColor = color1.clone().lerp(color2, mixRatio);
        
        colors[i] = mixedColor.r;
        colors[i+1] = mixedColor.g;
        colors[i+2] = mixedColor.b;
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));

    const material = new THREE.PointsMaterial({
        size: 3,
        vertexColors: true,
        transparent: true,
        opacity: 0.8,
        blending: THREE.AdditiveBlending,
        sizeAttenuation: true
    });

    nexusParticles = new THREE.Points(geometry, material);
    nexusScene.add(nexusParticles);

    // Connections (Lines)
    const lineGeo = new THREE.BufferGeometry();
    const linePos = [];
    for(let i=0; i<300; i+=3) {
        linePos.push(positions[i], positions[i+1], positions[i+2]);
        linePos.push(positions[i+3], positions[i+4], positions[i+5]);
    }
    lineGeo.setAttribute('position', new THREE.Float32BufferAttribute(linePos, 3));
    const lineMat = new THREE.LineBasicMaterial({
        color: 0x00e5ff,
        transparent: true,
        opacity: 0.15,
        blending: THREE.AdditiveBlending
    });
    const lines = new THREE.LineSegments(lineGeo, lineMat);
    nexusParticles.add(lines);

    // Handle Resize
    window.addEventListener('resize', () => {
        if(container && nexusCamera && nexusRenderer) {
            nexusCamera.aspect = container.clientWidth / container.clientHeight;
            nexusCamera.updateProjectionMatrix();
            nexusRenderer.setSize(container.clientWidth, container.clientHeight);
        }
    });

    // Mouse Interaction
    let mouseX = 0;
    let mouseY = 0;
    const pageNexus = document.getElementById('page-nexus');
    if (pageNexus) {
        pageNexus.addEventListener('mousemove', (e) => {
            mouseX = (e.clientX - window.innerWidth / 2) * 0.5;
            mouseY = (e.clientY - window.innerHeight / 2) * 0.5;
        });
    }

    // Animation Loop
    function animate() {
        requestAnimationFrame(animate);
        
        nexusCore.rotation.x += 0.005;
        nexusCore.rotation.y += 0.01;
        
        nexusParticles.rotation.y += 0.001;
        nexusParticles.rotation.z += 0.0005;

        nexusCamera.position.x += (mouseX - nexusCamera.position.x) * 0.05;
        nexusCamera.position.y += (-mouseY - nexusCamera.position.y) * 0.05;
        nexusCamera.lookAt(nexusScene.position);
        
        nexusRenderer.render(nexusScene, nexusCamera);
    }
    animate();
}

// Initialize advanced features
setTimeout(() => {
    initParticles();
    initAudio();
    initNexus3D();
}, 1000);
