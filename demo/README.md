# 🧬 BioData Agent Demo

智能生物数据分析平台演示版

## 功能特点

- **🎯 意图理解**: 使用DeepSeek AI解析用户自然语言请求
- **📋 任务规划**: 自动分解分析任务
- **🧬 基因查询**: 调用NCBI数据库查询基因信息
- **📚 文献搜索**: 搜索PubMed相关文献
- **💡 洞察生成**: AI生成研究建议

## 快速开始

### 1. 安装依赖

```bash
cd demo
pip install -r requirements.txt
```

### 2. 运行应用

```bash
streamlit run app.py
```

### 3. 打开浏览器

访问 http://localhost:8501

## 项目结构

```
demo/
├── app.py                 # Streamlit 主程序
├── config.py              # 配置文件（API密钥）
├── planner.py             # Planner & Orchestrator
├── executor.py            # Executor & Validator
├── skills/
│   ├── __init__.py
│   ├── gene_query.py      # 基因查询技能
│   ├── literature_search.py # 文献搜索技能
│   └── insight_generator.py # 洞察生成技能
├── requirements.txt       # 依赖列表
└── README.md              # 说明文档
```

## 使用示例

1. 输入分析需求，如：
   - "帮我分析BRCA1基因在乳腺癌中的作用"
   - "分析TP53基因与癌症的关系"
   - "查找EGFR作为肺癌治疗靶点的研究进展"

2. 系统会自动：
   - 解析您的需求（Planner）
   - 生成任务队列（Orchestrator）
   - 执行各项任务（Executor）
   - 返回分析结果和建议

## 架构对应

| Demo组件 | 完整架构 | 说明 |
|---------|---------|------|
| Planner | Planner | 意图理解，生成Goal Tree |
| Orchestrator | Orchestrator | 任务编排，生成Task Queue |
| Executor | Executor | 任务执行 |
| gene_query | ToolHub | 调用NCBI API |
| literature_search | LitHub | 调用PubMed API |
| insight_generator | KnowHub + LLM | 生成研究建议 |

## 注意事项

- Demo使用的是DeepSeek API，请确保网络通畅
- NCBI API有频率限制，请勿频繁请求
- 这是演示版本，部分功能已简化
