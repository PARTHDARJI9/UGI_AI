import sys
import pygltflib

def get_animations(glb_path):
    try:
        gltf = pygltflib.GLTF2().load(glb_path)
        animations = gltf.animations
        if not animations:
            print(f"No animations found in {glb_path}")
            return
        print(f"Found {len(animations)} animations in {glb_path}:")
        for i, anim in enumerate(animations):
            print(f"  {i}: {anim.name}")
    except Exception as e:
        print(f"Error reading {glb_path}: {e}")

if __name__ == "__main__":
    get_animations(r"c:\Users\Admin\OneDrive\Desktop\UGI_AI\digital_human\assets\Girl_Avatar.glb")
    get_animations(r"c:\Users\Admin\OneDrive\Desktop\UGI_AI\digital_human\assets\anime_girl.glb")
