# PR-Based Code Generation Training Data Constructor

## 📋 项目概述

这是一个完整的模块，用于从 GitHub Pull Requests 构造代码生成模型的训练数据。它实现了论文中描述的方法，将真实的软件工程任务转换为结构化的训练样本。

## 🎯 核心特性

- ✅ **自动化数据收集**: 从 GitHub API 自动收集 PR 数据
- ✅ **智能上下文重建**: 重建 PR 提交前的代码状态和相关文件
- ✅ **多格式输出**: 支持标准格式和训练格式
- ✅ **质量过滤**: 自动过滤低质量的 PR
- ✅ **批量处理**: 支持批量处理多个 PR 和仓库
- ✅ **可扩展**: 易于定制和扩展

## 📁 文件结构

```
data_construction/
├── README.md                    # 详细文档
├── QUICKSTART.md               # 快速开始指南
├── requirements.txt            # 依赖列表
├── pr_data_builder.py          # 核心数据构建模块
├── github_pr_collector.py      # GitHub API 集成
└── example_usage.py            # 使用示例
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行示例

```bash
python example_usage.py
```

### 3. 从 GitHub 收集数据

```bash
python github_pr_collector.py \
    --owner <owner> \
    --repo <repo> \
    --token <github_token> \
    --repo-path /path/to/repo \
    --output-dir ./training_data
```

## 📊 数据格式

### 输入（PR 信息）
```python
{
    'id': 'PR-12345',
    'title': 'Fix memory leak',
    'description': '...',
    'diff': 'git diff output',
    'issue_content': '...',
    'labels': ['bug']
}
```

### 输出（训练格式）
```python
{
    'instruction': '# Task: Fix memory leak\n...',
    'input': '# Repository Context\n...',
    'output': '# Code Changes\n...'
}
```

## 🔧 核心组件

### 1. PRDataBuilder
核心数据构建类，负责：
- 提取问题描述
- 解析代码变更
- 重建代码上下文
- 生成训练实例

### 2. GitHubPRCollector
GitHub API 集成类，负责：
- 获取 PR 列表
- 收集 PR 详细信息
- 获取 diff 和关联 issue
- 处理 API 速率限制

### 3. TrainingInstance
训练实例数据类，包含：
- 问题描述（ProblemDescription）
- 代码上下文（RepositoryContext）
- 代码编辑（CodeEdit）
- 元数据（metadata）

## 💡 使用示例

### 基本使用

```python
from pr_data_builder import PRDataBuilder

builder = PRDataBuilder(output_dir="./data")

instance = builder.build_training_instance(
    pr_id="PR-001",
    pr_title="Fix bug in parser",
    pr_description="...",
    diff_text=diff,
    repo_path="/path/to/repo"
)

builder.save_instance(instance, format='training')
```

### 批量处理

```python
pr_list = [...]  # List of PR data
builder.batch_process(pr_list, repo_path="/path/to/repo")
```

### 与 GitHub API 集成

```python
from github_pr_collector import GitHubPRCollector

collector = GitHubPRCollector(github_token)
prs = collector.get_merged_prs('owner', 'repo')

for pr in prs:
    pr_data = collector.collect_pr_data('owner', 'repo', pr['number'])
    # 构建训练实例...
```

## 📈 数据构造流程

```
1. 获取 PR 信息
   ├── PR 标题和描述
   ├── 关联的 Issue
   └── 标签和元数据
   
2. 提取代码变更
   ├── 解析 git diff
   ├── 识别变更类型
   └── 提取新旧代码
   
3. 重建代码上下文
   ├── 回退到 PR 前状态
   ├── 查找相关文件
   ├── 提取依赖关系
   └── 包含 README 等
   
4. 生成训练实例
   ├── 构造问题描述
   ├── 组织代码上下文
   ├── 格式化代码变更
   └── 保存为训练格式
```

## 🎓 设计理念

基于研究论文的方法：

1. **真实任务**: 使用真实的 GitHub PR，确保任务的真实性
2. **完整上下文**: 提供仓库级别的代码上下文
3. **精确编辑**: 基于自然语言描述的精确代码变更
4. **问题定位**: 鼓励模型学习定位和修复问题

## 🔍 质量控制

自动过滤标准：
- ✅ PR 必须已合并
- ✅ 代码变更不能太大（< 500 行）
- ✅ 必须有清晰的问题描述
- ✅ 必须包含源代码变更（非仅文档）

## 🛠️ 当前功能

### 1. 基础文件检索
- 自动包含所有直接修改的文件
- 查找对应的测试文件（如 `file.py` -> `file_test.py`）
- 包含 README 和依赖配置文件

### 2. 质量过滤
- 过滤未合并的 PR
- 过滤过大的 PR（默认 > 500 行）
- 过滤缺少描述的 PR
- 过滤仅修改文档的 PR

### 3. 多格式输出
- 标准格式：完整的结构化数据
- 训练格式：instruction-input-output 格式

## 🚧 未来计划

以下功能正在规划中，尚未实现：

### 1. 智能文件检索（计划中）
- 基于 AST 分析查找相关文件
- 分析 import/require 依赖关系
- 识别函数调用链

### 2. 数据增强（计划中）
- 代码混淆和去混淆
- 变量重命名
- 代码风格转换

### 3. 增强的多语言支持（计划中）
- 针对不同语言的专门解析器
- 语言特定的上下文提取
- 跨语言的依赖分析

### 4. 并行处理（计划中）
- 多线程并行处理 PR
- 异步 API 调用
- 批量数据处理优化

## 📝 配置选项

```python
builder = PRDataBuilder(
    output_dir="./data",           # 输出目录
)

builder.reconstruct_context(
    repo_path="/path/to/repo",
    changed_files=[...],
    max_relevant_files=10          # 最大相关文件数
)
```

## 🐛 故障排除

### GitHub API 速率限制
- 使用 authenticated requests
- 添加请求延迟
- 使用缓存机制

### 内存占用过大
- 限制上下文文件数量
- 过滤大型 PR
- 使用流式处理

### Diff 解析失败
- 添加错误处理
- 验证 diff 格式
- 使用备用解析方法

## 📚 文档

- [README.md](README.md) - 完整文档
- [QUICKSTART.md](QUICKSTART.md) - 快速开始
- [example_usage.py](example_usage.py) - 代码示例

## 🤝 贡献

欢迎贡献！可以：
- 添加新的数据源（GitLab, Bitbucket 等）
- 改进代码解析逻辑
- 添加更多语言支持
- 优化性能

## 📄 许可证

Apache License 2.0

## 🔗 相关资源

- [GitHub API 文档](https://docs.github.com/en/rest)
- [Git Diff 格式](https://git-scm.com/docs/git-diff)
- 代码生成模型研究论文

## 📧 联系方式

如有问题或建议，请提交 Issue。

---

**注意**: 使用 GitHub API 时请遵守 GitHub 的使用条款和速率限制。
