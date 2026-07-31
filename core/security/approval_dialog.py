import tkinter as tk
from tkinter import messagebox

class ApprovalDialog:
    @staticmethod
    def ask_approval(action_desc: str) -> bool:
        """Blocks and prompts the user to approve a dangerous action."""
        root = tk.Tk()
        root.withdraw() # Hide the main window
        root.attributes("-topmost", True) # Bring to front
        
        result = messagebox.askyesno(
            "UGI Security Alert - Action Approval Required",
            f"UGI is attempting to perform a sensitive action:\n\n{action_desc}\n\nDo you want to ALLOW this action?",
            icon='warning',
            parent=root
        )
        
        root.destroy()
        return result
