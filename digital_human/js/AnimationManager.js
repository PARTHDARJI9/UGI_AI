import * as THREE from 'three';

export class AnimationManager {
    constructor(avatarManager) {
        this.avatarManager = avatarManager;
        this.mixer = null;
        this.animations = {};
        this.currentAction = null;
        this.clock = new THREE.Clock();

        avatarManager.onLoad((gltf) => {
            if (gltf.animations && gltf.animations.length > 0) {
                this.mixer = new THREE.AnimationMixer(gltf.scene);
                this.animationList = gltf.animations; // Store array for fallback
                gltf.animations.forEach((clip) => {
                    this.animations[clip.name.toLowerCase()] = clip;
                });

                // Try to play 'idle' by default if it exists
                this.setState('IDLE');
            }
        });
    }

    getAnimName(keyword) {
        if (!this.animations) return null;
        keyword = keyword.toLowerCase();

        // ALWAYS prefer procedural idle for VRMs because their built-in idle is often a frozen T-Pose.
        if ((keyword === 'idle' || keyword === 'listening' || keyword === 'thinking') && this.avatarManager && this.avatarManager.vrm) {
            return null;
        }

        if (this.animations[keyword]) return keyword;
        for (let name in this.animations) {
            if (name.includes(keyword)) return name;
        }

        // Fallbacks
        if (keyword === 'idle' || keyword === 'listening' || keyword === 'thinking') {
            if (this.animationList && this.animationList.length > 0) {
                // If idle doesn't exist, try to find ANY animation that looks like idle, stand, or just take the first one
                for (let name in this.animations) {
                    if (name.includes('idle') || name.includes('stand') || name.includes('wait') || name.includes('breath')) return name;
                }
                
                // No valid idle found, return null so procedural idle can drop the T-Pose
                return null;
            }
        }
        if (keyword === 'speaking' || keyword === 'talking') {
            for (let name in this.animations) {
                if (name.includes('talk') || name.includes('speak') || name.includes('explain')) return name;
            }
            return this.getAnimName('idle');
        }
        if (keyword === 'dance') {
            for (let name in this.animations) {
                if (name.includes('dance') || name.includes('hip') || name.includes('twist')) return name;
            }
            // If no dance, just return idle
            return this.getAnimName('idle');
        }
        if (keyword === 'attitude') {
            for (let name in this.animations) {
                if (name.includes('attitude') || name.includes('fold') || name.includes('cross') || name.includes('pose')) return name;
            }
            return this.getAnimName('idle');
        }
        if (keyword === 'sit') {
            for (let name in this.animations) {
                if (name.includes('sit') || name.includes('chair') || name.includes('seated')) return name;
            }
            return this.getAnimName('idle');
        }
        
        return (this.animationList && this.animationList.length > 0) ? this.animationList[0].name : null;
    }

    setState(stateName) {
        this.currentState = stateName;
        let animToPlay = null;

        switch(stateName) {
            case 'IDLE':
                animToPlay = this.getAnimName('idle');
                break;
            case 'LISTENING':
                animToPlay = this.getAnimName('listening');
                break;
            case 'THINKING':
                animToPlay = this.getAnimName('thinking');
                break;
            case 'SPEAKING':
                animToPlay = this.getAnimName('speaking');
                break;
            case 'DANCE':
                animToPlay = this.getAnimName('dance');
                break;
            case 'SIT':
                animToPlay = this.getAnimName('sit');
                break;
            default:
                animToPlay = this.getAnimName('idle');
        }

        if (animToPlay) {
            this.play(animToPlay);
        } else {
            if (this.currentAction) {
                this.currentAction.fadeOut(0.5);
            }
            this.currentAnimName = null;
        }
    }

    play(animName) {
        if (!this.mixer) return;
        
        const clip = this.animations[animName.toLowerCase()];
        if (!clip) {
            console.warn(`Animation '${animName}' not found.`);
            return;
        }

        const action = this.mixer.clipAction(clip);
        if (this.currentAction) {
            this.currentAction.crossFadeTo(action, 0.5, true);
        }
        action.play();
        this.currentAction = action;
        this.currentAnimName = animName; // keep track
    }

    update() {
        const delta = this.clock.getDelta();
        if (this.mixer) {
            this.mixer.update(delta);
        }
        
        // Random Idle Cycling every 60 seconds
        if (this.currentState === 'IDLE' && this.animationList && this.animationList.length > 0) {
            if (!this.lastIdleChange) this.lastIdleChange = 0;
            this.lastIdleChange += delta;
            if (this.lastIdleChange > 60) {
                this.lastIdleChange = 0;
                // Pick a random animation that isn't walking or running
                let validAnims = this.animationList.filter(a => {
                    let n = a.name.toLowerCase();
                    return !n.includes('walk') && !n.includes('run') && !n.includes('dance');
                });
                if (validAnims.length > 1) {
                    let randomAnim = validAnims[Math.floor(Math.random() * validAnims.length)];
                    this.play(randomAnim.name);
                }
            }
        }
    }
}
