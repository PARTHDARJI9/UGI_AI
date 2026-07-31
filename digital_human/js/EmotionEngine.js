export class EmotionEngine {
    constructor(avatarManager) {
        this.avatarManager = avatarManager;
        this.currentEmotion = 'neutral';
        this.lerpSpeed = 5.0;

        // Map emotion names to morph target dictionary keys and their target influences
        this.emotions = {
            neutral: {},
            happy: { 'smile': 0.8, 'mouthSmile': 0.8, 'eyeSquint': 0.5 },
            angry: { 'angry': 0.8, 'browDown': 0.8, 'mouthPucker': 0.5 },
            surprised: { 'jawOpen': 0.4, 'browOuterUp': 0.8, 'eyeWide': 0.8 },
            thinking: { 'browInnerUp': 0.3, 'eyeSquint': 0.4 },
            listening: { 'smile': 0.2, 'eyeWide': 0.2 },
            serious: { 'browDown': 0.6, 'mouthFrown': 0.2, 'eyeSquint': 0.3 },
            excited: { 'jawOpen': 0.3, 'eyeWide': 0.8, 'smile': 0.9, 'mouthSmile': 0.9 }
        };

        // Keep track of current influences to smooth them
        this.currentInfluences = {};

        // Blinking system
        this.nextBlinkTime = Math.random() * 3 + 2; // blink every 2-5 seconds
        this.blinkDuration = 0.15; // 150ms blink
        this.blinkTimer = 0.0;
        this.isBlinking = false;
        
        // VRM specific weights
        this.weights = { neutral: 1, happy: 0, angry: 0, surprised: 0, thinking: 0, listening: 0, serious: 0, excited: 0 };
    }

    setEmotion(emotionName) {
        emotionName = emotionName.toLowerCase();
        if (this.emotions[emotionName]) {
            this.currentEmotion = emotionName;
            const uiText = document.getElementById('emotion-text');
            if (uiText) uiText.innerText = emotionName.toUpperCase();
        } else {
            console.warn(`Emotion '${emotionName}' not found.`);
        }
    }

    update(delta) {
        if (!this.avatarManager.avatar) return;

        // VRM Emotion Support
        if (this.avatarManager.vrm && this.avatarManager.vrm.expressionManager) {
            const expMgr = this.avatarManager.vrm.expressionManager;
            for (let e in this.weights) {
                let target = (e === this.currentEmotion) ? 1.0 : 0.0;
                this.weights[e] += (target - this.weights[e]) * delta * 3;
                
                // Map custom emotions to VRM standard expressions
                let vrmExp = null;
                if (e === 'happy') vrmExp = 'happy';
                else if (e === 'sad') vrmExp = 'sad';
                else if (e === 'serious') vrmExp = 'angry';
                else if (e === 'excited') vrmExp = 'happy';
                
                if (vrmExp) expMgr.setValue(vrmExp, this.weights[e]);
            }
            return;
        }

        // Standard GLTF Morph Target Support
        const targetEmotionData = this.emotions[this.currentEmotion] || {};
        const meshes = this.avatarManager.getSkinnedMeshes();

        meshes.forEach(mesh => {
            if (!mesh.morphTargetDictionary) return;

            // Iterate over all possible morph targets in the mesh
            for (const [key, index] of Object.entries(mesh.morphTargetDictionary)) {
                // Ignore lipsync targets so they don't clash
                if (['mouthOpen', 'jawOpen', 'viseme_aa'].includes(key) && this.currentEmotion !== 'surprised') continue;

                // Determine target value for this morph
                let targetValue = 0.0;
                
                // Match fuzzy names (e.g., if mesh has "blendShape1.smile")
                for (const [emotionKey, emotionValue] of Object.entries(targetEmotionData)) {
                    if (key.toLowerCase().includes(emotionKey.toLowerCase())) {
                        targetValue = emotionValue;
                        break;
                    }
                }

                // Initialize current influence tracking if not present
                if (this.currentInfluences[key] === undefined) {
                    this.currentInfluences[key] = mesh.morphTargetInfluences[index];
                }

                // Eye blinking logic overlay
                if (this.isBlinking && (key.toLowerCase().includes('eyeblink') || key.toLowerCase().includes('eyeclosed'))) {
                    targetValue = 1.0;
                }

                // Lerp and apply
                this.currentInfluences[key] += (targetValue - this.currentInfluences[key]) * (this.isBlinking ? this.lerpSpeed * 2 : this.lerpSpeed) * delta;
                mesh.morphTargetInfluences[index] = this.currentInfluences[key];
            }
        });

        // Update blink timer
        this.blinkTimer += delta;
        if (this.isBlinking) {
            if (this.blinkTimer > this.blinkDuration) {
                this.isBlinking = false;
                this.blinkTimer = 0;
                this.nextBlinkTime = Math.random() * 3 + 2;
            }
        } else {
            if (this.blinkTimer > this.nextBlinkTime) {
                this.isBlinking = true;
                this.blinkTimer = 0;
            }
        }
    }
}
