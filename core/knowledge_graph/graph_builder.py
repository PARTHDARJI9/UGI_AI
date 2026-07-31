import os
from typing import Dict, List, Any
from core.knowledge_graph.analyzer import CodeAnalyzer

class GraphBuilder:
    """Builds relationship graphs from AST analysis data."""
    
    @staticmethod
    def build_dependency_graph(root_dir: str) -> Dict[str, List[str]]:
        """Returns a dict mapping module names to the modules they import."""
        analysis_data = CodeAnalyzer.scan_directory(root_dir)
        dependency_map = {}
        
        # Determine the project root name dynamically or just use relative paths
        project_name = os.path.basename(os.path.normpath(root_dir))
        
        for data in analysis_data:
            filepath = data["file"]
            # Convert absolute path to a dot-separated module path
            rel_path = os.path.relpath(filepath, root_dir)
            module_name = rel_path.replace(os.sep, ".").replace(".py", "")
            
            # Filter imports to only internal project dependencies (heuristically)
            internal_imports = []
            for imp in data["imports"]:
                # If the import starts with a known top-level folder like 'core', 'memory', 'automation', 'api'
                if imp.startswith("core.") or imp.startswith("memory.") or imp.startswith("automation.") or imp.startswith("api.") or imp.startswith("config."):
                    internal_imports.append(imp)
                    
            dependency_map[module_name] = internal_imports
            
        return dependency_map

    @staticmethod
    def build_folder_graph(root_dir: str) -> Dict[str, List[str]]:
        """Groups files by their parent folder."""
        analysis_data = CodeAnalyzer.scan_directory(root_dir)
        folder_map = {}
        
        for data in analysis_data:
            filepath = data["file"]
            rel_path = os.path.relpath(filepath, root_dir)
            folder = os.path.dirname(rel_path)
            if not folder:
                folder = "root"
                
            if folder not in folder_map:
                folder_map[folder] = []
            folder_map[folder].append(os.path.basename(rel_path))
            
        return folder_map
