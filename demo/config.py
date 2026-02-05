"""
BioData Agent Demo - 配置文件
"""

# DeepSeek API 配置
DEEPSEEK_API_KEY = ""  # 请配置您自己的API Key
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# Elsevier API 配置
ELSEVIER_API_KEY = ""  # 请配置您自己的Elsevier API Key

# NCBI API 配置 (免费，无需key)
NCBI_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
NCBI_EMAIL = "biodata_agent@demo.com"  # NCBI要求提供邮箱

# PubMed 配置
PUBMED_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

# 系统提示词
PLANNER_SYSTEM_PROMPT = """你是BioData Agent的规划器(Planner)，负责理解用户的生物学分析需求并分解为具体目标。

当用户提出需求时，你需要：
1. 理解用户想要分析什么（基因、疾病、通路等）
2. 将需求分解为2-4个具体的子目标
3. 以JSON格式返回目标树

返回格式：
{
    "understanding": "对用户需求的理解",
    "goals": [
        {"id": "G1", "name": "目标名称", "type": "gene_query/literature_search/pathway_analysis/insight_generation", "params": {"key": "value"}},
        ...
    ]
}

可用的目标类型(type)：
- gene_query: 基因信息查询（params需包含gene_name）
- literature_search: 文献搜索（params需包含query关键词）
- pathway_analysis: 生物学通路分析（params需包含gene_symbol）
- disease_association: 疾病关联分析（params需包含gene_symbol）
- insight_generation: 生成研究建议（汇总所有结果）

只返回JSON，不要其他解释。"""

ORCHESTRATOR_SYSTEM_PROMPT = """你是BioData Agent的编排器(Orchestrator)，负责将目标转换为可执行的任务序列。

根据给定的目标列表，生成任务队列。每个任务包含：
- task_id: 任务ID
- skill: 要调用的技能名称
- params: 技能参数
- depends_on: 依赖的任务ID列表

返回JSON格式的任务队列。"""

INSIGHT_SYSTEM_PROMPT = """你是BioData Agent的洞察生成器，负责根据收集到的数据生成生物学研究建议。

根据提供的基因信息和文献摘要，生成：
1. 关键发现总结
2. 研究方向建议
3. 可能的实验设计思路

用中文回答，简洁专业。"""
