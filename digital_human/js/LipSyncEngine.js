export class LipSyncEngine {
    constructor(avatarManager) {
        this.avatarManager = avatarManager;
        this.targetAmplitude = 0.0;
        this.currentAmplitude = 0.0;
        this.lerpSpeed = 15.0; // Speed of mouth movement
        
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

        // Determine target value
        const randomFluctuation = this.targetAmplitude > 0.1 ? (Math.random() * 0.2 - 0.1) : 0;
        const targetValue = Math.max(0, Math.min(1, this.targetAmplitude + randomFluctuation));

        // VRM Support
        if (this.avatarManager.vrm && this.avatarManager.vrm.expressionManager) {
            this.currentAmplitude += (targetValue - this.currentAmplitude) * delta * 15;
            this.avatarManager.vrm.expressionManager.setValue('aa', this.currentAmplitude);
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
