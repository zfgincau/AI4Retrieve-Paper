"""
BioData Agent Demo - 洞察生成技能
调用LLM生成研究建议
"""

import json
from openai import OpenAI
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, INSIGHT_SYSTEM_PROMPT


class InsightGeneratorSkill:
    """洞察生成技能：根据收集的数据生成研究建议"""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL
        )
    
    def generate(self, context: dict) -> dict:
        """
        根据上下文生成研究洞察
        
        Args:
            context: 包含基因信息、文献等的上下文
            
        Returns:
            洞察结果
        """
        try:
            # 构建输入提示
            input_text = self._build_prompt(context)
            
            response = self.client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": INSIGHT_SYSTEM_PROMPT},
                    {"role": "user", "content": input_text}
                ],
                temperature=0.7,
                max_tokens=3000,  # 增加到3000，避免截断
                stream=False
            )
            
            insight = response.choices[0].message.content
            
            return {
                "success": True,
                "insight": insight
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _build_prompt(self, context: dict) -> str:
        """构建LLM输入提示"""
        parts = []
        
        # 添加基因信息
        gene_info = context.get("gene_info", {})
        if gene_info and gene_info.get("success"):
            parts.append(f"""【基因信息】（来自NCBI Gene数据库）
- 基因符号: {gene_info.get('symbol', 'N/A')}
- 全名: {gene_info.get('name', 'N/A')}
- 染色体位置: {gene_info.get('chromosome', 'N/A')} ({gene_info.get('location', 'N/A')})
- 基因类型: {gene_info.get('gene_type', 'N/A')}
- Gene ID: {gene_info.get('gene_id', 'N/A')}
- 功能描述: {gene_info.get('summary', 'N/A')[:600]}
""")
        
        # 添加通路信息
        pathways = context.get("pathways", {})
        if pathways and pathways.get("success"):
            pathway_list = pathways.get("pathways", [])
            if pathway_list:
                pathway_text = "\n".join([
                    f"  {i+1}. {p.get('name', 'N/A')} ({p.get('id', '')})"
                    for i, p in enumerate(pathway_list[:8])
                ])
                parts.append(f"""【生物学通路】（来自KEGG数据库，共{pathways.get('pathway_count', 0)}条）
{pathway_text}
""")
        
        # 添加疾病关联
        diseases = context.get("diseases", {})
        if diseases and diseases.get("success"):
            disease_list = diseases.get("associations", [])
            if disease_list:
                disease_text = "\n".join([
                    f"  - {d.get('disease_category', 'N/A')}: {d.get('evidence_count', 0)}篇文献支持 (置信度: {d.get('confidence', 'unknown')})"
                    for d in disease_list[:5]
                ])
                parts.append(f"""【疾病关联】（来自文献数据库分析）
{disease_text}
""")
        
        # 添加文献信息 - 增加详细摘要
        literature = context.get("literature", {})
        if literature and literature.get("success"):
            papers = literature.get("papers", [])[:5]
            if papers:
                # 生成文献综述
                paper_list = "\n".join([
                    f"{i+1}. **{p.get('title', 'N/A')}**\n   作者: {p.get('authors', 'N/A')}\n   期刊: {p.get('journal', 'N/A')} ({p.get('pubdate', 'N/A')})"
                    for i, p in enumerate(papers)
                ])
                
                parts.append(f"""【相关文献】（来自PubMed，共检索到{literature.get('total_count', 0)}篇）

TOP5最相关文献：
{paper_list}

**文献综述要点**：
基于这{len(papers)}篇高相关文献（从{literature.get('total_count', 0)}篇中筛选），当前研究热点集中在：
1. 分子机制与功能研究
2. 临床应用与治疗策略
3. 疾病关联与风险评估

请在生成洞察时，**必须引用这些文献的具体发现**，并说明如何支持你的研究建议。
""")
        
        # 添加用户原始请求
        user_request = context.get("user_request", "")
        if user_request:
            parts.append(f"【用户需求】\n{user_request}")
        
        if not parts:
            return "请根据生物医学数据分析的一般原则，提供研究建议。"
        
        prompt = "\n\n".join(parts) + "\n\n"
        prompt += """请基于以上所有信息，生成详细的研究洞察和建议。**严格要求**：

## 1. 关键发现总结（3-5点）
- 综合基因功能、通路、疾病关联和文献信息
- **每个发现必须标注数据来源**，如：（来自NCBI Gene）、（来自TOP5文献）

## 2. 文献综述与研究现状（重点）
- **必须详细综述TOP5文献的核心发现**
- 分析当前研究的共同点和争议点
- 指出研究空白和未解决的问题
- 格式：每篇文献至少用1-2句话总结其核心贡献

## 3. 研究方向建议（2-3个）
- 基于文献综述和数据分析提出
- **每个方向必须明确引用支持的文献和数据**
- 说明为什么这个方向有价值（引用证据）

## 4. 实验设计思路
- 针对最重要的研究方向
- 提供具体可操作的实验步骤
- 说明预期结果和可能的挑战

## 5. 参考文献引用列表
- 列出所有被引用的TOP5文献
- 格式：[1] 作者, 标题, 期刊, 年份

用中文回答，要专业、具体、可操作。**重点强调文献综述部分，这是最重要的！**"""
        
        return prompt
    
    def execute(self, params: dict) -> dict:
        """
        执行技能
        
        Args:
            params: 上下文参数
            
        Returns:
            执行结果
        """
        return self.generate(params)


if __name__ == "__main__":
    # 测试
    skill = InsightGeneratorSkill()
    
    test_context = {
        "user_request": "分析BRCA1基因在乳腺癌中的作用",
        "gene_info": {
            "success": True,
            "symbol": "BRCA1",
            "name": "BRCA1 DNA repair associated",
            "chromosome": "17",
            "location": "17q21.31",
            "gene_type": "protein-coding",
            "summary": "This gene encodes a nuclear phosphoprotein that plays a role in maintaining genomic stability..."
        },
        "literature": {
            "success": True,
            "total_count": 15000,
            "papers": [
                {"title": "BRCA1 and BRCA2 mutations in breast cancer", "pubdate": "2024"},
                {"title": "Role of BRCA1 in DNA repair", "pubdate": "2023"}
            ]
        }
    }
    
    result = skill.execute(test_context)
    print(json.dumps(result, ensure_ascii=False, indent=2))
