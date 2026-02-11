# Quick Start Guide

## 快速开始

### 1. 运行示例（无需 GitHub API）

```bash
cd D:/job_code/PartnerAI/data_construction
python example_usage.py
```

这将运行所有示例，展示：
- 基本用法
- 训练格式转换
- 批量处理
- 质量过滤

输出文件将保存在 `./example_output/` 目录。

### 2. 从 GitHub 收集真实数据

#### 步骤 1: 获取 GitHub Token

1. 访问 https://github.com/settings/tokens
2. 点击 "Generate new token (classic)"
3. 选择权限：`repo` (完整仓库访问)
4. 生成并复制 token

#### 步骤 2: 克隆目标仓库

```bash
# 克隆你想要收集数据的仓库
git clone https://github.com/owner/repo.git /path/to/local/repo
```

#### 步骤 3: 运行收集脚本

```bash
python github_pr_collector.py \
    --owner <repository_owner> \
    --repo <repository_name> \
    --token <your_github_token> \
    --repo-path /path/to/local/repo \
    --output-dir ./training_data \
    --max-prs 50 \
    --max-changes 500
```

**示例**：

```bash
# 从 pandas 仓库收集数据
python github_pr_collector.py \
    --owner pandas-dev \
    --repo pandas \
    --token ghp_xxxxxxxxxxxx \
    --repo-path /home/user/pandas \
    --output-dir ./pandas_training_data \
    --max-prs 100
```

### 3. 自定义数据构建

```python
from pr_data_builder import PRDataBuilder

# 初始化
builder = PRDataBuilder(output_dir="./my_data")

# 构建训练实例
instance = builder.build_training_instance(
    pr_id="custom-001",
    pr_title="Your PR title",
    pr_description="Your PR description",
    diff_text=your_diff_text,
    repo_path="/path/to/repo",
    issue_content="Optional issue content",
    labels=["bug", "feature"],
)

# 保存
builder.save_instance(instance, format='training')
```

## 常见使用场景

### 场景 1: 收集特定类型的 PR

```python
# 只收集 bug 修复
def filter_bug_fixes(prs):
    return [pr for pr in prs if 'bug' in pr.get('labels', [])]

# 只收集小型 PR（< 100 行变更）
def filter_small_prs(prs):
    return [pr for pr in prs 
            if pr['metadata']['additions'] + pr['metadata']['deletions'] < 100]
```

### 场景 2: 多仓库数据收集

```python
repos = [
    ('owner1', 'repo1'),
    ('owner2', 'repo2'),
    ('owner3', 'repo3'),
]

for owner, repo in repos:
    print(f"Processing {owner}/{repo}...")
    # 运行收集脚本
    # ...
```

### 场景 3: 增量更新

```python
# 只收集最近的 PR
import datetime

def get_recent_prs(collector, owner, repo, days=7):
    """获取最近 N 天的 PR"""
    cutoff_date = datetime.datetime.now() - datetime.timedelta(days=days)
    prs = collector.get_merged_prs(owner, repo)
    
    recent = []
    for pr in prs:
        merged_at = datetime.datetime.fromisoformat(
            pr['merged_at'].replace('Z', '+00:00')
        )
        if merged_at > cutoff_date:
            recent.append(pr)
    
    return recent
```

## 输出文件说明

每个 PR 会生成两个文件：

### 1. Standard Format（标准格式）
`{pr_id}_standard.json`

包含完整的结构化数据：
- 问题描述
- 代码上下文
- 代码编辑
- 元数据

用途：数据分析、调试、二次处理

### 2. Training Format（训练格式）
`{pr_id}_training.json`

包含模型训练所需的格式：
- instruction: 任务描述
- input: 代码上下文
- output: 期望的代码变更

用途：直接用于模型训练

## 性能优化建议

### 1. 并行处理

```python
from concurrent.futures import ThreadPoolExecutor

def parallel_collect(pr_numbers, max_workers=4):
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(collector.collect_pr_data, owner, repo, pr_num)
            for pr_num in pr_numbers
        ]
        results = [f.result() for f in futures]
    return results
```

### 2. 缓存机制

```python
import pickle
import os

def cache_pr_data(pr_id, data):
    cache_dir = '.cache'
    os.makedirs(cache_dir, exist_ok=True)
    with open(f'{cache_dir}/{pr_id}.pkl', 'wb') as f:
        pickle.dump(data, f)

def load_cached_pr_data(pr_id):
    cache_file = f'.cache/{pr_id}.pkl'
    if os.path.exists(cache_file):
        with open(cache_file, 'rb') as f:
            return pickle.load(f)
    return None
```

### 3. 批量处理

```bash
# 使用 shell 脚本批量处理多个仓库
#!/bin/bash

repos=(
    "owner1/repo1"
    "owner2/repo2"
    "owner3/repo3"
)

for repo in "${repos[@]}"; do
    IFS='/' read -r owner name <<< "$repo"
    echo "Processing $owner/$name..."
    
    python github_pr_collector.py \
        --owner "$owner" \
        --repo "$name" \
        --token "$GITHUB_TOKEN" \
        --repo-path "/repos/$name" \
        --output-dir "./data/$name"
done
```

## 故障排除

### 问题 1: GitHub API 速率限制

**错误**: `API rate limit exceeded`

**解决方案**:
```python
# 添加延迟
import time
time.sleep(2)  # 每次请求后等待 2 秒

# 或使用 authenticated requests（更高的速率限制）
# 确保使用了 GitHub token
```

### 问题 2: 仓库太大

**错误**: `Memory error when processing large repository`

**解决方案**:
```python
# 限制上下文文件数量
context = builder.reconstruct_context(
    repo_path, 
    changed_files,
    max_relevant_files=5  # 只包含 5 个最相关的文件
)
```

### 问题 3: Diff 解析失败

**错误**: `Failed to parse diff`

**解决方案**:
```python
# 添加错误处理
try:
    edits = builder.parse_diff(diff_text)
except Exception as e:
    print(f"Failed to parse diff: {e}")
    # 跳过或使用备用方法
```

## 下一步

1. **数据质量检查**: 检查生成的训练数据质量
2. **数据增强**: 添加数据增强策略
3. **模型训练**: 使用生成的数据训练代码生成模型
4. **评估**: 在测试集上评估模型性能

## 相关资源

- [GitHub API 文档](https://docs.github.com/en/rest)
- [Git Diff 格式说明](https://git-scm.com/docs/git-diff)
- [代码生成模型训练最佳实践](https://example.com)
