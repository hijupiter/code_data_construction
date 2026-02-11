"""
Simple Example: PR Data Construction

This example demonstrates the basic workflow of constructing
training data from a mock Pull Request.
"""

from pr_data_builder import PRDataBuilder, ProblemDescription, CodeEdit, RepositoryContext, TrainingInstance
import json


def create_mock_pr_data():
    """Create mock PR data for demonstration"""
    
    # Example 1: Bug Fix PR
    bug_fix_pr = {
        'id': 'example-PR-001',
        'title': 'Fix memory leak in file processing',
        'description': '''
This PR fixes a critical memory leak that occurs when processing large files.
The issue was caused by not properly closing file handles after reading.

Changes:
- Modified data_processor.py to use context manager
- Added proper resource cleanup
- Updated tests to verify fix
        ''',
        'diff': '''diff --git a/src/data_processor.py b/src/data_processor.py
index 1234567..abcdefg 100644
--- a/src/data_processor.py
+++ b/src/data_processor.py
@@ -15,8 +15,8 @@ class DataProcessor:
         Process a single file and return transformed data
         \'\'\'
-        f = open(filepath, 'r')
-        data = f.read()
-        f.close()
+        with open(filepath, 'r') as f:
+            data = f.read()
         return self.transform(data)
''',
        'issue_content': '''
Memory usage keeps growing when processing multiple files in batch mode.
After processing 100 files, memory usage reaches 2GB and continues to grow.
This causes the application to crash on systems with limited memory.

Steps to reproduce:
1. Run batch processor with 100+ files
2. Monitor memory usage
3. Observe continuous growth

Expected: Memory should be released after each file
Actual: Memory keeps accumulating
        ''',
        'labels': ['bug', 'critical', 'performance'],
    }
    
    # Example 2: Feature Addition PR
    feature_pr = {
        'id': 'example-PR-002',
        'title': 'Add support for JSON output format',
        'description': '''
This PR adds support for exporting data in JSON format.

New features:
- JSONExporter class
- Command-line option --format=json
- Unit tests for JSON export
        ''',
        'diff': '''diff --git a/src/exporters.py b/src/exporters.py
new file mode 100644
index 0000000..1234567
--- /dev/null
+++ b/src/exporters.py
@@ -0,0 +1,20 @@
+import json
+
+class JSONExporter:
+    """Export data in JSON format"""
+    
+    def __init__(self, indent=2):
+        self.indent = indent
+    
+    def export(self, data, output_path):
+        """
+        Export data to JSON file
+        
+        Args:
+            data: Data to export
+            output_path: Output file path
+        """
+        with open(output_path, 'w') as f:
+            json.dump(data, f, indent=self.indent)
''',
        'issue_content': '''
Feature Request: JSON Export

Many users have requested the ability to export data in JSON format
for easier integration with other tools and APIs.

Requirements:
- Support standard JSON format
- Allow customization of indentation
- Handle nested data structures
- Provide command-line interface
        ''',
        'labels': ['enhancement', 'feature'],
    }
    
    return [bug_fix_pr, feature_pr]


def example_basic_usage():
    """Example 1: Basic usage with mock data"""
    print("=" * 60)
    print("Example 1: Basic Usage")
    print("=" * 60)
    
    # Initialize builder
    builder = PRDataBuilder(output_dir="./example_output")
    
    # Get mock PR data
    pr_list = create_mock_pr_data()
    
    # Process first PR (bug fix)
    pr = pr_list[0]
    print(f"\nProcessing: {pr['title']}")
    
    # Note: In real usage, you would provide actual repo_path
    # For this example, we'll create a minimal instance manually
    
    # Create problem description
    problem = builder.extract_problem_description(
        pr_title=pr['title'],
        pr_description=pr['description'],
        issue_content=pr['issue_content'],
        labels=pr['labels']
    )
    
    print(f"\nProblem Description:")
    print(f"  Title: {problem.title}")
    print(f"  Labels: {', '.join(problem.labels)}")
    
    # Parse diff
    edits = builder.parse_diff(pr['diff'])
    print(f"\nCode Edits:")
    for edit in edits:
        print(f"  File: {edit.file_path}")
        print(f"  Type: {edit.edit_type}")
        print(f"  Lines changed: ~{len(edit.diff.split(chr(10)))}")
    
    print("\n✓ Basic usage example completed")


def example_training_format():
    """Example 2: Convert to training format"""
    print("\n" + "=" * 60)
    print("Example 2: Training Format Conversion")
    print("=" * 60)
    
    # Create a complete training instance manually
    problem = ProblemDescription(
        title="Fix memory leak in file processing",
        description="This PR fixes a memory leak when processing large files.",
        issue_content="Memory usage keeps growing when processing multiple files.",
        labels=["bug", "performance"]
    )
    
    context = RepositoryContext(
        relevant_files={
            "src/data_processor.py": """class DataProcessor:
    def process_file(self, filepath):
        f = open(filepath, 'r')
        data = f.read()
        f.close()
        return self.transform(data)
"""
        },
        file_structure=["src/", "tests/", "README.md"],
        dependencies=["pandas>=1.0.0"],
        readme_content="# Data Processor\n\nA tool for processing data files."
    )
    
    edits = [
        CodeEdit(
            file_path="src/data_processor.py",
            old_content="f = open(filepath, 'r')\ndata = f.read()\nf.close()",
            new_content="with open(filepath, 'r') as f:\n    data = f.read()",
            diff="-        f = open(filepath, 'r')\n-        data = f.read()\n-        f.close()\n+        with open(filepath, 'r') as f:\n+            data = f.read()",
            edit_type="modify"
        )
    ]
    
    instance = TrainingInstance(
        instance_id="example-001",
        problem=problem,
        context=context,
        edits=edits,
        metadata={"example": True}
    )
    
    # Convert to training format
    training_data = instance.to_training_format()
    
    print("\nTraining Format Structure:")
    print(f"  Instruction length: {len(training_data['instruction'])} chars")
    print(f"  Input length: {len(training_data['input'])} chars")
    print(f"  Output length: {len(training_data['output'])} chars")
    
    print("\n--- Instruction Preview ---")
    print(training_data['instruction'][:200] + "...")
    
    print("\n--- Input Preview ---")
    print(training_data['input'][:200] + "...")
    
    print("\n--- Output Preview ---")
    print(training_data['output'][:200] + "...")
    
    # Save to file
    output_file = "./example_output/training_format_example.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(training_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved training format example to: {output_file}")


def example_batch_processing():
    """Example 3: Batch processing multiple PRs"""
    print("\n" + "=" * 60)
    print("Example 3: Batch Processing")
    print("=" * 60)
    
    builder = PRDataBuilder(output_dir="./example_output")
    pr_list = create_mock_pr_data()
    
    print(f"\nProcessing {len(pr_list)} PRs...")
    
    for i, pr in enumerate(pr_list, 1):
        print(f"\n[{i}/{len(pr_list)}] {pr['title']}")
        
        # Parse diff to get changed files
        edits = builder.parse_diff(pr['diff'])
        changed_files = [edit.file_path for edit in edits]
        
        print(f"  Changed files: {', '.join(changed_files)}")
        print(f"  Labels: {', '.join(pr['labels'])}")
        print(f"  Has linked issue: {'Yes' if pr['issue_content'] else 'No'}")
    
    print("\n✓ Batch processing example completed")


def example_quality_filtering():
    """Example 4: Quality filtering"""
    print("\n" + "=" * 60)
    print("Example 4: Quality Filtering")
    print("=" * 60)
    
    pr_list = create_mock_pr_data()
    
    # Add some invalid PRs for demonstration
    invalid_prs = [
        {'id': 'invalid-1', 'title': 'Fix', 'description': '', 'diff': '', 'labels': []},
        {'id': 'invalid-2', 'title': 'Update README.md', 'description': 'typo fix', 'diff': 'diff --git a/README.md...', 'labels': ['docs']},
    ]
    
    all_prs = pr_list + invalid_prs
    
    print(f"\nTotal PRs: {len(all_prs)}")
    
    # Filter criteria
    valid_prs = []
    for pr in all_prs:
        # Check title length
        if len(pr['title']) < 10:
            print(f"  ✗ {pr['id']}: Title too short")
            continue
        
        # Check has description
        if not pr['description'].strip():
            print(f"  ✗ {pr['id']}: No description")
            continue
        
        # Check has code changes
        if not pr['diff'].strip():
            print(f"  ✗ {pr['id']}: No code changes")
            continue
        
        print(f"  ✓ {pr['id']}: Valid")
        valid_prs.append(pr)
    
    print(f"\nValid PRs: {len(valid_prs)}/{len(all_prs)}")
    print("✓ Quality filtering example completed")


def main():
    """Run all examples"""
    print("\n" + "=" * 60)
    print("PR-Based Training Data Construction Examples")
    print("=" * 60)
    
    # Run examples
    example_basic_usage()
    example_training_format()
    example_batch_processing()
    example_quality_filtering()
    
    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Review the generated files in ./example_output/")
    print("2. Try with real GitHub PRs using github_pr_collector.py")
    print("3. Customize the data format for your specific model")
    print("4. Add more quality filters and data augmentation")


if __name__ == '__main__':
    main()
