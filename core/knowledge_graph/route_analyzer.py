import ast
import os
from typing import List, Dict, Any

class RouteAnalyzer:
    """Scans API files to map HTTP routes and endpoints."""
    
    @staticmethod
    def map_routes(root_dir: str) -> List[Dict[str, Any]]:
        """Finds FastAPI or Flask route decorators."""
        routes = []
        
        for root, _, files in os.walk(root_dir):
            if "venv" in root or "__pycache__" in root:
                continue
                
            for file in files:
                if file.endswith(".py"):
                    filepath = os.path.join(root, file)
                    routes.extend(RouteAnalyzer._extract_routes_from_file(filepath, root_dir))
                    
        return routes
        
    @staticmethod
    def _extract_routes_from_file(filepath: str, root_dir: str) -> List[Dict[str, Any]]:
        routes = []
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source)
            
            rel_path = os.path.relpath(filepath, root_dir)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    # Check decorators
                    for decorator in node.decorator_list:
                        # Looking for @app.get("/path"), @router.post(...)
                        if isinstance(decorator, ast.Call):
                            func = decorator.func
                            if isinstance(func, ast.Attribute):
                                method = func.attr.upper()
                                if method in ["GET", "POST", "PUT", "DELETE", "PATCH", "WEBSOCKET"]:
                                    # Extract the path argument
                                    path = "unknown"
                                    if decorator.args and isinstance(decorator.args[0], ast.Constant):
                                        path = decorator.args[0].value
                                        
                                    routes.append({
                                        "file": rel_path,
                                        "function": node.name,
                                        "method": method,
                                        "path": path
                                    })
        except Exception:
            pass
            
        return routes
