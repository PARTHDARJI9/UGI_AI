import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';

export class AvatarManager {
    constructor(scene) {
        this.scene = scene;
        this.loader = new GLTFLoader();
        this.avatar = null;
        this.skinnedMeshes = [];
        this.onLoadCallbacks = [];
    }

    load(url) {
        return new Promise((resolve, reject) => {
            // Clear old data and properly dispose WebGL resources to prevent Out Of Memory errors
            if (this.avatar) {
                this.avatar.traverse((child) => {
                    if (child.isMesh) {
                        if (child.geometry) child.geometry.dispose();
                        if (child.material) {
                            let mats = Array.isArray(child.material) ? child.material : [child.material];
                            mats.forEach(m => {
                                if (m.map) m.map.dispose();
                                if (m.lightMap) m.lightMap.dispose();
                                if (m.bumpMap) m.bumpMap.dispose();
                                if (m.normalMap) m.normalMap.dispose();
                                if (m.specularMap) m.specularMap.dispose();
                                if (m.envMap) m.envMap.dispose();
                                m.dispose();
                            });
                        }
                    }
                });
                if (this.scene) this.scene.remove(this.avatar);
            }

            this.skinnedMeshes = [];
            this.headBone = null;
            this.neckBone = null;
            this.vrm = null;
            this.avatar = null;

            this.loader.register((parser) => {
                return new VRMLoaderPlugin(parser);
            });
            
            this.loader.load(
                url,
                (gltf) => {
                    this.avatar = gltf.scene;

                    // Handle VRM Specifics
                    if (gltf.userData.vrm) {
                        this.vrm = gltf.userData.vrm;
                        VRMUtils.removeUnnecessaryVertices(gltf.scene);
                        VRMUtils.removeUnnecessaryJoints(gltf.scene);

                        // VRMs usually face opposite Z by default in some engines, 
                        // but Three.js standardizes them. We'll leave rotation alone unless needed.
                        
                        // Map bones using the raw bones so our rotations apply directly to the mesh
                        this.headBone = this.vrm.humanoid.getRawBoneNode('head');
                        this.neckBone = this.vrm.humanoid.getRawBoneNode('neck');
                        this.rightArmBone = this.vrm.humanoid.getRawBoneNode('rightUpperArm');
                        this.leftArmBone = this.vrm.humanoid.getRawBoneNode('leftUpperArm');
                        this.rightForeArmBone = this.vrm.humanoid.getRawBoneNode('rightLowerArm');
                        this.leftForeArmBone = this.vrm.humanoid.getRawBoneNode('leftLowerArm');
                        this.rightHandBone = this.vrm.humanoid.getRawBoneNode('rightHand');
                        this.leftHandBone = this.vrm.humanoid.getRawBoneNode('leftHand');

                        const vrmBones = [this.headBone, this.neckBone, this.rightArmBone, this.leftArmBone, this.rightForeArmBone, this.leftForeArmBone, this.rightHandBone, this.leftHandBone];
                        vrmBones.forEach(b => {
                            if (b) {
                                b.userData.initialRotation = b.rotation.clone();
                                b.userData.initialPosition = b.position.clone();
                            }
                        });

                        this.scene.add(this.avatar);
                        
                        // Fix shadows and save initial rotations
                        this.avatar.traverse((child) => {
                            if (child.isMesh) {
                                child.castShadow = true;
                                child.receiveShadow = true;
                            }
                            if (child.isSkinnedMesh) {
                                this.skinnedMeshes.push(child);
                            }
                            // Save initial rotations for all nodes to be safe (VRM bones might not have isBone=true)
                            child.userData.initialRotation = child.rotation.clone();
                            child.userData.initialPosition = child.position.clone();
                        });

                        // Standard scale for VRMs is 1.0 (they are actual human size in meters)
                        this.avatar.scale.set(1.5, 1.5, 1.5); 
                        this.avatar.position.set(0, 0, 0);

                        this.onLoadCallbacks.forEach(cb => cb(gltf));
                        resolve(gltf);
                        return;
                    }

                    this.scene.add(this.avatar);
                    
                    // Remove problematic Box3 offset
                    // We'll set a default scale. If it's too big or small, we can adjust.
                    this.avatar.scale.set(1.5, 1.5, 1.5);
                    this.avatar.position.set(0, 0, 0);

                    // Find Head/Neck/Arm bones for procedural movement
                    this.headBone = null;
                    this.neckBone = null;
                    this.rightArmBone = null;
                    this.rightHandBone = null;

                    this.avatar.traverse((child) => {
                        if (child.isMesh) {
                            child.castShadow = true;
                            child.receiveShadow = true;
                        }
                        if (child.isSkinnedMesh) {
                            this.skinnedMeshes.push(child);
                        }
                        if (child.isBone) {
                            const name = child.name.toLowerCase();
                            if (name.includes('head')) this.headBone = child;
                            if (name.includes('neck')) this.neckBone = child;
                            
                            // Try to find arm/hand bones
                            if (name.includes('right') || name.includes('_r') || name.endsWith('r')) {
                                if (name.includes('arm')) {
                                    if (name.includes('fore') || name.includes('lower')) {
                                        if (!this.rightForeArmBone) this.rightForeArmBone = child;
                                    } else {
                                        if (!this.rightArmBone) this.rightArmBone = child;
                                    }
                                }
                                if (name.includes('hand')) this.rightHandBone = child;
                            }
                            if (name.includes('left') || name.includes('_l') || name.endsWith('l')) {
                                if (name.includes('arm')) {
                                    if (name.includes('fore') || name.includes('lower')) {
                                        if (!this.leftForeArmBone) this.leftForeArmBone = child;
                                    } else {
                                        if (!this.leftArmBone) this.leftArmBone = child;
                                    }
                                }
                                if (name.includes('hand')) this.leftHandBone = child;
                            }
                            
                            // Save initial rotations for procedural animation to prevent breaking T-pose
                            child.userData.initialRotation = child.rotation.clone();
                            child.userData.initialPosition = child.position.clone();
                        }
                    });

                    this.onLoadCallbacks.forEach(cb => cb(gltf));
                    resolve(gltf);
                },
                (progress) => {
                    console.log(`Loading Avatar: ${(progress.loaded / progress.total * 100)}%`);
                },
                (error) => {
                    console.error('Error loading avatar:', error);
                    reject(error);
                }
            );
        });
    }

    onLoad(callback) {
        this.onLoadCallbacks.push(callback);
    }

    getSkinnedMeshes() {
        return this.skinnedMeshes;
    }
}
