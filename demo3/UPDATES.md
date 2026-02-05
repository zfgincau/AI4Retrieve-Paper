# BioData Agent Demo 更新日志

## 2026-02-05 重大更新

### 新增功能

#### 1. 智能文献检索系统
- **AI生成检索词**: 用户输入研究主题后，AI自动生成8-12个宽泛的检索词
- **用户补充检索词**: 允许用户手动添加额外的检索词
- **多数据源支持**: 
  - Semantic Scholar
  - PubMed
  - arXiv
  - bioRxiv/medRxiv
  - Scopus

#### 2. AI评分系统
- 对检索到的每篇文献进行AI评分（1-10分）
- 评分维度：主题相关度、文章质量、实用性
- 默认筛选7分及以上的文献
- 自动生成评分理由

#### 3. 文献摘要压缩
- 为每篇通过筛选的文献生成一句话总结
- 自动生成研究上下文（综合评分最高的N篇文献）
- 支持基于上下文执行后续任务

#### 4. API配置管理
- 支持用户自定义DeepSeek API配置
- 可选模型：deepseek-chat（默认）或 deepseek-reasoner
- API连接测试功能
- 配置持久化保存

#### 5. 检索配置选项
- **最大检索返回数量**: 20-500，默认100
- **最低AI评分**: 5.0-9.0，默认7.0
- **只显示正式发表的文章**: 默认开启，排除预印本
- **用于生成上下文的文献数量**: 5-20，默认10
- **数据源选择**: 可单独启用/禁用各数据源

### 技术实现

#### 新增文件
- `data_models.py`: 数据模型定义（Paper, SearchConfig, SearchProgress）
- `api_config.py`: API配置管理模块
- `literature_searcher.py`: 核心文献检索模块

#### 主要类
- `SearchTermGenerator`: AI检索词生成器
- `MultiSourceCollector`: 多数据源收集器
- `SmartDeduplicator`: 智能去重器
- `AIEvaluator`: AI评估器（评分和总结）
- `LiteratureCompressor`: 文献摘要压缩器
- `LiteratureSearcher`: 文献检索主类
- `APIConfig`: API配置类
- `APIConfigManager`: API配置管理器

### 使用方式

```bash
# 安装依赖
pip install -r requirements.txt

# 启动应用
streamlit run app.py
```

### API调用方式

```python
from openai import OpenAI

client = OpenAI(
    api_key="sk-e8f1100c745b458a94c72f7328c0f6e9",
    base_url="https://api.deepseek.com"
)

response = client.chat.completions.create(
    model="deepseek-chat",  # 或 "deepseek-reasoner"
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},
    ],
    stream=False
)

print(response.choices[0].message.content)
```

### 默认配置

| 配置项 | 默认值 |
|--------|--------|
| DeepSeek API Key | sk-e8f1100c745b458a94c72f7328c0f6e9 |
| DeepSeek Base URL | https://api.deepseek.com |
| 模型 | deepseek-chat |
| Elsevier API Key | 6598f07e0b295e798a4950ed695c5ec2 |
| 最大检索数量 | 100 |
| 最低AI评分 | 7.0 |
| 只显示正式发表 | 是 |

### 检索流程

1. 用户输入研究主题
2. AI自动生成检索词（用户可补充）
3. 从启用的数据源收集文献
4. 智能去重（DOI优先，标题备用）
5. 筛选正式发表的文章（可配置）
6. AI评分筛选（主题相关度、文章质量、实用性）
7. 为通过的文章生成一句话总结
8. 生成研究上下文供后续任务使用

### 界面截图说明

应用包含四个主要页面：
- **首页**: 功能介绍和快速入口
- **基因分析**: 原有的基因信息查询和分析功能
- **文献检索**: 新增的智能文献检索系统
- **API设置**: DeepSeek API配置管理
