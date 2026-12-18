import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

import { AvatarManager } from './AvatarManager.js?v=200';
import { AnimationManager } from './AnimationManager.js?v=200';
import { LipSyncEngine } from './LipSyncEngine.js?v=200';
import { EmotionEngine } from './EmotionEngine.js?v=200';

// Setup Scene, Camera, Renderer
const container = document.getElementById('canvas-container');
const scene = new THREE.Scene();
scene.background = null; // Transparent to show CSS gradient
// scene.fog = new THREE.FogExp2(0x050508, 0.05);

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100);
// Positioned lower and slightly further back to perfectly frame the full body without cutting legs
camera.position.set(0, 1.1, 4.5);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(window.devicePixelRatio);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
container.appendChild(renderer.domElement);

// HDRI Environment
const pmremGenerator = new THREE.PMREMGenerator(renderer);
scene.environment = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;

// Post-Processing
const renderScene = new RenderPass(scene, camera);
const outputPass = new OutputPass();

const composer = new EffectComposer(renderer);
composer.addPass(renderScene);
composer.addPass(outputPass);

// Lighting - Standard Neutral Setup
const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
scene.add(ambientLight);
window.ambientLight = ambientLight;

const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
dirLight.position.set(2, 5, 5);
dirLight.castShadow = true;
dirLight.shadow.camera.top = 2;
dirLight.shadow.camera.bottom = - 2;
dirLight.shadow.camera.left = - 2;
dirLight.shadow.camera.right = 2;
dirLight.shadow.camera.near = 0.1;
dirLight.shadow.camera.far = 40;
scene.add(dirLight);
window.dirLight = dirLight;

// Standard Fill Light (Neutral instead of Blue/Pink)
const fillLight = new THREE.PointLight(0xffffff, 0.5, 10);
fillLight.position.set(-2, 1, 2);
scene.add(fillLight);
window.fillLight = fillLight;

// Removed floor grid for a cleaner studio look

// Controls
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
// Target waist level for a perfect full-body portrait framing
controls.target.set(0, 1.0, 0);
controls.minDistance = 1;
controls.maxDistance = 10;

// Initialize Core Engines
const avatarManager = new AvatarManager(scene);
const animationManager = new AnimationManager(avatarManager);
const lipSyncEngine = new LipSyncEngine(avatarManager);
const emotionEngine = new EmotionEngine(avatarManager);

// Auto-load an avatar on startup
fetch('/api/avatars').then(res => res.json()).then(data => {
    if (data.avatars && data.avatars.length > 0) {
        // Try loading the specific requested VRM, or any VRM
        let target = data.avatars.find(a => a.includes("2103068355347457327")) || data.avatars.find(a => a.endsWith(".vrm")) || data.avatars.find(a => a.includes("Girl_Avatar")) || data.avatars[0];
        console.log("Auto-loading avatar:", target);
        avatarManager.load('/assets/' + target).then(() => {
            let animNames = animationManager.animationList ? animationManager.animationList.map(a => a.name) : [];
            // Wait slightly for UI socket to connect before broadcasting
            setTimeout(() => {
                if (ws.readyState === 1) { // 1 = OPEN
                    ws.send(JSON.stringify({ type: 'avatar_loaded', animations: animNames }));
                }
            }, 1000);
        }).catch(e => console.log('Error loading default avatar', e));
    } else {
        console.log('No avatars found in assets folder.');
    }
}).catch(e => console.error('Failed to fetch avatars list', e));
// Resize Handler
let mouseX = 0;
let mouseY = 0;

window.addEventListener('mousemove', (e) => {
    mouseX = (e.clientX / window.innerWidth) * 2 - 1;
    mouseY = -(e.clientY / window.innerHeight) * 2 + 1;
});

window.addEventListener('resize', onWindowResize);
function onWindowResize() {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    composer.setSize(window.innerWidth, window.innerHeight);
}

// Render Loop
const clock = new THREE.Clock();

function animate() {
    requestAnimationFrame(animate);

    const delta = clock.getDelta();
    
    controls.update();
    animationManager.update();
    lipSyncEngine.update(delta);
    emotionEngine.update(delta);

    // Head Movement (Look at Mouse)
    if (avatarManager.headBone && avatarManager.neckBone) {
        // Subtle constraints to prevent Exorcist head spins
        const targetX = mouseX * 0.5;
        const targetY = mouseY * 0.3;
        
        avatarManager.neckBone.rotation.y += (targetX - avatarManager.neckBone.rotation.y) * delta * 2;
        avatarManager.neckBone.rotation.x += (-targetY - avatarManager.neckBone.rotation.x) * delta * 2;
        
        avatarManager.headBone.rotation.y += (targetX * 1.5 - avatarManager.headBone.rotation.y) * delta * 3;
        avatarManager.headBone.rotation.x += (-targetY * 1.5 - avatarManager.headBone.rotation.x) * delta * 3;
    }

    if (avatarManager.avatar) {
        const t = clock.getElapsedTime();
        
        // Unified Procedural Bone Controller
        if (avatarManager.rightArmBone && avatarManager.leftArmBone) {
            let ud = avatarManager.avatar.userData;
            if (ud.procR_Z === undefined) {
                ud.procR_Z = avatarManager.rightArmBone.rotation.z;
                ud.procR_X = avatarManager.rightArmBone.rotation.x;
                ud.procR_Y = avatarManager.rightArmBone.rotation.y;
                ud.procL_Z = avatarManager.leftArmBone.rotation.z;
                ud.procL_X = avatarManager.leftArmBone.rotation.x;
                ud.procL_Y = avatarManager.leftArmBone.rotation.y;
                ud.procR_Fore_Z = avatarManager.rightForeArmBone ? avatarManager.rightForeArmBone.rotation.z : 0;
                ud.procR_Fore_X = avatarManager.rightForeArmBone ? avatarManager.rightForeArmBone.rotation.x : 0;
                ud.procR_Fore_Y = avatarManager.rightForeArmBone ? avatarManager.rightForeArmBone.rotation.y : 0;
                ud.procL_Fore_Z = avatarManager.leftForeArmBone ? avatarManager.leftForeArmBone.rotation.z : 0;
                ud.procL_Fore_X = avatarManager.leftForeArmBone ? avatarManager.leftForeArmBone.rotation.x : 0;
                ud.procL_Fore_Y = avatarManager.leftForeArmBone ? avatarManager.leftForeArmBone.rotation.y : 0;
            }

            let initR = avatarManager.rightArmBone.userData.initialRotation || avatarManager.rightArmBone.rotation;
            let initL = avatarManager.leftArmBone.userData.initialRotation || avatarManager.leftArmBone.rotation;
            let targetR_Z = initR.z; let targetR_X = initR.x; let targetR_Y = initR.y;
            let targetL_Z = initL.z; let targetL_X = initL.x; let targetL_Y = initL.y;
            
            let targetR_Fore_Z = 0; let targetR_Fore_X = 0; let targetR_Fore_Y = 0;
            if (avatarManager.rightForeArmBone) {
                let initRF = avatarManager.rightForeArmBone.userData.initialRotation || avatarManager.rightForeArmBone.rotation;
                targetR_Fore_Z = initRF.z; targetR_Fore_X = initRF.x; targetR_Fore_Y = initRF.y;
            }
            
            let targetL_Fore_Z = 0; let targetL_Fore_X = 0; let targetL_Fore_Y = 0;
            if (avatarManager.leftForeArmBone) {
                let initLF = avatarManager.leftForeArmBone.userData.initialRotation || avatarManager.leftForeArmBone.rotation;
                targetL_Fore_Z = initLF.z; targetL_Fore_X = initLF.x; targetL_Fore_Y = initLF.y;
            }
            
            let isActuallyAnimating = animationManager.currentAnimName !== null;
            let shouldProceduralOverride = false;
            let breath = Math.sin(t * 2.5) * 0.03;

            let isVRM = avatarManager.vrm !== undefined && avatarManager.vrm !== null;
            // Always allow procedural arms if we aren't playing a full-body animation
            let allowProceduralArms = true;

            if (!isActuallyAnimating) {
                if (allowProceduralArms) {
                    shouldProceduralOverride = true;
                    // Always default to Relaxed Idle when not animating
                    targetR_Z -= 1.2 - breath; // Drop right arm
                    targetL_Z += 1.2 + breath; // Drop left arm
                    targetR_X -= 0.2; // Bring slightly forward
                    targetL_X -= 0.2; // Bring slightly forward
                    targetR_Fore_X -= 0.6; // Bend elbow forward
                    targetL_Fore_X -= 0.6; // Bend elbow forward

                    // Override with specific states
                    if (animationManager.currentState === 'SPEAKING') {
                        let t = clock.getElapsedTime();
                        targetR_Z -= 1.0;
                        targetL_Z += 1.0;
                        targetR_X -= Math.sin(t * 3) * 0.1 + 0.2;
                        targetL_X -= Math.cos(t * 3) * 0.1 + 0.2;
                        targetR_Fore_X -= 0.8;
                        targetL_Fore_X -= 0.8;
                    } else if (animationManager.currentState === 'ATTITUDE') {
                        targetR_Z -= 0.8;
                        targetL_Z += 0.8;
                        targetR_X -= 0.5;
                        targetL_X -= 0.5;
                        targetR_Y -= 0.5;
                        targetL_Y += 0.5;
                        
                        targetR_Fore_Z += 1.0;
                        targetL_Fore_Z -= 1.0;
                        targetR_Fore_X += 0.5;
                        targetL_Fore_X += 0.5;
                    } else if (animationManager.currentState === 'DANCING' || animationManager.currentState === 'DANCE') {
                        let t = clock.getElapsedTime();
                        targetR_Z -= Math.sin(t * 5) * 0.5 + 0.5;
                        targetL_Z += Math.sin(t * 5) * 0.5 + 0.5;
                        targetR_X += Math.sin(t * 3) * 0.2;
                        targetL_X += Math.cos(t * 3) * 0.2;
                    }
                }
            }

            if (shouldProceduralOverride) {
                ud.procR_Z = THREE.MathUtils.lerp(ud.procR_Z, targetR_Z, delta * 5);
                ud.procR_X = THREE.MathUtils.lerp(ud.procR_X, targetR_X, delta * 5);
                ud.procR_Y = THREE.MathUtils.lerp(ud.procR_Y, targetR_Y, delta * 5);
                ud.procL_Z = THREE.MathUtils.lerp(ud.procL_Z, targetL_Z, delta * 5);
                ud.procL_X = THREE.MathUtils.lerp(ud.procL_X, targetL_X, delta * 5);
                ud.procL_Y = THREE.MathUtils.lerp(ud.procL_Y, targetL_Y, delta * 5);
                ud.procR_Fore_Z = THREE.MathUtils.lerp(ud.procR_Fore_Z, targetR_Fore_Z, delta * 5);
                ud.procR_Fore_X = THREE.MathUtils.lerp(ud.procR_Fore_X, targetR_Fore_X, delta * 5);
                ud.procR_Fore_Y = THREE.MathUtils.lerp(ud.procR_Fore_Y, targetR_Fore_Y, delta * 5);
                ud.procL_Fore_Z = THREE.MathUtils.lerp(ud.procL_Fore_Z, targetL_Fore_Z, delta * 5);
                ud.procL_Fore_X = THREE.MathUtils.lerp(ud.procL_Fore_X, targetL_Fore_X, delta * 5);
                ud.procL_Fore_Y = THREE.MathUtils.lerp(ud.procL_Fore_Y, targetL_Fore_Y, delta * 5);

                avatarManager.rightArmBone.rotation.z = ud.procR_Z;
                avatarManager.rightArmBone.rotation.x = ud.procR_X;
                avatarManager.rightArmBone.rotation.y = ud.procR_Y;
                avatarManager.leftArmBone.rotation.z = ud.procL_Z;
                avatarManager.leftArmBone.rotation.x = ud.procL_X;
                avatarManager.leftArmBone.rotation.y = ud.procL_Y;
                if (avatarManager.rightForeArmBone) {
                    avatarManager.rightForeArmBone.rotation.z = ud.procR_Fore_Z;
                    avatarManager.rightForeArmBone.rotation.x = ud.procR_Fore_X;
                    avatarManager.rightForeArmBone.rotation.y = ud.procR_Fore_Y;
                }
                if (avatarManager.leftForeArmBone) {
                    avatarManager.leftForeArmBone.rotation.z = ud.procL_Fore_Z;
                    avatarManager.leftForeArmBone.rotation.x = ud.procL_Fore_X;
                    avatarManager.leftForeArmBone.rotation.y = ud.procL_Fore_Y;
                }
                if (avatarManager.neckBone && !isActuallyAnimating) {
                    let initNeckX = avatarManager.neckBone.userData.initialRotation ? avatarManager.neckBone.userData.initialRotation.x : avatarManager.neckBone.rotation.x;
                    avatarManager.neckBone.rotation.x = THREE.MathUtils.lerp(avatarManager.neckBone.rotation.x, initNeckX + breath * 0.5, delta * 3);
                }
            } else {
                ud.procR_Z = avatarManager.rightArmBone.rotation.z;
                ud.procR_X = avatarManager.rightArmBone.rotation.x;
                ud.procR_Y = avatarManager.rightArmBone.rotation.y;
                ud.procL_Z = avatarManager.leftArmBone.rotation.z;
                ud.procL_X = avatarManager.leftArmBone.rotation.x;
                ud.procL_Y = avatarManager.leftArmBone.rotation.y;
                ud.procR_Fore_Z = avatarManager.rightForeArmBone ? avatarManager.rightForeArmBone.rotation.z : 0;
                ud.procR_Fore_X = avatarManager.rightForeArmBone ? avatarManager.rightForeArmBone.rotation.x : 0;
                ud.procR_Fore_Y = avatarManager.rightForeArmBone ? avatarManager.rightForeArmBone.rotation.y : 0;
                ud.procL_Fore_Z = avatarManager.leftForeArmBone ? avatarManager.leftForeArmBone.rotation.z : 0;
                ud.procL_Fore_X = avatarManager.leftForeArmBone ? avatarManager.leftForeArmBone.rotation.x : 0;
                ud.procL_Fore_Y = avatarManager.leftForeArmBone ? avatarManager.leftForeArmBone.rotation.y : 0;
            }
            ud.shouldProcOver = shouldProceduralOverride;

            // Removed Visual Debugger
        }

        // Subtly restore avatar root
        avatarManager.avatar.position.y = THREE.MathUtils.lerp(avatarManager.avatar.position.y, 0, delta * 5);
        avatarManager.avatar.position.x = THREE.MathUtils.lerp(avatarManager.avatar.position.x, 0, delta * 5);
        avatarManager.avatar.position.z = THREE.MathUtils.lerp(avatarManager.avatar.position.z, 0, delta * 5);
        avatarManager.avatar.rotation.y = THREE.MathUtils.lerp(avatarManager.avatar.rotation.y, 0, delta * 5);
        avatarManager.avatar.rotation.z = THREE.MathUtils.lerp(avatarManager.avatar.rotation.z, 0, delta * 5);
        avatarManager.avatar.scale.y = THREE.MathUtils.lerp(avatarManager.avatar.scale.y, avatarManager.avatar.scale.x, delta * 5);
    }

    // Update Engines
    lipSyncEngine.update(delta);
    emotionEngine.update(delta);
    animationManager.update(delta);

    // VRM Physics and Expressions update (Must happen AFTER all bone manipulations)
    if (avatarManager.vrm) {
        avatarManager.vrm.update(delta);
        
        // ULTIMATE FALLBACK: Override raw bones directly to ensure arms drop into a professional pose reliably
        if (avatarManager.avatar && avatarManager.avatar.userData.shouldProcOver) {
            let rawR = avatarManager.vrm.humanoid.getRawBoneNode('rightUpperArm');
            let rawL = avatarManager.vrm.humanoid.getRawBoneNode('leftUpperArm');
            if (rawR && rawL) {
                let initR = rawR.userData.initialRotation || {x: 0, y: 0, z: 0};
                let initL = rawL.userData.initialRotation || {x: 0, y: 0, z: 0};
                rawR.rotation.set(initR.x, initR.y, initR.z + 1.25);
                rawL.rotation.set(initL.x, initL.y, initL.z - 1.25);
            }
        }
    }

    composer.render();
}

animate();

// --- WebSocket Connection to Server ---
const wsProto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const wsUrl = `${wsProto}//${window.location.host}/ws`;
let ws = new WebSocket(wsUrl);

ws.onopen = () => {
    document.getElementById('status-text').innerText = "CONNECTED TO CORE";
    document.getElementById('status-text').style.color = "#00ffaa";
};

ws.onmessage = (event) => {
    try {
        const data = JSON.parse(event.data);
        if (data.type === 'personality') {
            window.currentPersonality = data.mode;
            console.log("Personality changed to:", data.mode);
            if (data.mode === 'Professional') {
                emotionEngine.setEmotion('neutral');
                animationManager.setState('IDLE');
            } else if (data.mode === 'Friendly') {
                emotionEngine.setEmotion('happy');
                animationManager.setState('IDLE');
            } else if (data.mode === 'Jarvis') {
                emotionEngine.setEmotion('serious');
                animationManager.setState('IDLE');
            } else if (data.mode === 'Mentor') {
                emotionEngine.setEmotion('thinking');
                animationManager.setState('IDLE');
            } else if (data.mode === 'Motivator') {
                emotionEngine.setEmotion('excited');
                animationManager.setState('ATTITUDE');
            } else if (data.mode === 'Research Agent') {
                emotionEngine.setEmotion('serious');
                animationManager.setState('THINKING');
            } else if (data.mode === 'Coding Agent') {
                emotionEngine.setEmotion('neutral');
                animationManager.setState('IDLE');
            } else if (data.mode === 'SEO Agent') {
                emotionEngine.setEmotion('happy');
                animationManager.setState('IDLE');
            } else if (data.mode === 'Marketing Agent') {
                emotionEngine.setEmotion('excited');
                animationManager.setState('IDLE');
            } else if (data.mode === 'Automation Agent') {
                emotionEngine.setEmotion('serious');
                animationManager.setState('IDLE');
            }
        } else if (data.type === 'lip_sync') {
            lipSyncEngine.setAmplitude(data.amplitude);
        } else if (data.type === 'emotion') {
            emotionEngine.setEmotion(data.state);
        } else if (data.type === 'state') {
            // e.g. IDLE, LISTENING, THINKING, SPEAKING
            animationManager.setState(data.state);
            // Also tie some subtle emotions to the state
            if (data.state === 'THINKING') emotionEngine.setEmotion('thinking');
            else if (data.state === 'LISTENING') emotionEngine.setEmotion('listening');
            else if (data.state === 'IDLE') emotionEngine.setEmotion('neutral');
        } else if (data.type === 'load_avatar') {
            // Remove old if needed, load new
            if (avatarManager.avatar) scene.remove(avatarManager.avatar);
            avatarManager.load(data.url).then(() => {
                let hasMorphs = false;
                avatarManager.getSkinnedMeshes().forEach(m => {
                    if (m.morphTargetDictionary && Object.keys(m.morphTargetDictionary).length > 0) hasMorphs = true;
                });
                
                // Send available animations to UI
                let animNames = animationManager.animationList ? animationManager.animationList.map(a => a.name) : [];
                ws.send(JSON.stringify({ type: 'avatar_loaded', animations: animNames }));

                let msg = "Avatar Loaded!\n";
                msg += "Head Bone Found: " + (avatarManager.headBone ? "YES" : "NO") + "\n";
                msg += "Facial Expressions Found: " + (hasMorphs ? "YES" : "NO");
                console.log(msg);
            });
        } else if (data.type === 'play_anim') {
            let matchedName = animationManager.getAnimName(data.animName);
            if (matchedName) {
                animationManager.play(matchedName);
            } else {
                console.warn(`Could not find a match for manual pose: ${data.animName}`);
            }
            animationManager.currentState = 'CUSTOM';
        } else if (data.type === 'avatar_scale') {
            if (avatarManager.avatar) {
                // Apply a global multiplier to the computed base scale
                const s = data.scale;
                // Assuming base scale was around 1.8, we don't want to overwrite auto-scale completely,
                // but if we do, we just scale it uniformly.
                // We'll just scale the master group
                avatarManager.avatar.scale.set(s, s, s);
            }
        } else if (data.type === 'avatar_rot') {
            if (avatarManager.avatar) avatarManager.avatar.rotation.y = data.rot * (Math.PI / 180);
        } else if (data.type === 'avatar_posx') {
            if (avatarManager.avatar) avatarManager.avatar.position.x = data.posx;
        } else if (data.type === 'avatar_posy') {
            if (avatarManager.avatar) avatarManager.avatar.position.y = data.posy;
        } else if (data.type === 'speak') {
            animationManager.setState('SPEAKING');
            
            // --- 1. ElevenLabs / API Audio Fallback ---
            if (data.audio_base64) {
                // If the backend provided a real audio file (e.g. from Edge-TTS or ElevenLabs)
                // We use a singleton audio element to avoid AudioContext source limits
                if (!window._globalAudio) {
                    window._globalAudio = new Audio();
                    window._globalAudio.crossOrigin = "anonymous";
                    window._audioContext = new (window.AudioContext || window.webkitAudioContext)();
                    window._analyser = window._audioContext.createAnalyser();
                    window._analyser.fftSize = 256;
                    
                    const source = window._audioContext.createMediaElementSource(window._globalAudio);
                    source.connect(window._analyser);
                    window._analyser.connect(window._audioContext.destination);
                }
                
                window._globalAudio.src = "data:audio/mp3;base64," + data.audio_base64;
                
                if (window._audioContext.state === 'suspended') {
                    window._audioContext.resume();
                }

                const dataArray = new Uint8Array(window._analyser.frequencyBinCount);
                if (window._lipSyncRAF) cancelAnimationFrame(window._lipSyncRAF);

                const analyzeAudio = () => {
                    if (window._globalAudio.paused || window._globalAudio.ended) return;
                    
                    window._analyser.getByteFrequencyData(dataArray);
                    
                    let sum = 0;
                    for (let i = 0; i < dataArray.length; i++) {
                        sum += dataArray[i];
                    }
                    let average = sum / dataArray.length;
                    
                    // Normalize volume (0.0 to 1.0) with a boost factor
                    let volume = Math.min(1.0, (average / 255.0) * 3.0); 
                    lipSyncEngine.setAmplitude(volume);
                    
                    window._lipSyncRAF = requestAnimationFrame(analyzeAudio);
                };
                
                window._globalAudio.onended = () => {
                    lipSyncEngine.setAmplitude(0);
                    animationManager.setState('IDLE');
                    emotionEngine.setEmotion('neutral');
                };
                
                window._globalAudio.play().then(() => {
                    analyzeAudio();
                });
                
                return; // Exit early since we are using real audio
            }
            
            // --- 2. Web Speech API (Free Browser Fallback) ---
            const utterance = new SpeechSynthesisUtterance(data.text);
            let voices = window.speechSynthesis.getVoices();
            let voiceToUse = null;
            
            // Map Language selection to Browser Voices
            const lang = data.language || 'English';
            if (lang === 'Gujarati') {
                voiceToUse = voices.find(v => v.lang.includes('gu-IN') || v.lang.includes('gu'));
            } else if (lang === 'Hindi') {
                voiceToUse = voices.find(v => v.lang.includes('hi-IN') || v.lang.includes('hi'));
            } else {
                // Default English based on Personality Male/Female pref
                let mode = window.currentPersonality || 'Professional';
                let isMale = ['Jarvis', 'Mentor', 'Research Agent', 'Coding Agent', 'Automation Agent'].includes(mode);
                if (isMale) {
                    voiceToUse = voices.find(v => (v.lang.includes('en') && (v.name.includes('Male') || v.name.includes('David'))));
                } else {
                    voiceToUse = voices.find(v => (v.lang.includes('en') && (v.name.includes('Female') || v.name.includes('Zira'))));
                }
            }
            
            // Final fallback to any voice if specifically requested language isn't installed
            if (!voiceToUse) voiceToUse = voices[0];
            if (voiceToUse) utterance.voice = voiceToUse;

            // --- 3. Emotion Based Speech (Pitch/Rate modulation) ---
            // Instead of fixed pitch by personality, we dynamically shift it based on current facial emotion!
            const currentEmotion = emotionEngine.currentEmotion || 'neutral';
            const emotionModifiers = {
                neutral: { pitch: 1.0, rate: 1.0 },
                happy: { pitch: 1.2, rate: 1.1 },
                angry: { pitch: 0.8, rate: 1.15 },
                surprised: { pitch: 1.3, rate: 1.2 },
                thinking: { pitch: 0.9, rate: 0.9 },
                listening: { pitch: 1.0, rate: 1.0 },
                serious: { pitch: 0.85, rate: 0.95 },
                excited: { pitch: 1.4, rate: 1.2 }
            };
            
            let mods = emotionModifiers[currentEmotion] || emotionModifiers.neutral;
            utterance.pitch = mods.pitch;
            utterance.rate = mods.rate;
            
            // --- 4. Play and Lip Sync ---
            // Syllable-level mock sync using Web Speech API boundary events
            utterance.onboundary = (event) => {
                if (event.name === 'word') {
                    lipSyncEngine.setAmplitude(1.0);
                    // Estimate syllable length and close mouth
                    setTimeout(() => {
                        lipSyncEngine.setAmplitude(0.0);
                    }, event.charLength * 50);
                }
            };

            utterance.onend = () => {
                lipSyncEngine.setAmplitude(0);
                animationManager.setState('IDLE');
                emotionEngine.setEmotion('neutral');
            };
            
            utterance.onerror = () => {
                lipSyncEngine.setAmplitude(0);
                animationManager.setState('IDLE');
                emotionEngine.setEmotion('neutral');
            };
            
            // Fix Chrome GC bug where onend randomly doesn't fire
            window._currentUtterance = utterance;
            window.speechSynthesis.speak(utterance);
        } else if (data.type === 'toggle_wireframe') {
            if (avatarManager.avatar) {
                avatarManager.avatar.traverse((child) => {
                    if (child.isMesh && child.material) {
                        if (Array.isArray(child.material)) {
                            child.material.forEach(m => m.wireframe = !m.wireframe);
                        } else {
                            child.material.wireframe = !child.material.wireframe;
                        }
                    }
                });
            }
        } else if (data.type === 'light_intensity') {
            const val = parseFloat(data.value);
            // Assuming ambientLight and dirLight are in the global scope of main.js
            if (window.dirLight) window.dirLight.intensity = 0.8 * val;
            if (window.ambientLight) window.ambientLight.intensity = 0.8 * val;
            if (window.fillLight) window.fillLight.intensity = 0.5 * val;
        }
    } catch(e) {
        console.error("WebSocket message error:", e);
    }
};

ws.onclose = () => {
    document.getElementById('status-text').innerText = "DISCONNECTED";
    document.getElementById('status-text').style.color = "#ff3333";
};

// Global exports for browser console debugging
window.lipSync = lipSyncEngine;
window.emotions = emotionEngine;
