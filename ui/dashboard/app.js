// ==========================================
// UGI AI COMMAND DECK 2.0 - FRONTEND ENGINE
// ==========================================

// Global State
let backend = null;
let currentSandboxReqId = null;

// ==========================================
// 1. THREE.JS PULSE CORE ANIMATION
// ==========================================
let scene, camera, renderer, coreMesh, rings = [];

let canvasCoreColor = '#00F0FF';
let canvasCoreSpeed = 1.0;

function initCanvasCoreFallback() {
    const container = document.getElementById('three-container');
    if (!container) return;
    container.innerHTML = '';
    const canvas = document.createElement('canvas');
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    container.appendChild(canvas);
    const ctx = canvas.getContext('2d');

    function resize() {
        canvas.width = container.clientWidth || 400;
        canvas.height = container.clientHeight || 220;
    }
    resize();
    window.addEventListener('resize', resize);

    let t = 0;
    function draw() {
        requestAnimationFrame(draw);
        t += 0.018 * canvasCoreSpeed;
        const w = canvas.width;
        const h = canvas.height;
        const cx = w / 2;
        const cy = h / 2;
        const r = Math.min(w, h) * 0.34;

        ctx.clearRect(0, 0, w, h);

        // Outer dashed HUD ring
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * 0.5);
        ctx.strokeStyle = canvasCoreColor;
        ctx.globalAlpha = 0.35;
        ctx.lineWidth = 1.5;
        ctx.setLineDash([8, 6]);
        ctx.beginPath();
        ctx.arc(0, 0, r * 1.15, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();

        // Inner rotating geodesic rings
        for (let i = 0; i < 3; i++) {
            ctx.save();
            ctx.translate(cx, cy);
            ctx.rotate(t * (i % 2 === 0 ? 0.8 : -0.6) + i * 1.05);
            ctx.scale(1, 0.42 + 0.12 * Math.sin(t + i));
            ctx.strokeStyle = canvasCoreColor;
            ctx.globalAlpha = 0.55;
            ctx.lineWidth = 1.4;
            ctx.beginPath();
            ctx.arc(0, 0, r * (0.78 + i * 0.1), 0, Math.PI * 2);
            ctx.stroke();
            ctx.restore();
        }

        // Core wireframe sphere
        ctx.save();
        ctx.translate(cx, cy);
        ctx.strokeStyle = canvasCoreColor;
        ctx.globalAlpha = 0.25;
        ctx.lineWidth = 1;
        for (let i = -2; i <= 2; i++) {
            const ry = r * 0.55 * Math.cos((i / 3) * Math.PI * 0.45);
            ctx.beginPath();
            ctx.ellipse(0, i * (r * 0.14), ry, ry * 0.3, 0, 0, Math.PI * 2);
            ctx.stroke();
        }
        ctx.restore();
    }
    draw();
}

function initThreeJS() {
    const container = document.getElementById('three-container');
    if (typeof THREE === 'undefined' || !container) {
        initCanvasCoreFallback();
        return;
    }
    try {
        scene = new THREE.Scene();

        // Camera
        camera = new THREE.PerspectiveCamera(45, (container.clientWidth || 400) / (container.clientHeight || 220), 0.1, 1000);
        camera.position.z = 5;

        // Renderer
        renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
        renderer.setSize(container.clientWidth || 400, container.clientHeight || 220);
        container.appendChild(renderer.domElement);

        // Core Sphere
        const geometry = new THREE.IcosahedronGeometry(1, 2);
        const material = new THREE.MeshBasicMaterial({
            color: 0x00f0ff,
            wireframe: true,
            transparent: true,
            opacity: 0.55
        });
        coreMesh = new THREE.Mesh(geometry, material);
        scene.add(coreMesh);

        // Orbiting Rings
        for (let i = 0; i < 3; i++) {
            const rGeo = new THREE.TorusGeometry(1.5 + (i * 0.3), 0.015, 16, 100);
            const rMat = new THREE.MeshBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.22 });
            const ring = new THREE.Mesh(rGeo, rMat);
            ring.rotation.x = Math.random() * Math.PI;
            ring.rotation.y = Math.random() * Math.PI;
            rings.push({ mesh: ring, speedX: (Math.random() - 0.5) * 0.02, speedY: (Math.random() - 0.5) * 0.02 });
            scene.add(ring);
        }

        // Animation Loop
        function animate() {
            requestAnimationFrame(animate);
            coreMesh.rotation.x += 0.005;
            coreMesh.rotation.y += 0.01;
            rings.forEach(r => {
                r.mesh.rotation.x += r.speedX;
                r.mesh.rotation.y += r.speedY;
            });
            renderer.render(scene, camera);
        }
        animate();

        // Handle resize
        window.addEventListener('resize', () => {
            if (!container || !container.clientWidth || !container.clientHeight) return;
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
        });
    } catch (e) {
        console.warn("ThreeJS fallback activated:", e);
        initCanvasCoreFallback();
    }
}

function updateCoreColor(colorHex, text, speedMultiplier) {
    const stateEl = document.getElementById('core-state-text');
    if (stateEl) {
        stateEl.innerText = text;
        stateEl.style.color = colorHex;
        stateEl.style.textShadow = `0 0 6px ${colorHex}`;
    }
    canvasCoreColor = colorHex;
    canvasCoreSpeed = speedMultiplier || 1.0;

    if (coreMesh && coreMesh.material) {
        coreMesh.material.color.setHex(colorHex.replace('#', '0x'));
    }
    rings.forEach(r => {
        if (r.mesh && r.mesh.material) {
            r.mesh.material.color.setHex(colorHex.replace('#', '0x'));
        }
        r.speedX *= speedMultiplier;
        r.speedY *= speedMultiplier;
    });
}

// ==========================================
// 2. BACKEND BRIDGE & EVENT HANDLERS
// ==========================================

function connectBackend() {
    if (typeof qt === 'undefined' || !qt.webChannelTransport || typeof QWebChannel === 'undefined') {
        console.warn("Qt WebChannel not ready yet, retrying...");
        setTimeout(connectBackend, 500);
        return;
    }
    new QWebChannel(qt.webChannelTransport, function(channel) {
        backend = channel.objects.backend;
        
        // Telemetry
        backend.stats_updated.connect(function(cpu, ram, disk, load) {
            document.getElementById('val-cpu').innerText = cpu + '%';
            document.getElementById('val-ram').innerText = ram + ' GB';
            document.getElementById('val-disk').innerText = disk + '%';
            const barCpu = document.getElementById('bar-cpu');
            const barRam = document.getElementById('bar-ram');
            const barDisk = document.getElementById('bar-disk');
            if (barCpu) barCpu.style.width = Math.max(3, Math.min(100, cpu)) + '%';
            if (barRam) barRam.style.width = Math.max(5, Math.min(100, load)) + '%';
            if (barDisk) barDisk.style.width = Math.max(3, Math.min(100, disk)) + '%';
        });
        
        backend.network_battery_updated.connect(function(dl, ul, batt) {
            document.getElementById('val-down').innerText = dl + ' MB/s';
            document.getElementById('val-up').innerText = ul + ' MB/s';
            document.getElementById('val-batt').innerText = batt + '%';
            const barBatt = document.getElementById('bar-batt');
            if (barBatt) barBatt.style.width = Math.max(3, Math.min(100, batt)) + '%';
        });
        
        // Pipeline State (Drives Core & Neural Map)
        backend.state_changed.connect(function(state) {
            updateNeuralMap(state);
            switch(state) {
                case "LISTENING":
                    updateCoreColor('#8B5CF6', 'LISTENING', 1.2); // Violet
                    break;
                case "THINKING":
                    updateCoreColor('#3B82F6', 'THINKING', 1.8); // Electric Blue
                    break;
                case "SPEAKING":
                    updateCoreColor('#22C55E', 'SPEAKING', 1.1); // Emerald
                    break;
                case "WAITING_CONFIRMATION":
                    updateCoreColor('#F59E0B', 'WARNING', 0.5); // Amber
                    break;
                case "ERROR":
                    updateCoreColor('#EF4444', 'ERROR', 0.1); // Red
                    break;
                default:
                    updateCoreColor('#3B82F6', 'IDLE', 1.0); // Reset speed
            }
        });
        
        // UGI Guardian Sandbox Alert
        backend.security_alert.connect(function(req_id, command, risk_level) {
            currentSandboxReqId = req_id;
            document.getElementById('alert-cmd-text').innerText = command;
            document.getElementById('sandbox-alert').classList.remove('hidden');
            
            // Visual Warning
            document.getElementById('pill-guardian').classList.add('danger');
            document.getElementById('pill-guardian').classList.remove('active');
            document.getElementById('pill-guardian').querySelector('span').innerText = "GUARDIAN: BLOCKED";
            
            addTimelineEvent('WARNING', `Sandbox intercepted dangerous command: ${command}`);
        });

        // Chat & Logs
        backend.terminal_log_received.connect(function(logText) {
            const term = document.getElementById('terminal-logs');
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            entry.innerText = logText;
            term.appendChild(entry);
            if (term.children.length > 5) term.removeChild(term.firstChild);
        });

        // Other bindings
        backend.persona_changed.connect(p => document.getElementById('val-persona').innerText = p);
        
        backend.mobile_connection_info_received.connect((ip, pin) => {
            document.getElementById('val-devices').innerText = `1 DEVICE (${ip})`;
        });

        console.log("UGI Command Deck connected to Python Backend.");
    });
}

// ==========================================
// 3. UI CONTROLLERS
// ==========================================

function resolveSandbox(approved) {
    if (!backend || !currentSandboxReqId) return;
    
    // Send response back to Python to unlock the thread
    backend.resolve_security_alert(currentSandboxReqId, approved);
    
    // Hide UI
    document.getElementById('sandbox-alert').classList.add('hidden');
    currentSandboxReqId = null;
    
    // Restore Guardian Status
    document.getElementById('pill-guardian').classList.remove('danger');
    document.getElementById('pill-guardian').classList.add('active');
    document.getElementById('pill-guardian').querySelector('span').innerText = "GUARDIAN: ACTIVE";
    
    addTimelineEvent('SECURITY', `User ${approved ? 'APPROVED' : 'DENIED'} sandbox execution.`);
}

function triggerAction(action) {
    if (backend) {
        if (action === 'LOCK') {
            backend.execute_quick_action('LOCK');
            addTimelineEvent('CRITICAL', 'Emergency Lockdown Triggered');
        } else {
            backend.execute_quick_action(action);
            addTimelineEvent('USER', `Triggered Action: ${action}`);
        }
    }
}

function updateNeuralMap(state) {
    const nodes = document.querySelectorAll('.neural-map .node');
    const lines = document.querySelectorAll('.neural-map .line-h, .neural-map .line');
    
    // Reset all
    nodes.forEach(n => n.classList.remove('active'));
    lines.forEach(l => l.classList.remove('active'));
    
    if (state === 'LISTENING') {
        document.getElementById('node-voice').classList.add('active');
        document.getElementById('node-stt').classList.add('active');
        if (lines[0]) lines[0].classList.add('active');
    } else if (state === 'THINKING') {
        document.getElementById('node-intent').classList.add('active');
        document.getElementById('node-brain').classList.add('active');
        if (lines[1]) lines[1].classList.add('active');
        if (lines[2]) lines[2].classList.add('active');
    } else if (state === 'SPEAKING') {
        document.getElementById('node-brain').classList.add('active');
        document.getElementById('node-voice').classList.add('active');
    }
}

function addTimelineEvent(type, desc) {
    const container = document.getElementById('timeline');
    if (!container) return;
    const empty = container.querySelector('.empty-state');
    if (empty) empty.remove();
    const el = document.createElement('div');
    el.className = 'timeline-event';
    
    const time = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit', second:'2-digit'});
    
    el.innerHTML = `
        <div class="timeline-time">${time}</div>
        <div class="timeline-type">[${type}]</div>
        <div class="timeline-desc">${desc}</div>
    `;
    
    container.insertBefore(el, container.firstChild);
    if (container.children.length > 20) container.removeChild(container.lastChild);
}

// Init
window.onload = () => {
    initThreeJS();
    connectBackend();
    
    // Add initial timeline event
    addTimelineEvent('SYSTEM', 'Command Deck 2.0 initialized and awaiting neural link.');
};
