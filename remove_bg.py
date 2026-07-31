from rembg import remove
from PIL import Image
import os

input_path = r"C:\Users\Admin\.gemini\antigravity-ide\brain\75748a53-3c91-456e-9642-8c53fa63cb6f\ugi_avatar_raw_1780117394418.png"
output_path = r"c:\Users\Admin\OneDrive\Desktop\UGI_AI\assets\avatar_base.png"

try:
    print("Loading image...")
    input_image = Image.open(input_path)
    print("Removing background...")
    output_image = remove(input_image)
    
    # Save as avatar_base.png
    print("Saving output...")
    output_image.save(output_path, "PNG")
    print("Avatar successfully replaced!")
except Exception as e:
    print(f"Error: {e}")
