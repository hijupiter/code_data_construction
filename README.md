# PR-Based Code Generation Training Data Constructor

## 概述

这个模块用于从 GitHub Pull Requests 中构造代码生成模型的训练数据。它实现了一个完整的数据构造流程，将真实的软件工程任务转换为结构化的训练样本。
参考论文：https://github.com/QwenLM/Qwen3-Coder/blob/main/qwen3_coder_next_tech_report.pdf 

关于论文中构造PR数据的做法：
GitHub Pull Requests (PRs). We construct PR-based training data by mining real-world GitHub pull
requests and converting them into structured software engineering tasks. Each instance consists of
a natural-language problem description, repository-level code context, and corresponding code edits.
Problem descriptions are sourced from linked issues when available, or from PR titles and descriptions
otherwise. Code context is reconstructed by reverting the PR patch and retrieving additional relevant
files from the repository, intentionally introducing realistic mixtures of signal and noise. Edits are
represented using both Search-and-Replace and standard git diff formats to support diverse editing
paradigms. We then apply filtering and benchmark decontamination, removing anomalous files and
instances overlapping with downstream tasks. This formulation encourages the model to localize bugs
and produce precise code edits grounded in natural language descriptions.

## 核心思想

基于研究论文中描述的方法，我们通过挖掘真实的 GitHub Pull Requests 来构造训练数据。每个训练实例包含：

1. **问题描述（Problem Description）**：自然语言描述的任务
   - 优先使用关联的 Issue 内容
   - 否则使用 PR 标题和描述

2. **代码上下文（Repository Context）**：仓库级别的代码环境
   - 通过回退 PR 补丁来重建原始状态
   - 检索与变更相关的文件
   - 包含文件结构、依赖关系等

3. **代码编辑（Code Edits）**：实际的代码变更
   - 精确的代码差异（diff）
   - 基于自然语言描述的代码修改

## 数据结构

### TrainingInstance（训练实例）

```python
{
    "instance_id": "PR-12345",
    "problem": {
        "title": "Fix memory leak in data processing",
        "description": "...",
        "issue_content": "...",
        "labels": ["bug", "performance"]
    },
    "context": {
        "relevant_files": {
            "src/processor.py": "...",
            "tests/test_processor.py": "..."
        },
        "file_structure": ["src/", "tests/", ...],
        "dependencies": ["requirements.txt content"],
        "readme_content": "..."
    },
    "edits": [
        {
            "file_path": "src/processor.py",
            "old_content": "...",
            "new_content": "...",
            "diff": "...",
            "edit_type": "modify"
        }
    ],
    "metadata": {...}
}
```

### 训练格式（Training Format）

转换为标准的指令-输入-输出格式：

```python
{
    "instruction": "# Task: Fix memory leak\n## Description\n...",
    "input": "# Repository Context\n## File Structure\n...\n## Relevant Code\n...",
    "output": "# Code Changes\n## File: src/processor.py\n```diff\n...\n```"
}
```

## 使用方法

### 1. 基本使用

```python
from pr_data_builder import PRDataBuilder

# 初始化构建器
builder = PRDataBuilder(output_dir="./training_data")

# 构建训练实例
instance = builder.build_training_instance(
    pr_id="PR-12345",
    pr_title="Fix memory leak in data processing pipeline",
    pr_description="This PR fixes a memory leak...",
    diff_text=git_diff_output,  # Git diff 输出
    repo_path="/path/to/repository",
    issue_content="Memory usage keeps growing...",  # 可选
    labels=["bug", "performance"],  # 可选
)

# 保存训练数据
builder.save_instance(instance, format='training')
```

### 2. 批量处理

```python
# 准备 PR 列表
pr_list = [
    {
        'id': 'PR-001',
        'title': 'Add new feature',
        'description': '...',
        'diff': '...',
        'issue_content': '...',
        'labels': ['enhancement'],
    },
    # ... more PRs
]

# 批量处理
builder.batch_process(pr_list, repo_path="/path/to/repo")
```

### 3. 与 GitHub API 集成

```python
import requests

def fetch_pr_from_github(owner, repo, pr_number, github_token):
    """从 GitHub API 获取 PR 信息"""
    headers = {'Authorization': f'token {github_token}'}
    
    # 获取 PR 信息
    pr_url = f'https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}'
    pr_data = requests.get(pr_url, headers=headers).json()
    
    # 获取 diff
    diff_url = pr_data['diff_url']
    diff_text = requests.get(diff_url, headers=headers).text
    
    # 获取关联的 issue
    issue_content = None
    if pr_data.get('body') and '#' in pr_data['body']:
        # 解析 issue 编号并获取内容
        # ...
        pass
    
    return {
        'id': f"PR-{pr_number}",
        'title': pr_data['title'],
        'description': pr_data['body'],
        'diff': diff_text,
        'issue_content': issue_content,
        'labels': [label['name'] for label in pr_data.get('labels', [])],
        'metadata': {
            'author': pr_data['user']['login'],
            'created_at': pr_data['created_at'],
            'merged_at': pr_data.get('merged_at'),
        }
    }

# 使用示例
pr_info = fetch_pr_from_github('owner', 'repo', 123, 'your_token')
instance = builder.build_training_instance(**pr_info, repo_path='./repo')
```

## 数据构造流程详解

### Step 1: 提取问题描述

```python
def extract_problem_description(pr_title, pr_description, issue_content):
    """
    优先级：
    1. 使用关联的 Issue 内容（如果可用）
    2. 否则使用 PR 标题和描述
    
    这样可以获得更详细的任务描述
    """
    return ProblemDescription(
        title=pr_title,
        description=pr_description,
        issue_content=issue_content
    )
```

### Step 2: 解析代码变更

```python
def parse_diff(diff_text):
    """
    解析 git diff 输出，提取：
    - 变更的文件路径
    - 旧内容和新内容
    - 编辑类型（添加/修改/删除）
    - 完整的 diff
    """
    # 使用正则表达式解析 diff 格式
    # 识别文件边界、变更类型
    # 提取具体的代码变更
    pass
```

### Step 3: 重建代码上下文

```python
def reconstruct_context(repo_path, changed_files):
    """
    策略：
    1. 包含所有直接变更的文件
    2. 查找导入/被导入的相关文件
    3. 包含相关的测试文件
    4. 包含 README 和配置文件
    
    这样可以提供完整的代码环境
    """
    # 遍历仓库
    # 识别相关文件
    # 提取依赖关系
    pass
```

### Step 4: 构造训练格式

```python
def to_training_format(instance):
    """
    转换为标准训练格式：
    
    instruction: 任务描述（自然语言）
    input: 代码上下文（仓库结构、相关文件）
    output: 期望的代码变更（diff 格式）
    
    这种格式适合大多数代码生成模型
    """
    pass
```

## 当前实现的功能

### 1. 基础文件检索

当前实现包括：
- 自动包含所有直接修改的文件
- 查找对应的测试文件（如 `file.py` -> `file_test.py`）
- 包含 README 和依赖配置文件（requirements.txt, package.json 等）

### 2. 数据过滤和质量控制

已实现的过滤功能（见 `github_pr_collector.py` 中的 `filter_valid_prs` 函数）：
- PR 必须已合并
- 代码变更不能太大（默认 < 500 行）
- 必须有清晰的问题描述
- 必须包含源代码变更（非仅文档）

### 3. 多格式输出

- **标准格式**：完整的结构化数据（`to_dict()`）
- **训练格式**：instruction-input-output 格式（`to_training_format()`）

## 已实现的高级功能 ✨

所有高级功能已在 `advanced_features.py` 中实现！

### 1. 智能文件检索（基于 AST）

```python
from advanced_features import SmartFileRetriever

# 创建检索器
retriever = SmartFileRetriever(repo_path="./repo")

# 查找相关文件
relations = retriever.find_related_files("src/processor.py")

for relation in relations:
    print(f"{relation.file_path} ({relation.relation_type})")
    # 输出示例：
    # src/utils.py (import)
    # src/main.py (imported_by)
    # tests/test_processor.py (test)
```

**功能特性：**
- ✅ 基于 AST 分析查找导入的模块
- ✅ 查找被导入的位置（反向依赖）
- ✅ 识别继承关系
- ✅ 自动查找测试文件

### 2. 代码定位

```python
from advanced_features import BugLocalizer

# 创建定位器
localizer = BugLocalizer(repo_path="./repo")

# 根据问题描述定位代码
problem = "Memory leak in file processing"
code_context = {
    "processor.py": "...",
    "utils.py": "...",
}

locations = localizer.localize_bug(problem, code_context)

for loc in locations:
    print(f"{loc['file_path']}: {loc['confidence']:.2%}")
    # 输出示例：
    # processor.py: 75.00%
    # utils.py: 25.00%
```

**功能特性：**
- ✅ 从问题描述中提取关键词
- ✅ 在代码中搜索关键词匹配
- ✅ 计算置信度分数
- ✅ 按相关性排序

### 3. 数据增强

```python
from advanced_features import DataAugmentor

augmentor = DataAugmentor()

# 生成增强数据
augmented_instances = augmentor.augment_training_data(instance)

print(f"Generated {len(augmented_instances)} instances")
# 输出：Generated 3 instances (原始 + 2个变体)
```

**增强策略：**
- ✅ 改写问题描述（添加不同前缀）
- ✅ 调整代码上下文顺序
- ✅ 添加噪声（模拟不完美的上下文）

### 4. 并行处理

```python
from advanced_features import parallel_process

# 并行处理多个 PR
results = parallel_process(
    pr_list=pr_list,
    builder=builder,
    repo_path="./repo",
    max_workers=4  # 4个并行线程
)

print(f"Processed {len(results)} PRs")
```

**性能提升：**
- ✅ 多线程并行处理
- ✅ 自动错误处理
- ✅ 进度跟踪

### 5. 缓存机制

```python
from advanced_features import ContextCache

cache = ContextCache(cache_dir=".cache")

# 缓存上下文
cache.set(repo_path, changed_files, context)

# 获取缓存
cached_context = cache.get(repo_path, changed_files)

# 清空缓存
cache.clear()
```

**缓存特性：**
- ✅ 基于 MD5 的缓存键
- ✅ Pickle 序列化
- ✅ 自动缓存管理

### 6. 质量验证

```python
from advanced_features import validate_instance

# 验证实例质量
if validate_instance(instance.to_dict()):
    builder.save_instance(instance)
else:
    print("⚠️  Low quality instance, skipping")
```

**验证规则：**
- ✅ 标题长度检查
- ✅ 代码变更存在性
- ✅ 上下文完整性
- ✅ Diff 有效性
- ✅ 变更大小限制

### 7. 工具函数

```python
from advanced_features import (
    filter_source_files,
    estimate_context_size,
    truncate_context,
    detect_language,
    analyze_dependencies,
)

# 过滤源代码文件
source_files = filter_source_files(all_files)

# 估算上下文大小
size = estimate_context_size(context)

# 截断过大的上下文
truncated = truncate_context(context, max_size=50000)

# 检测语言
language = detect_language("main.py")  # 'python'

# 分析依赖
deps = analyze_dependencies(code, language)
```

## 快速开始使用高级功能

### 安装依赖

```bash
# 基础依赖已包含在标准库中
# 如需支持更多语言的 AST 分析，可安装：
pip install tree-sitter
```

### 运行示例

```bash
# 查看所有高级功能示例
python advanced_examples.py

# 运行测试
python test_advanced_features.py
```

### 集成到你的项目

查看 [`INTEGRATION_GUIDE.md`](INTEGRATION_GUIDE.md) 了解如何将这些功能集成到你的项目中。

## 文件说明

- **`advanced_features.py`** - 所有高级功能的实现
- **`advanced_examples.py`** - 使用示例和演示
- **`test_advanced_features.py`** - 单元测试
- **`INTEGRATION_GUIDE.md`** - 集成指南

## 输出格式示例

### Standard Format（标准格式）

```json
{
  "instance_id": "PR-12345",
  "problem": {
    "title": "Fix memory leak in data processing pipeline",
    "description": "This PR fixes a memory leak that occurs when processing large datasets.",
    "issue_content": "Memory usage keeps growing when processing multiple files.",
    "labels": ["bug", "performance"]
  },
  "context": {
    "relevant_files": {
      "src/data_processor.py": "class DataProcessor:\n    def process_file(self, filepath):\n        f = open(filepath, 'r')\n        data = f.read()\n        return self.transform(data)"
    },
    "file_structure": ["src/", "tests/", "README.md"],
    "dependencies": ["pandas>=1.0.0", "numpy>=1.18.0"]
  },
  "edits": [
    {
      "file_path": "src/data_processor.py",
      "old_content": "f = open(filepath, 'r')\ndata = f.read()",
      "new_content": "with open(filepath, 'r') as f:\n    data = f.read()",
      "diff": "...",
      "edit_type": "modify"
    }
  ]
}
```

### Training Format（训练格式）

```json
{
  "instruction": "# Task: Fix memory leak in data processing pipeline\n\n## Description\nThis PR fixes a memory leak that occurs when processing large datasets.\n\n## Related Issue\nMemory usage keeps growing when processing multiple files.",
  
  "input": "# Repository Context\n\n## File Structure\n```\nsrc/\ntests/\nREADME.md\n```\n\n## Relevant Code Files\n\n### src/data_processor.py\n```python\nclass DataProcessor:\n    def process_file(self, filepath):\n        f = open(filepath, 'r')\n        data = f.read()\n        return self.transform(data)\n```",
  
  "output": "# Code Changes\n\n## File: src/data_processor.py\n\n### Edit Type: modify\n\n```diff\n-        f = open(filepath, 'r')\n-        data = f.read()\n+        with open(filepath, 'r') as f:\n+            data = f.read()\n```"
}
```

## 最佳实践

### 1. 数据收集

- **选择高质量的 PR**：已合并、有清晰描述、代码审查通过
- **多样性**：包含不同类型的任务（bug 修复、新功能、重构等）
- **规模控制**：避免过大的 PR（>500 行变更）

### 2. 上下文构建

- **相关性**：只包含与变更相关的文件
- **完整性**：确保包含足够的上下文理解代码
- **大小限制**：控制上下文大小以适应模型输入限制

### 3. 质量控制

```python
def validate_instance(instance):
    """验证训练实例的质量"""
    checks = [
        len(instance.problem.title) > 10,  # 有意义的标题
        len(instance.edits) > 0,  # 有实际的代码变更
        len(instance.context.relevant_files) > 0,  # 有代码上下文
        all(edit.diff for edit in instance.edits),  # 所有编辑都有 diff
    ]
    return all(checks)
```

## 扩展和定制

### 1. 支持更多语言

```python
LANGUAGE_EXTENSIONS = {
    'python': ['.py'],
    'javascript': ['.js', '.jsx', '.ts', '.tsx'],
    'java': ['.java'],
    'go': ['.go'],
    'rust': ['.rs'],
}

def detect_language(file_path):
    ext = os.path.splitext(file_path)[1]
    for lang, exts in LANGUAGE_EXTENSIONS.items():
        if ext in exts:
            return lang
    return 'unknown'
```

### 2. 集成代码分析工具

```python
import ast  # Python AST
# 或使用 tree-sitter 支持多语言

def analyze_dependencies(file_content, language):
    """使用 AST 分析代码依赖关系"""
    if language == 'python':
        tree = ast.parse(file_content)
        imports = [node.names[0].name for node in ast.walk(tree) 
                   if isinstance(node, ast.Import)]
        return imports
    # 支持其他语言...
```

### 3. 添加数据增强

```python
def augment_training_data(instance):
    """数据增强策略"""
    augmented = []
    
    # 1. 变换问题描述的表达方式
    # 2. 调整代码上下文的顺序
    # 3. 添加相关但不同的代码示例
    
    return augmented
```

## 性能优化

### 1. 并行处理

```python
from concurrent.futures import ThreadPoolExecutor

def parallel_process(pr_list, repo_path, max_workers=4):
    """并行处理多个 PR"""
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(builder.build_training_instance, **pr_info)
            for pr_info in pr_list
        ]
        results = [f.result() for f in futures]
    return results
```

### 2. 缓存机制

```python
import hashlib
import pickle

def cache_context(repo_path, changed_files):
    """缓存代码上下文以避免重复计算"""
    cache_key = hashlib.md5(
        f"{repo_path}:{','.join(sorted(changed_files))}".encode()
    ).hexdigest()
    
    cache_file = f".cache/{cache_key}.pkl"
    if os.path.exists(cache_file):
        with open(cache_file, 'rb') as f:
            return pickle.load(f)
    
    # 计算并缓存
    context = reconstruct_context(repo_path, changed_files)
    with open(cache_file, 'wb') as f:
        pickle.dump(context, f)
    
    return context
```

## 常见问题

### Q1: 如何处理大型 PR？

大型 PR（>500 行变更）通常包含多个独立的变更。建议：
- 将大型 PR 拆分为多个训练实例
- 每个实例关注一个具体的变更
- 或者过滤掉过大的 PR

### Q2: 如何获取历史代码状态？

使用 git 命令回退到 PR 之前的状态：
```bash
git checkout <commit_before_pr>
# 提取代码上下文
git checkout <current_branch>
```

### Q3: 如何处理二进制文件变更？

过滤掉二进制文件（图片、编译产物等），只关注源代码文件。

## 参考资源

- GitHub API 文档: https://docs.github.com/en/rest
- Git Diff 格式: https://git-scm.com/docs/git-diff
- 代码生成模型训练: 相关研究论文

## 许可证

Apache License 2.0
