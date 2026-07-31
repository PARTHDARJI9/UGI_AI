import os

class CodeGenerator:
    """Helper to structure prompts for code generation tasks."""
    
    @staticmethod
    def get_docs_prompt(file_content: str) -> str:
        return (
            "You are an expert Python developer. Read the following code and add Google-style docstrings "
            "to every class and function. Return ONLY the fully updated python code without any markdown wrapper if possible, "
            "or clearly formatted. \n\nCode:\n" + file_content
        )
        
    @staticmethod
    def get_unit_test_prompt(file_content: str) -> str:
        return (
            "You are an expert QA Engineer. Write a comprehensive suite of `pytest` unit tests for the following Python code. "
            "Mock external dependencies where necessary. Return ONLY the `test_*.py` script code.\n\nCode:\n" + file_content
        )
