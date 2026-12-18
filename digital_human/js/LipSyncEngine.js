export class LipSyncEngine {
    constructor(avatarManager) {
        this.avatarManager = avatarManager;
        this.targetAmplitude = 0.0;
        this.currentAmplitude = 0.0;
        this.lerpSpeed = 25.0; // Increased speed for snappier real-time sync
        
        // Typical morph target names for mouth opening
        this.mouthTargetNames = [
            'mouthOpen', 'jawOpen', 'viseme_aa', 'mouth_open', 'MouthOpen', 'Jaw_Open',
            'A', 'O', 'I', 'E', 'U', 'vrc.v_aa', 'Fcl_MTH_A'
        ];
    }

    setAmplitude(value) {
        // Value should be between 0.0 and 1.0
        this.targetAmplitude = Math.max(0, Math.min(1, value));
        
        // Update UI
        const fill = document.getElementById('audio-fill');
        if (fill) fill.style.width = `${this.targetAmplitude * 100}%`;
    }

    update(delta) {
        if (!this.avatarManager.avatar) return;

        // No random fluctuation! Use precise target value provided by AnalyserNode
        const targetValue = Math.max(0, Math.min(1, this.targetAmplitude));

        // Smooth out the movement
        this.currentAmplitude += (targetValue - this.currentAmplitude) * this.lerpSpeed * delta;
        // Clamp it to prevent floating point overshoot
        if (this.currentAmplitude < 0.01) this.currentAmplitude = 0;

        // VRM Support - Map amplitude to different visemes for variety
        if (this.avatarManager.vrm && this.avatarManager.vrm.expressionManager) {
            let exp = this.avatarManager.vrm.expressionManager;
            // Clear existing visemes
            exp.setValue('aa', 0);
            exp.setValue('ih', 0);
            exp.setValue('ou', 0);
            exp.setValue('ee', 0);
            exp.setValue('oh', 0);

            if (this.currentAmplitude > 0) {
                // Heuristic fake phoneme mapping based on volume
                if (this.currentAmplitude > 0.6) {
                    exp.setValue('aa', this.currentAmplitude); // Loud = open wide (A)
                } else if (this.currentAmplitude > 0.3) {
                    exp.setValue('ih', this.currentAmplitude); // Medium = 'I' / 'E'
                } else {
                    exp.setValue('ou', this.currentAmplitude * 1.5); // Soft = 'U' / 'O'
                }
            }
            return;
        }

        // Standard GLTF Morph Target Support
        this.currentAmplitude += (targetValue - this.currentAmplitude) * this.lerpSpeed * delta;

        const meshes = this.avatarManager.getSkinnedMeshes();
        meshes.forEach(mesh => {
            if (!mesh.morphTargetDictionary) return;

            this.mouthTargetNames.forEach(targetName => {
                const index = mesh.morphTargetDictionary[targetName];
                if (index !== undefined) {
                    mesh.morphTargetInfluences[index] = this.currentAmplitude;
                }
            });
        });
    }
}
