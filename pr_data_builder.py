"""
PR-Based Code Generation Training Data Constructor

This module constructs training data for code generation models by mining real-world
GitHub Pull Requests and converting them into structured software engineering tasks.

Data Structure:
    Each training instance consists of:
    1. Problem Description: Natural language description of the task
    2. Repository Context: Relevant code files and context
    3. Code Edits: The actual code changes (diff)

Reference: Based on the approach described in repository-level code generation research
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import re


@dataclass
class CodeEdit:
    """Represents a single code edit in a file"""
    file_path: str
    old_content: str
    new_content: str
    diff: str
    edit_type: str  # 'add', 'modify', 'delete'


@dataclass
class RepositoryContext:
    """Repository-level code context"""
    relevant_files: Dict[str, str]  # file_path -> file_content
    file_structure: List[str]  # List of all file paths in repo
    dependencies: List[str]  # List of dependencies
    readme_content: Optional[str] = None


@dataclass
class ProblemDescription:
    """Natural language problem description"""
    title: str
    description: str
    issue_content: Optional[str] = None
    labels: List[str] = None
    
    def to_prompt(self) -> str:
        """Convert to a natural language prompt"""
        prompt_parts = [f"# Task: {self.title}"]
        
        if self.description:
            prompt_parts.append(f"\n## Description\n{self.description}")
        
        if self.issue_content:
            prompt_parts.append(f"\n## Related Issue\n{self.issue_content}")
        
        if self.labels:
            prompt_parts.append(f"\n## Labels\n{', '.join(self.labels)}")
        
        return "\n".join(prompt_parts)


@dataclass
class TrainingInstance:
    """A complete training instance for code generation"""
    instance_id: str
    problem: ProblemDescription
    context: RepositoryContext
    edits: List[CodeEdit]
    metadata: Dict
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'instance_id': self.instance_id,
            'problem': asdict(self.problem),
            'context': {
                'relevant_files': self.context.relevant_files,
                'file_structure': self.context.file_structure,
                'dependencies': self.context.dependencies,
                'readme_content': self.context.readme_content,
            },
            'edits': [asdict(edit) for edit in self.edits],
            'metadata': self.metadata,
        }
    
    def to_training_format(self) -> Dict:
        """
        Convert to standard training format for code generation models
        
        Format:
        {
            "instruction": Natural language problem description,
            "input": Repository context and relevant code,
            "output": Expected code edits
        }
        """
        # Construct instruction
        instruction = self.problem.to_prompt()
        
        # Construct input (repository context)
        input_parts = ["# Repository Context\n"]
        
        if self.context.readme_content:
            input_parts.append(f"## README\n```\n{self.context.readme_content}\n```\n")
        
        input_parts.append("## File Structure\n```")
        input_parts.append("\n".join(self.context.file_structure[:50]))  # Limit to 50 files
        input_parts.append("```\n")
        
        input_parts.append("## Relevant Code Files\n")
        for file_path, content in list(self.context.relevant_files.items())[:5]:  # Limit to 5 files
            input_parts.append(f"### {file_path}\n```python\n{content}\n```\n")
        
        # Construct output (code edits)
        output_parts = ["# Code Changes\n"]
        for edit in self.edits:
            output_parts.append(f"## File: {edit.file_path}\n")
            output_parts.append(f"### Edit Type: {edit.edit_type}\n")
            output_parts.append(f"```diff\n{edit.diff}\n```\n")
        
        return {
            "instruction": instruction,
            "input": "\n".join(input_parts),
            "output": "\n".join(output_parts),
            "metadata": self.metadata,
        }


class PRDataBuilder:
    """
    Builder class for constructing training data from GitHub Pull Requests
    
    Workflow:
    1. Fetch PR information (title, description, linked issues)
    2. Extract code changes (diffs)
    3. Reconstruct repository context by reverting PR patch
    4. Retrieve relevant files based on code changes
    5. Construct structured training instance
    """
    
    def __init__(self, output_dir: str = "./pr_training_data"):
        """
        Initialize the PR Data Builder
        
        Args:
            output_dir: Directory to save constructed training data
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def extract_problem_description(
        self,
        pr_title: str,
        pr_description: str,
        issue_content: Optional[str] = None,
        labels: Optional[List[str]] = None
    ) -> ProblemDescription:
        """
        Extract problem description from PR and linked issue
        
        Priority:
        1. Use linked issue content if available
        2. Otherwise use PR title and description
        
        Args:
            pr_title: Pull request title
            pr_description: Pull request description
            issue_content: Content from linked issue (if available)
            labels: PR/Issue labels
        
        Returns:
            ProblemDescription object
        """
        return ProblemDescription(
            title=pr_title,
            description=pr_description,
            issue_content=issue_content,
            labels=labels or []
        )
    
    def parse_diff(self, diff_text: str) -> List[CodeEdit]:
        """
        Parse git diff into structured code edits
        
        Args:
            diff_text: Raw git diff output
        
        Returns:
            List of CodeEdit objects
        """
        edits = []
        
        # Split diff by file
        file_diffs = re.split(r'\ndiff --git', diff_text)
        
        for file_diff in file_diffs:
            if not file_diff.strip():
                continue
            
            # Extract file path
            file_match = re.search(r'a/(.*?) b/(.*?)$', file_diff, re.MULTILINE)
            if not file_match:
                continue
            
            file_path = file_match.group(2)
            
            # Determine edit type
            if '--- /dev/null' in file_diff:
                edit_type = 'add'
            elif '+++ /dev/null' in file_diff:
                edit_type = 'delete'
            else:
                edit_type = 'modify'
            
            # Extract old and new content
            old_lines = []
            new_lines = []
            
            for line in file_diff.split('\n'):
                if line.startswith('-') and not line.startswith('---'):
                    old_lines.append(line[1:])
                elif line.startswith('+') and not line.startswith('+++'):
                    new_lines.append(line[1:])
                elif not line.startswith(('@@', 'diff', 'index', '---', '+++')):
                    old_lines.append(line)
                    new_lines.append(line)
            
            edit = CodeEdit(
                file_path=file_path,
                old_content='\n'.join(old_lines),
                new_content='\n'.join(new_lines),
                diff=file_diff,
                edit_type=edit_type
            )
            edits.append(edit)
        
        return edits
    
    def reconstruct_context(
        self,
        repo_path: str,
        changed_files: List[str],
        max_relevant_files: int = 10
    ) -> RepositoryContext:
        """
        Reconstruct repository context by analyzing changed files and their dependencies
        
        Strategy:
        1. Include all directly changed files
        2. Find files that import/are imported by changed files
        3. Include related test files
        4. Include README and configuration files
        
        Args:
            repo_path: Path to the repository
            changed_files: List of files changed in the PR
            max_relevant_files: Maximum number of relevant files to include
        
        Returns:
            RepositoryContext object
        """
        relevant_files = {}
        file_structure = []
        dependencies = []
        readme_content = None
        
        # Walk through repository
        for root, dirs, files in os.walk(repo_path):
            # Skip common ignore directories
            dirs[:] = [d for d in dirs if d not in {'.git', '__pycache__', 'node_modules', '.venv'}]
            
            for file in files:
                file_path = os.path.relpath(os.path.join(root, file), repo_path)
                file_structure.append(file_path)
                
                # Read README
                if file.upper().startswith('README'):
                    try:
                        with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                            readme_content = f.read()
                    except:
                        pass
                
                # Collect changed files
                if file_path in changed_files:
                    try:
                        with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                            relevant_files[file_path] = f.read()
                    except:
                        pass
        
        # Find related files (simplified - in practice, use AST analysis)
        for changed_file in changed_files:
            # Find test files
            test_file = changed_file.replace('.py', '_test.py')
            if test_file in file_structure and test_file not in relevant_files:
                try:
                    full_path = os.path.join(repo_path, test_file)
                    with open(full_path, 'r', encoding='utf-8') as f:
                        relevant_files[test_file] = f.read()
                except:
                    pass
        
        # Extract dependencies (simplified - parse requirements.txt, package.json, etc.)
        for dep_file in ['requirements.txt', 'package.json', 'go.mod', 'Cargo.toml']:
            dep_path = os.path.join(repo_path, dep_file)
            if os.path.exists(dep_path):
                try:
                    with open(dep_path, 'r', encoding='utf-8') as f:
                        dependencies.append(f.read())
                except:
                    pass
        
        return RepositoryContext(
            relevant_files=relevant_files,
            file_structure=file_structure,
            dependencies=dependencies,
            readme_content=readme_content
        )
    
    def build_training_instance(
        self,
        pr_id: str,
        pr_title: str,
        pr_description: str,
        diff_text: str,
        repo_path: str,
        issue_content: Optional[str] = None,
        labels: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> TrainingInstance:
        """
        Build a complete training instance from PR information
        
        Args:
            pr_id: Pull request ID
            pr_title: PR title
            pr_description: PR description
            diff_text: Git diff output
            repo_path: Path to repository
            issue_content: Linked issue content
            labels: PR/Issue labels
            metadata: Additional metadata
        
        Returns:
            TrainingInstance object
        """
        # Extract problem description
        problem = self.extract_problem_description(
            pr_title, pr_description, issue_content, labels
        )
        
        # Parse code edits
        edits = self.parse_diff(diff_text)
        
        # Get changed files
        changed_files = [edit.file_path for edit in edits]
        
        # Reconstruct context
        context = self.reconstruct_context(repo_path, changed_files)
        
        # Create training instance
        instance = TrainingInstance(
            instance_id=pr_id,
            problem=problem,
            context=context,
            edits=edits,
            metadata=metadata or {
                'created_at': datetime.now().isoformat(),
                'num_files_changed': len(changed_files),
                'num_relevant_files': len(context.relevant_files),
            }
        )
        
        return instance
    
    def save_instance(self, instance: TrainingInstance, format: str = 'standard'):
        """
        Save training instance to file
        
        Args:
            instance: TrainingInstance to save
            format: 'standard' or 'training' format
        """
        if format == 'standard':
            data = instance.to_dict()
            filename = f"{instance.instance_id}_standard.json"
        else:
            data = instance.to_training_format()
            filename = f"{instance.instance_id}_training.json"
        
        output_path = os.path.join(self.output_dir, filename)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"Saved training instance to: {output_path}")
    
    def batch_process(self, pr_list: List[Dict], repo_path: str):
        """
        Batch process multiple PRs
        
        Args:
            pr_list: List of PR information dictionaries
            repo_path: Path to repository
        """
        for pr_info in pr_list:
            try:
                instance = self.build_training_instance(
                    pr_id=pr_info['id'],
                    pr_title=pr_info['title'],
                    pr_description=pr_info['description'],
                    diff_text=pr_info['diff'],
                    repo_path=repo_path,
                    issue_content=pr_info.get('issue_content'),
                    labels=pr_info.get('labels'),
                    metadata=pr_info.get('metadata')
                )
                
                # Save in both formats
                self.save_instance(instance, format='standard')
                self.save_instance(instance, format='training')
                
            except Exception as e:
                print(f"Error processing PR {pr_info.get('id')}: {e}")


def example_usage():
    """Example usage of the PR Data Builder"""
    
    # Initialize builder
    builder = PRDataBuilder(output_dir="./training_data")
    
    # Example PR data (in practice, fetch from GitHub API)
    example_pr = {
        'id': 'PR-12345',
        'title': 'Fix memory leak in data processing pipeline',
        'description': 'This PR fixes a memory leak that occurs when processing large datasets. The issue was caused by not properly closing file handles.',
        'diff': '''diff --git a/src/data_processor.py b/src/data_processor.py
index 1234567..abcdefg 100644
--- a/src/data_processor.py
+++ b/src/data_processor.py
@@ -10,7 +10,8 @@ class DataProcessor:
     def process_file(self, filepath):
-        f = open(filepath, 'r')
-        data = f.read()
+        with open(filepath, 'r') as f:
+            data = f.read()
         return self.transform(data)
''',
        'issue_content': 'Memory usage keeps growing when processing multiple files. Need to investigate and fix.',
        'labels': ['bug', 'performance'],
        'metadata': {
            'author': 'developer123',
            'created_at': '2024-01-15',
        }
    }
    
    # Build training instance
    instance = builder.build_training_instance(
        pr_id=example_pr['id'],
        pr_title=example_pr['title'],
        pr_description=example_pr['description'],
        diff_text=example_pr['diff'],
        repo_path='./example_repo',  # Path to your repository
        issue_content=example_pr['issue_content'],
        labels=example_pr['labels'],
        metadata=example_pr['metadata']
    )
    
    # Save in both formats
    builder.save_instance(instance, format='standard')
    builder.save_instance(instance, format='training')
    
    print("\nTraining instance created successfully!")
    print(f"Problem: {instance.problem.title}")
    print(f"Number of edits: {len(instance.edits)}")
    print(f"Relevant files: {len(instance.context.relevant_files)}")


if __name__ == '__main__':
    example_usage()
