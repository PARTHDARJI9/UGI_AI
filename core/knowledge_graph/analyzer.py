import ast
import os
from typing import Dict, List, Any

class CodeAnalyzer:
    """Parses Python AST to extract imports, classes, and functions."""
    
    @staticmethod
    def analyze_file(filepath: str) -> Dict[str, Any]:
        result = {
            "file": filepath,
            "imports": [],
            "classes": [],
            "functions": []
        }
        
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        result["imports"].append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        result["imports"].append(node.module)
                elif isinstance(node, ast.ClassDef):
                    methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                    result["classes"].append({"name": node.name, "methods": methods})
                elif isinstance(node, ast.FunctionDef):
                    # Only grab top-level functions (not methods)
                    result["functions"].append(node.name)
                    
        except Exception as e:
            # print(f"Error parsing {filepath}: {e}")
            pass
            
        return result

    @staticmethod
    def scan_directory(root_dir: str, exclude_dirs: List[str] = None) -> List[Dict[str, Any]]:
        if exclude_dirs is None:
            exclude_dirs = ["venv", "__pycache__", ".git", ".idea"]
            
        all_data = []
        for root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            for file in files:
                if file.endswith(".py"):
                    filepath = os.path.join(root, file)
                    data = CodeAnalyzer.analyze_file(filepath)
                    all_data.append(data)
        return all_data
