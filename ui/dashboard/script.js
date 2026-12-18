// ==========================================
// THREE.JS HOLOGRAPHIC AI CORE
// ==========================================
const container = document.getElementById('threejs-canvas');
const scene = new THREE.Scene();

// Camera setup
const camera = new THREE.PerspectiveCamera(50, container.clientWidth / container.clientHeight, 0.1, 1000);
camera.position.z = 15;

// Renderer setup
const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "high-performance" });
renderer.setSize(container.clientWidth, container.clientHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2)); // Limit pixel ratio for performance
container.appendChild(renderer.domElement);

// Create Particle System
const particleCount = 4000; // Dense core
const geometry = new THREE.BufferGeometry();
const positions = new Float32Array(particleCount * 3);
const colors = new Float32Array(particleCount * 3);
const sizes = new Float32Array(particleCount);

const colorCyan = new THREE.Color(0x06b6d4);
const colorViolet = new THREE.Color(0x8b5cf6);
const colorEmerald = new THREE.Color(0x10b981);
const colorAmber = new THREE.Color(0xf59e0b);

for (let i = 0; i < particleCount; i++) {
    // Generate particles in a spherical volume
    const r = 5 * Math.cbrt(Math.random());
    const theta = Math.random() * 2 * Math.PI;
    const phi = Math.acos(2 * Math.random() - 1);
    
    positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
    positions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
    positions[i * 3 + 2] = r * Math.cos(phi);

    // Initial color mix
    const mix = Math.random();
    colors[i * 3] = colorCyan.r * mix + colorViolet.r * (1 - mix);
    colors[i * 3 + 1] = colorCyan.g * mix + colorViolet.g * (1 - mix);
    colors[i * 3 + 2] = colorCyan.b * mix + colorViolet.b * (1 - mix);

    sizes[i] = Math.random() * 1.5;
}

geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
geometry.setAttribute('size', new THREE.BufferAttribute(sizes, 1));

// Custom Shader Material for particles
const material = new THREE.ShaderMaterial({
    uniforms: {
        time: { value: 0 },
        baseColor: { value: new THREE.Color(0x06b6d4) },
        stateIntensity: { value: 1.0 }
    },
    vertexShader: `
        uniform float time;
        uniform float stateIntensity;
        attribute float size;
        attribute vec3 color;
        varying vec3 vColor;
        void main() {
            vColor = color;
            vec3 pos = position;
            // Pulsing effect based on distance from center
            float dist = length(pos);
            pos += normalize(pos) * sin(time * 2.0 + dist * 5.0) * 0.2 * stateIntensity;
            
            vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
            gl_PointSize = size * (30.0 / -mvPosition.z);
            gl_Position = projectionMatrix * mvPosition;
        }
    `,
    fragmentShader: `
        uniform vec3 baseColor;
        uniform float stateIntensity;
        varying vec3 vColor;
        void main() {
            // Circular particle with soft edge
            vec2 xy = gl_PointCoord.xy - vec2(0.5);
            float ll = length(xy);
            if(ll > 0.5) discard;
            float alpha = (0.5 - ll) * 2.0;
            
            // Mix original color with state color based on intensity
            vec3 finalColor = mix(vColor, baseColor, (stateIntensity - 1.0) * 0.5);
            gl_FragColor = vec4(finalColor, alpha * 0.8);
        }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false
});

const particleSystem = new THREE.Points(geometry, material);
scene.add(particleSystem);

// Inner Core Glow
const glowGeo = new THREE.SphereGeometry(2.5, 32, 32);
const glowMat = new THREE.MeshBasicMaterial({
    color: 0x06b6d4,
    transparent: true,
    opacity: 0.15,
    blending: THREE.AdditiveBlending
});
const glowSphere = new THREE.Mesh(glowGeo, glowMat);
scene.add(glowSphere);

// Outer Rings (Wireframe)
const ringGeo = new THREE.TorusGeometry(6, 0.05, 16, 100);
const ringMat = new THREE.MeshBasicMaterial({ color: 0x06b6d4, transparent: true, opacity: 0.2, wireframe: true });
const ring1 = new THREE.Mesh(ringGeo, ringMat);
const ring2 = new THREE.Mesh(ringGeo, ringMat);
ring1.rotation.x = Math.PI / 2;
ring2.rotation.y = Math.PI / 2;
scene.add(ring1);
scene.add(ring2);


// Animation Variables
const clock = new THREE.Clock();
let targetRotSpeed = 0.5;
let currentRotSpeed = 0.5;
let targetIntensity = 1.0;
let currentIntensity = 1.0;

function animate() {
    requestAnimationFrame(animate);
    const dt = clock.getDelta();
    const t = clock.getElapsedTime();

    // Smooth transitions
    currentRotSpeed += (targetRotSpeed - currentRotSpeed) * dt * 2;
    currentIntensity += (targetIntensity - currentIntensity) * dt * 3;

    // Rotate system
    particleSystem.rotation.y += currentRotSpeed * dt;
    particleSystem.rotation.z += (currentRotSpeed * 0.5) * dt;
    
    ring1.rotation.z -= currentRotSpeed * dt * 0.5;
    ring2.rotation.x += currentRotSpeed * dt * 0.5;

    // Update shader uniforms
    material.uniforms.time.value = t;
    material.uniforms.stateIntensity.value = currentIntensity;
    
    // Scale pulse
    const pulseScale = 1.0 + Math.sin(t * 2) * 0.05 * currentIntensity;
    glowSphere.scale.set(pulseScale, pulseScale, pulseScale);

    renderer.render(scene, camera);
}
animate();

window.addEventListener('resize', () => {
    if(container.clientWidth === 0) return;
    camera.aspect = container.clientWidth / container.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight);
});


// ==========================================
// QWEBCHANNEL BRIDGE (PYTHON BACKEND)
// ==========================================
window.backend = null;

if (typeof qt !== 'undefined' && qt.webChannelTransport) {
    new QWebChannel(qt.webChannelTransport, function (channel) {
        window.backend = channel.objects.backend;
        addTimelineEvent("Neural Bridge Connected", "success");
        updateAiState("ONLINE");

        // 1. Telemetry
        backend.stats_updated.connect(function(cpu, ram_gb, disk_pct, load_pct) {
            document.getElementById('val-cpu').innerText = cpu + '%';
            document.getElementById('bar-cpu').style.width = cpu + '%';
            
            document.getElementById('val-ram').innerText = ram_gb + ' GB';
            document.getElementById('bar-ram').style.width = (ram_gb / 32 * 100) + '%';
            
            document.getElementById('val-disk').innerText = disk_pct + '%';
            document.getElementById('bar-disk').style.width = disk_pct + '%';
        });

        backend.network_battery_updated.connect(function(dl, ul, batt) {
            document.getElementById('val-down').innerText = dl + ' MB/s';
            document.getElementById('val-up').innerText = ul + ' MB/s';
            document.getElementById('val-batt').innerText = batt + '%';
            document.getElementById('bar-batt').style.width = batt + '%';
        });

        // 2. State Management
        backend.state_changed.connect(function(state) {
            updateAiState(state);
        });

        // 3. Chat & Logs
        backend.chat_message_received.connect(function(sender, text) {
            addTimelineEvent(`Message from ${sender}: ${text}`);
        });

        backend.terminal_log_received.connect(function(text) {
            addTimelineEvent(text);
        });
    });
} else {
    console.warn("Running in Standalone Preview Mode (No Python Backend)");
    updateAiState("STANDBY");
}

// ==========================================
// UI LOGIC
// ==========================================

function sendChat() {
    const input = document.getElementById('chat-input');
    const text = input.value.trim();
    if (!text) return;

    addTimelineEvent(`User Command: ${text}`);
    if (window.backend) window.backend.receive_text_command(text);
    input.value = "";
}

document.getElementById('chat-input').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') sendChat();
});

function addTimelineEvent(text, type = "info") {
    const timeline = document.getElementById('timeline');
    const item = document.createElement('div');
    item.className = 'log-item';
    
    const now = new Date();
    const timeStr = now.getHours().toString().padStart(2, '0') + ':' + 
                    now.getMinutes().toString().padStart(2, '0') + ':' + 
                    now.getSeconds().toString().padStart(2, '0');

    item.innerHTML = `<span class="time">${timeStr}</span><span class="msg">${text}</span>`;
    
    // If it's a warning/error color it amber/red
    if(type === 'warning' || text.toLowerCase().includes('error')) {
        item.style.borderLeftColor = 'var(--red)';
    } else if(type === 'success') {
        item.style.borderLeftColor = 'var(--emerald)';
    }

    timeline.appendChild(item);
    timeline.scrollTop = timeline.scrollHeight;
    
    // keep max 50 items
    if(timeline.children.length > 50) {
        timeline.removeChild(timeline.firstChild);
    }
}

function updateAiState(state) {
    const stateText = document.getElementById('ai-state-text');
    const wave = document.querySelector('.audio-wave');
    
    stateText.innerText = state.toUpperCase();
    
    // Reset state overrides
    wave.classList.remove('active');

    switch(state.toUpperCase()) {
        case 'IDLE':
        case 'ONLINE':
            targetRotSpeed = 0.5;
            targetIntensity = 1.0;
            material.uniforms.baseColor.value = colorCyan;
            glowMat.color = colorCyan;
            ringMat.color = colorCyan;
            stateText.style.color = 'var(--cyan)';
            stateText.style.textShadow = 'var(--cyan-glow)';
            break;
            
        case 'LISTENING':
            targetRotSpeed = 1.0;
            targetIntensity = 1.5;
            wave.classList.add('active'); // show audio wave
            material.uniforms.baseColor.value = colorCyan;
            glowMat.color = colorCyan;
            ringMat.color = colorCyan;
            stateText.style.color = '#cffafe';
            break;
            
        case 'THINKING':
        case 'PLANNING':
            targetRotSpeed = 4.0; // Spin fast!
            targetIntensity = 2.0;
            material.uniforms.baseColor.value = colorViolet;
            glowMat.color = colorViolet;
            ringMat.color = colorViolet;
            stateText.style.color = 'var(--violet)';
            stateText.style.textShadow = '0 0 10px var(--violet)';
            break;
            
        case 'SPEAKING':
            targetRotSpeed = 1.5;
            targetIntensity = 1.5;
            wave.classList.add('active'); // show audio wave
            material.uniforms.baseColor.value = colorEmerald;
            glowMat.color = colorEmerald;
            ringMat.color = colorEmerald;
            stateText.style.color = 'var(--emerald)';
            stateText.style.textShadow = '0 0 10px var(--emerald)';
            break;
            
        case 'ERROR':
            targetRotSpeed = 0.2;
            targetIntensity = 1.5;
            material.uniforms.baseColor.value = colorAmber;
            glowMat.color = colorAmber;
            ringMat.color = colorAmber;
            stateText.style.color = 'var(--amber)';
            stateText.style.textShadow = '0 0 10px var(--amber)';
            break;
    }
}
