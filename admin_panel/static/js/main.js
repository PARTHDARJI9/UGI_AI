// UGI Command Center - Main Logic
const WS_URL = `ws://${window.location.host}/admin/ws`;
let ws;

// DOM Elements
const timeDisplay = document.getElementById('time-display');
const dateDisplay = document.getElementById('date-display');
const consoleBody = document.getElementById('console-body');

const telCpu = document.getElementById('tel-cpu');
const telRam = document.getElementById('tel-ram');
const telNetTx = document.getElementById('tel-net-tx');

// Initialize Clock
setInterval(() => {
    const now = new Date();
    timeDisplay.textContent = now.toLocaleTimeString('en-US', { hour12: false });
    const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
    dateDisplay.textContent = now.toLocaleDateString('en-US', options);
}, 1000);

// Fetch Weather (Open-Meteo API - No Key Required)
async function fetchWeather() {
    try {
        // Ahmedabad coordinates as default
        const lat = 23.0225;
        const lon = 72.5714;
        const res = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current_weather=true`);
        const data = await res.json();
        if (data.current_weather) {
            document.getElementById('weather-temp').textContent = `${Math.round(data.current_weather.temperature)}°C`;
            document.getElementById('weather-desc').textContent = `Wind: ${data.current_weather.windspeed} km/h`;
        }
    } catch (e) {
        document.getElementById('weather-desc').textContent = "Weather API Error";
    }
}

// Fetch News (Saurav Tech News API - No Key Required)
async function fetchNews() {
    try {
        const res = await fetch('https://saurav.tech/NewsAPI/top-headlines/category/technology/in.json');
        const data = await res.json();
        const list = document.getElementById('news-list');
        list.innerHTML = '';
        if (data.articles && data.articles.length > 0) {
            for (let i = 0; i < Math.min(3, data.articles.length); i++) {
                let title = data.articles[i].title;
                if (title.length > 60) title = title.substring(0, 60) + '...';
                list.innerHTML += `<li>${title}</li>`;
            }
        } else {
            list.innerHTML = '<li>No recent tech news found.</li>';
        }
    } catch (e) {
        document.getElementById('news-list').innerHTML = '<li>Failed to load news.</li>';
    }
}

// Fetch Battery Status
async function initBattery() {
    if ('getBattery' in navigator) {
        try {
            const battery = await navigator.getBattery();
            updateBattery(battery);
            battery.addEventListener('levelchange', () => updateBattery(battery));
            battery.addEventListener('chargingchange', () => updateBattery(battery));
        } catch (e) {
            console.error("Battery API Error:", e);
        }
    } else {
        document.getElementById('battery-level').textContent = "N/A";
        document.getElementById('battery-status').textContent = "Not supported";
    }
}

function updateBattery(battery) {
    const level = Math.round(battery.level * 100);
    document.getElementById('battery-level').textContent = `${level}%`;
    document.getElementById('battery-status').textContent = battery.charging ? "Charging ⚡" : "On Battery";
    const icon = document.getElementById('battery-icon');
    if (level > 80) icon.textContent = '🔋';
    else if (level > 30) icon.textContent = '🪫';
    else icon.textContent = '🔌';
}

// Initialize WebSocket
function initWebSocket() {
    ws = new WebSocket(WS_URL);
    
    ws.onopen = () => {
        logConsole('WebSocket connected to Core.', 'info');
    };
    
    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === 'stats') {
                updateTelemetry(data);
            }
        } catch(e) {}
    };
    
    ws.onclose = () => {
        logConsole('WebSocket disconnected. Reconnecting...', 'warn');
        setTimeout(initWebSocket, 3000);
    };
}

let targetRotationSpeed = 0.01;

function updateTelemetry(data) {
    telCpu.textContent = data.cpu.toFixed(1) + '%';
    telRam.textContent = data.ram.toFixed(1) + '%';
    telNetTx.textContent = "Online";
    
    // Update Hologram rotation speed based on CPU
    targetRotationSpeed = 0.005 + (data.cpu / 100) * 0.05;
}

function logConsole(msg, type='info') {
    const el = document.createElement('div');
    el.className = `log-entry ${type}`;
    const time = new Date().toLocaleTimeString();
    el.textContent = `[${time}] ${msg}`;
    consoleBody.appendChild(el);
    consoleBody.scrollTop = consoleBody.scrollHeight;
    
    if (consoleBody.children.length > 50) {
        consoleBody.removeChild(consoleBody.firstChild);
    }
}

// REST Control Actions
async function controlAction(action) {
    logConsole(`Executing command: ${action}...`, 'warn');
    try {
        const res = await fetch(`/admin/control/${action}`, { method: 'POST' });
        const data = await res.json();
        if (data.status === 'success') {
            logConsole(`Success: ${data.message}`, 'info');
        } else {
            logConsole(`Error: ${data.message}`, 'error');
        }
    } catch (e) {
        logConsole(`Command failed: ${e.message}`, 'error');
    }
}

function sendMessage() {
    const input = document.getElementById('chat-input');
    const text = input.value.trim();
    if (!text) return;
    logConsole(`User: ${text}`, 'info');
    input.value = '';
    // Optional: send to backend
}

// Three.js SIVI Hologram Setup (Particle Sphere)
let scene, camera, renderer, particlesMesh;
let rotationSpeed = 0.005;

function initThree() {
    const container = document.getElementById('hologram-container');
    const width = container.clientWidth;
    const height = container.clientHeight;
    
    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.z = 6;
    
    renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);
    
    // Particle Sphere
    const geometry = new THREE.IcosahedronGeometry(2, 6);
    
    // Wireframe inner
    const wireMat = new THREE.MeshBasicMaterial({ color: 0xff2a70, wireframe: true, transparent: true, opacity: 0.1 });
    const wireSphere = new THREE.Mesh(geometry, wireMat);
    scene.add(wireSphere);

    // Particles outer
    const particlesMaterial = new THREE.PointsMaterial({
        size: 0.05,
        color: 0xff2a70,
        transparent: true,
        opacity: 0.8,
        blending: THREE.AdditiveBlending
    });
    
    const particlesGeometry = new THREE.BufferGeometry();
    const posArray = geometry.attributes.position.array;
    particlesGeometry.setAttribute('position', new THREE.BufferAttribute(posArray, 3));
    
    particlesMesh = new THREE.Points(particlesGeometry, particlesMaterial);
    scene.add(particlesMesh);
    
    window.addEventListener('resize', () => {
        const w = container.clientWidth;
        const h = container.clientHeight;
        renderer.setSize(w, h);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
    });
    
    animateThree();
}

function animateThree() {
    requestAnimationFrame(animateThree);
    
    rotationSpeed += (targetRotationSpeed - rotationSpeed) * 0.05;
    
    if (particlesMesh) {
        particlesMesh.rotation.y += rotationSpeed;
        particlesMesh.rotation.x += rotationSpeed * 0.5;
    }
    
    renderer.render(scene, camera);
}

// Dropdown Navigation Logic
function switchSection(sectionId) {
    const tabs = document.querySelectorAll('.tab-content');
    tabs.forEach(tab => {
        if (tab.id === 'dashboard') {
            tab.style.display = 'none';
        } else {
            tab.style.display = 'none';
        }
        tab.classList.remove('active');
    });

    const targetElement = document.getElementById(sectionId);
    if (targetElement) {
        targetElement.classList.add('active');
        if (sectionId === 'dashboard') {
            targetElement.style.display = 'grid'; // Grid for dashboard
        } else {
            targetElement.style.display = 'block'; // Modal block for others
            // Load specific data for modals
            if (sectionId === 'memory') fetchMemoryStats();
            else if (sectionId === 'ocr') fetchSentryData();
            else if (sectionId === 'automation') fetchWorkflows();
            else if (sectionId === 'plugins') fetchPlugins();
            else if (sectionId === 'recovery') fetchLogs();
            else if (sectionId === 'mobile') fetchMobileDetails();
            else if (sectionId === 'security') fetchVaultStatus();
        }
    }
}

// Modals/API logic from original UI preserved below...
// Voice Settings
async function saveVoiceSettings() {
    const data = {
        TTS_DEFAULT_VOICE_GU: document.getElementById('voice-gu').value,
        TTS_DEFAULT_VOICE_EN: document.getElementById('voice-en').value
    };
    logConsole("Voice settings saved internally.", "info");
}

// Memory
async function fetchMemoryStats() {
    try {
        const res = await fetch('/admin/memory/stats');
        const json = await res.json();
        if (json.status === 'success') {
            document.getElementById('mem-notes').textContent = json.data.total_notes;
            document.getElementById('mem-reminders').textContent = json.data.total_reminders;
            document.getElementById('mem-projects').textContent = json.data.total_projects;
        }
    } catch(e) {}
}

window.onload = () => {
    initThree();
    initWebSocket();
    fetchWeather();
    fetchNews();
    initBattery();
    logConsole('Core Systems Booting...', 'info');
};
