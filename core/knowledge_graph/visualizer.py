from typing import Dict, List, Any

class MermaidVisualizer:
    """Generates Mermaid JS syntax from knowledge graph data."""
    
    @staticmethod
    def generate_dependency_graph(dep_map: Dict[str, List[str]]) -> str:
        """Generates a Mermaid graph TD for module dependencies."""
        lines = ["```mermaid", "graph TD"]
        for module, imports in dep_map.items():
            mod_id = module.replace(".", "_")
            # If the module has no internal imports, we still might want to show it,
            # but usually it's cleaner to only show connected nodes.
            for imp in imports:
                imp_id = imp.replace(".", "_")
                lines.append(f"    {mod_id}[{module}] --> {imp_id}[{imp}]")
        lines.append("```")
        return "\n".join(lines)

    @staticmethod
    def generate_schema_graph(schema: Dict[str, Any]) -> str:
        """Generates an ER diagram for the database schema."""
        if "error" in schema:
            return f"Error reading schema: {schema['error']}"
            
        lines = ["```mermaid", "erDiagram"]
        for table_name, data in schema.items():
            # Table definition
            lines.append(f"    {table_name} {{")
            for col in data["columns"]:
                col_type = col["type"].replace(" ", "_") if col["type"] else "TEXT"
                lines.append(f"        {col_type} {col['name']}")
            lines.append("    }")
            
            # Relationships
            for fk in data["foreign_keys"]:
                to_table = fk["table"]
                lines.append(f"    {table_name} ||--o{{ {to_table} : references")
                
        lines.append("```")
        return "\n".join(lines)

    @staticmethod
    def generate_route_table(routes: List[Dict[str, Any]]) -> str:
        """Generates a Markdown table for API routes."""
        lines = ["| Method | Path | Function | File |"]
        lines.append("|---|---|---|---|")
        for r in routes:
            lines.append(f"| {r['method']} | {r['path']} | `{r['function']}` | `{r['file']}` |")
        return "\n".join(lines)
