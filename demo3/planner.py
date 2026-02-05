"""
BioData Agent Demo - Planner 模块
负责解析用户意图，生成目标树
"""

import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, PLANNER_SYSTEM_PROMPT


class Planner:
    """规划器：理解用户意图，分解为目标树"""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL
        )
    
    def analyze(self, user_request: str) -> dict:
        """
        分析用户请求，返回目标树
        
        Args:
            user_request: 用户的自然语言请求
            
        Returns:
            目标树字典，包含understanding和goals
        """
        try:
            response = self.client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                    {"role": "user", "content": user_request}
                ],
                temperature=0.3,
                stream=False
            )
            
            result_text = response.choices[0].message.content
            
            # 尝试解析JSON
            # 移除可能的markdown代码块标记
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0]
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0]
            
            result = json.loads(result_text.strip())
            return result
            
        except json.JSONDecodeError as e:
            # 如果JSON解析失败，返回默认结构
            return {
                "understanding": f"分析请求: {user_request}",
                "goals": [
                    {"id": "G1", "name": "信息查询", "type": "gene_query", "params": {"query": user_request}},
                    {"id": "G2", "name": "文献搜索", "type": "literature_search", "params": {"query": user_request}}
                ],
                "error": f"JSON解析错误: {str(e)}"
            }
        except Exception as e:
            return {
                "understanding": "请求解析失败",
                "goals": [],
                "error": str(e)
            }


class Orchestrator:
    """编排器：将目标转换为任务队列"""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL
        )
    
    def plan(self, goals: list) -> list:
        """
        根据目标生成任务队列
        
        Args:
            goals: 目标列表
            
        Returns:
            任务队列
        """
        tasks = []
        
        for i, goal in enumerate(goals):
            goal_type = goal.get("type", "unknown")
            params = goal.get("params", {})
            
            if goal_type == "gene_query":
                tasks.append({
                    "task_id": f"T{i+1}",
                    "skill": "gene_query",
                    "name": f"查询基因信息",
                    "params": params,
                    "status": "pending"
                })
            elif goal_type == "literature_search":
                tasks.append({
                    "task_id": f"T{i+1}",
                    "skill": "literature_search",
                    "name": f"搜索相关文献",
                    "params": params,
                    "status": "pending"
                })
            elif goal_type == "pathway_analysis":
                tasks.append({
                    "task_id": f"T{i+1}",
                    "skill": "pathway_analysis",
                    "name": f"通路分析",
                    "params": params,
                    "status": "pending"
                })
            elif goal_type == "disease_association":
                tasks.append({
                    "task_id": f"T{i+1}",
                    "skill": "disease_association",
                    "name": f"疾病关联分析",
                    "params": params,
                    "status": "pending"
                })
            elif goal_type == "insight_generation":
                tasks.append({
                    "task_id": f"T{i+1}",
                    "skill": "insight_generation",
                    "name": f"生成研究建议",
                    "params": params,
                    "status": "pending",
                    "depends_on": [f"T{j+1}" for j in range(i)]  # 依赖之前所有任务
                })
            else:
                tasks.append({
                    "task_id": f"T{i+1}",
                    "skill": "general",
                    "name": goal.get("name", "未知任务"),
                    "params": params,
                    "status": "pending"
                })
        
        # 如果没有insight任务，自动添加一个
        has_insight = any(t["skill"] == "insight_generation" for t in tasks)
        if not has_insight and len(tasks) > 0:
            tasks.append({
                "task_id": f"T{len(tasks)+1}",
                "skill": "insight_generation",
                "name": "生成研究建议",
                "params": {},
                "status": "pending",
                "depends_on": [t["task_id"] for t in tasks]
            })
        
        return tasks


if __name__ == "__main__":
    # 测试
    planner = Planner()
    result = planner.analyze("帮我分析BRCA1基因在乳腺癌中的作用")
    print("Planner结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    orchestrator = Orchestrator()
    tasks = orchestrator.plan(result.get("goals", []))
    print("\nOrchestrator结果:")
    print(json.dumps(tasks, ensure_ascii=False, indent=2))
