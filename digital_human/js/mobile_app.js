let currentToken = "";
try {
    currentToken = localStorage.getItem("ugi_token") || "";
} catch(e) {
    console.warn("localStorage disabled");
}

window.onerror = function(msg, url, line) {
    alert("JS Error: " + msg + "\nLine: " + line);
};
let ws = null;
let monitorWs = null;

let sysChart = null;
function initChart() {
    if (sysChart) return;
    const ctx = document.getElementById('sysChart').getContext('2d');
    sysChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array(30).fill(''),
            datasets: [{
                label: 'CPU %',
                data: Array(30).fill(0),
                borderColor: '#00f3ff',
                tension: 0.4,
                pointRadius: 0
            }, {
                label: 'RAM %',
                data: Array(30).fill(0),
                borderColor: '#ff003c',
                tension: 0.4,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            scales: {
                y: { min: 0, max: 100, ticks: { color: '#8d99ae' }, grid: { color: '#1a1a2e' } },
                x: { ticks: { display: false }, grid: { display: false } }
            },
            plugins: { legend: { labels: { color: '#e0fbfc' } } }
        }
    });
}

function updateChart(cpu, ram) {
    if (!sysChart) initChart();
    sysChart.data.datasets[0].data.push(cpu);
    sysChart.data.datasets[0].data.shift();
    sysChart.data.datasets[1].data.push(ram);
    sysChart.data.datasets[1].data.shift();
    sysChart.update('none');
}

async function fetchHistory() {
    try {
        const res = await fetch(`/api/history`, {
            headers: { "Authorization": "Bearer " + currentToken }
        });
        if (res.ok) {
            const data = await res.json();
            const chatBox = document.getElementById('chat-history');
            chatBox.innerHTML = '';
            data.history.forEach(msg => {
                const sender = msg.role === 'user' ? 'You' : 'System';
                appendChat(sender, msg.content);
            });
        }
    } catch(e) { console.error(e); }
}

async function viewWebcam() {
    const status = document.getElementById('upload-status');
    status.innerText = "Capturing webcam...";
    try {
        const res = await fetch(`/api/webcam`, {
            headers: { "Authorization": "Bearer " + currentToken }
        });
        if (res.ok) {
            const data = await res.json();
            document.getElementById('webcam-img').src = "data:image/jpeg;base64," + data.image;
            document.getElementById('webcam-modal').classList.remove('hidden');
            status.innerText = "";
        } else {
            status.innerText = "Webcam error.";
        }
    } catch(e) {
        status.innerText = "Connection failed.";
    }
}

async function setBrightness(val) {
    try {
        await fetch("/api/brightness", {
            method: "POST",
            headers: { 
                "Content-Type": "application/json",
                "Authorization": "Bearer " + currentToken
            },
            body: JSON.stringify({ level: parseInt(val) })
        });
    } catch (e) {
        console.error("Failed to set brightness");
    }
}

const authScreen = document.getElementById("auth-screen");
const mainScreen = document.getElementById("main-screen");
const pinInput = document.getElementById("pin-input");
const authError = document.getElementById("auth-error");

// Auto Login from QR Code URL
const urlParams = new URLSearchParams(window.location.search);
const autoPin = urlParams.get('pin');
if (autoPin) {
    pinInput.value = autoPin;
    setTimeout(() => pair_device(autoPin), 500);
}

// UI Elements
const connectionDot = document.getElementById("connection-dot");
const connectionText = document.getElementById("connection-text");
const assistantState = document.getElementById("assistant-state");
const chatHistory = document.getElementById("chat-history");
const chatInput = document.getElementById("chat-input");

// Tab Switcher
function switchTab(tabId, element) {
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.getElementById('tab-' + tabId).classList.add('active');
    
    // Fallback if element is not passed, find the button by its onclick attribute
    if (element) {
        element.classList.add('active');
    } else {
        const btn = document.querySelector(`.nav-btn[onclick*="${tabId}"]`);
        if (btn) btn.classList.add('active');
    }
}

// Auth
if (currentToken) authenticate_with_token(currentToken);
document.getElementById("login-btn").onclick = () => {
    const p = pinInput.value.trim();
    if (p) pair_device(p);
};

async function pair_device(pin) {
    try {
        const res = await fetch("/api/pair", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ pin })
        });
        if (res.ok) {
            const data = await res.json();
            currentToken = data.token;
            try { localStorage.setItem("ugi_token", currentToken); } catch(e){}
            authenticate_with_token(currentToken);
        } else {
            authError.classList.remove("hidden");
            try { localStorage.removeItem("ugi_token"); } catch(e){}
        }
    } catch (e) {
        authError.innerText = "CONNECTION FAILED";
        authError.classList.remove("hidden");
    }
}

function authenticate_with_token(token) {
    authScreen.classList.remove("active");
    mainScreen.classList.add("active");
    connectWebSocket();
    connectMonitorWebSocket();
}

// WebSockets
function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${protocol}://${window.location.host}/ws?token=${currentToken}`);
    
    ws.onopen = () => {
        connectionDot.className = "dot connected";
        connectionText.innerText = "Online";
        appendChat("System", "WebSocket link active.");
    };
    
    ws.onclose = () => {
        connectionDot.className = "dot disconnected";
        connectionText.innerText = "Offline";
        setTimeout(connectWebSocket, 3000);
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "state_change") {
            assistantState.innerText = data.state;
            if (data.state === "SPEAKING" || data.state === "LISTENING") {
                assistantState.parentElement.style.boxShadow = "0 0 50px var(--neon-blue)";
            } else {
                assistantState.parentElement.style.boxShadow = "0 0 30px var(--neon-blue)";
            }
        } else if (data.type === "chat") {
            appendChat("UGI", data.text);
        } else if (data.type === "intruder_alert") {
            const intruderSection = document.getElementById('intruder-section');
            const intruderImg = document.getElementById('intruder-image');
            const intruderTime = document.getElementById('intruder-time');
            
            if (intruderSection && intruderImg && intruderTime) {
                intruderSection.style.display = 'block';
                intruderImg.src = "data:image/jpeg;base64," + data.image;
                intruderTime.innerText = "Captured at: " + new Date().toLocaleTimeString();
            }
            
            showToast("⚠️ INTRUDER ALERT!", "error");
            if (navigator.vibrate) navigator.vibrate([300, 100, 300, 100, 300]);
        }
    };
}

function connectMonitorWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    monitorWs = new WebSocket(`${protocol}://${window.location.host}/ws/monitor?token=${currentToken}`);
    
    monitorWs.onmessage = (event) => {
        const stats = JSON.parse(event.data);
        document.getElementById('cpu-bar').style.width = stats.cpu + '%';
        document.getElementById('cpu-text').innerText = stats.cpu.toFixed(1) + '%';
        
        document.getElementById('ram-bar').style.width = stats.ram_percent + '%';
        document.getElementById('ram-text').innerText = stats.ram_text;
        
        let mbps = (stats.net_bytes_recv / 1024 / 1024).toFixed(2);
        document.getElementById('net-text').innerText = mbps + ' MB/s DL';
        
        document.getElementById('uptime-text').innerText = stats.uptime;
    };

    monitorWs.onclose = () => {
        setTimeout(connectMonitorWebSocket, 3000);
    };
}

// Toast Notification
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.innerText = message;
    toast.style.position = 'fixed';
    toast.style.bottom = '80px';
    toast.style.left = '50%';
    toast.style.transform = 'translateX(-50%)';
    toast.style.padding = '10px 20px';
    toast.style.borderRadius = '20px';
    toast.style.color = '#fff';
    toast.style.fontWeight = 'bold';
    toast.style.zIndex = '1000';
    toast.style.transition = 'opacity 0.3s';
    toast.style.background = type === 'error' ? 'var(--danger)' : 'var(--success)';
    toast.style.boxShadow = `0 0 10px ${type === 'error' ? 'var(--danger)' : 'var(--success)'}`;
    
    document.body.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 2000);
}

// Commands
async function sendCommand(command, action, extra = null) {
    if (!currentToken) return;
    
    // Haptic feedback
    if (navigator.vibrate) navigator.vibrate(50);
    
    if (command === 'app' && action === 'chrome' && !extra) {
        openChromeModal(); return;
    }
    
    // Security Prompt for Dangerous Commands
    if (command === 'power' && (action === 'shutdown' || action === 'restart')) {
        if (!confirm(`WARNING: Are you sure you want to ${action.toUpperCase()} the PC?`)) {
            return;
        }
        // Send the PIN along with power commands for backend verification
        extra = document.getElementById("pin-input").value;
    }
    
    try {
        const res = await fetch("/api/command", {
            method: "POST", 
            headers: { 
                "Content-Type": "application/json",
                "Authorization": "Bearer " + currentToken
            },
            body: JSON.stringify({ command, action, extra })
        });
        if (res.ok) {
            const data = await res.json();
            showToast(data.result || "Command sent");
        } else {
            showToast("Failed to send", "error");
        }
    } catch (e) { 
        console.error(e); 
        showToast("Network Error", "error");
    }
}

// Chat
async function sendChat() {
    if (!currentToken) return;
    const text = chatInput.value.trim();
    if (!text) return;
    
    appendChat("You", text);
    chatInput.value = "";
    
    try {
        await fetch("/api/chat", {
            method: "POST", 
            headers: { 
                "Content-Type": "application/json",
                "Authorization": "Bearer " + currentToken
            },
            body: JSON.stringify({ message: text, personality: "Professional", language: "en" })
        });
    } catch (e) { appendChat("System", "Failed to transmit."); }
}

function appendChat(sender, text) {
    const div = document.createElement("div");
    div.className = `chat-msg ${sender === 'You' ? 'user' : (sender === 'System' ? 'system' : 'assistant')}`;
    div.innerText = `${sender}: ${text}`;
    chatHistory.appendChild(div);
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

// Voice Simulation
const micBtn = document.getElementById("mic-btn");
function toggleVoice() {
    const isRecording = micBtn.classList.toggle("recording");
    if (isRecording) {
        sendCommand('voice', 'start_listen');
    } else {
        sendCommand('voice', 'stop_listen');
    }
}

// Terminal
const termOutput = document.getElementById("terminal-output");
const termInput = document.getElementById("term-input");

termInput.addEventListener('keypress', function (e) {
    if (e.key === 'Enter') sendTerminalCommand();
});

async function sendTerminalCommand() {
    const cmd = termInput.value.trim();
    if (!cmd) return;
    
    termOutput.innerHTML += `\n<span class="term-prompt">C:\\></span> ${cmd}\n`;
    termInput.value = "";
    termOutput.scrollTop = termOutput.scrollHeight;
    
    try {
        const res = await fetch("/api/terminal", {
            method: "POST", 
            headers: { 
                "Content-Type": "application/json",
                "Authorization": "Bearer " + currentToken
            },
            body: JSON.stringify({ cmd })
        });
        const data = await res.json();
        termOutput.innerText += data.output;
        termOutput.scrollTop = termOutput.scrollHeight;
    } catch (e) {
        termOutput.innerText += "Error executing command.\n";
    }
}

// Files
async function uploadFile(file) {
    if (!file) return;
    const status = document.getElementById('upload-status');
    status.innerText = "Uploading " + file.name + "...";
    
    const formData = new FormData();
    formData.append("file", file);
    
    try {
        const res = await fetch("/api/upload", { 
            method: "POST", 
            headers: {
                "Authorization": "Bearer " + currentToken
            },
            body: formData 
        });
        if (res.ok) status.innerText = "Upload Complete!";
        else status.innerText = "Upload Failed.";
    } catch (e) { status.innerText = "Error uploading."; }
}

function downloadScreenshot() {
    const status = document.getElementById('upload-status');
    status.innerText = "Taking screenshot...";
    // For file downloads requiring auth headers, we can fetch as blob, or just pass token in query since we configured depends(verify_jwt).
    // The server currently accepts token in query params automatically via FastAPI or we need to pass it? Wait, Depends(verify_jwt) uses HTTPBearer, which expects "Authorization: Bearer <token>" header, NOT query params.
    // For simple <a> tags or window.location, we must fetch() as blob to pass the header.
    fetch("/api/screenshot", {
        headers: { "Authorization": "Bearer " + currentToken }
    })
    .then(res => res.blob())
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = "screenshot.png";
        a.click();
        status.innerText = "Screenshot downloaded.";
    }).catch(e => {
        status.innerText = "Screenshot failed.";
    });
}

// Chrome Modal
const chromeModal = document.getElementById("chrome-modal");
const profileList = document.getElementById("profile-list");

async function openChromeModal() {
    chromeModal.classList.remove("hidden");
    profileList.innerHTML = "<p class='text-center'>Loading...</p>";
    try {
        const res = await fetch("/api/chrome_profiles", {
            headers: { "Authorization": "Bearer " + currentToken }
        });
        const profiles = await res.json();
        profileList.innerHTML = "";
        if (profiles.length === 0) profiles.push({dir: "", name: "Default Chrome"});
        
        profiles.forEach(p => {
            const btn = document.createElement("button");
            btn.className = "profile-btn";
            btn.innerHTML = `<i class="fa-brands fa-chrome"></i> <span>${p.name}</span>`;
            btn.onclick = () => { sendCommand('app', 'chrome', p.dir); closeChromeModal(); };
            profileList.appendChild(btn);
        });
} catch (e) { profileList.innerHTML = "<p class='error-text'>Failed to load.</p>"; }
}

function closeChromeModal() { chromeModal.classList.add("hidden"); }

// Face Setup via Native Camera (Works without HTTPS on local network)
function openFaceSetup() {
    document.getElementById("face-capture-input").click();
}

function handleFaceCapture(input) {
    const file = input.files[0];
    if (!file) return;

    const status = document.getElementById('upload-status');
    status.innerText = "Processing Face ID...";
    status.style.color = "var(--neon-blue)";

    const reader = new FileReader();
    reader.onload = async function(e) {
        const image_b64 = e.target.result;
        
        try {
            const res = await fetch("/api/register_face", {
                method: "POST",
                headers: { 
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + currentToken
                },
                body: JSON.stringify({ image_b64 })
            });
            
            if (res.ok) {
                status.innerText = "Face registered successfully!";
                status.style.color = "var(--success)";
                showToast("Face ID configured", "success");
            } else {
                status.innerText = "Failed to save face.";
                status.style.color = "var(--error)";
            }
        } catch (err) {
            status.innerText = "Network Error.";
            status.style.color = "var(--error)";
        }
    };
    reader.readAsDataURL(file);
}
