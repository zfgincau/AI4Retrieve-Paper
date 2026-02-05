"""
BioData Agent Demo - Executor 模块
负责执行任务队列
"""

from typing import Dict, List, Callable, Any
from skills.gene_query import GeneQuerySkill
from skills.literature_search import LiteratureSearchSkill
from skills.pathway_analysis import PathwayAnalysisSkill
from skills.disease_association import DiseaseAssociationSkill
from skills.insight_generator import InsightGeneratorSkill
from context_manager import ContextManager


class Executor:
    """执行器：执行任务队列中的任务"""
    
    def __init__(self):
        # 初始化技能
        self.skills = {
            "gene_query": GeneQuerySkill(),
            "literature_search": LiteratureSearchSkill(),
            "pathway_analysis": PathwayAnalysisSkill(),
            "disease_association": DiseaseAssociationSkill(),
            "insight_generation": InsightGeneratorSkill()
        }
        
        # 使用智能上下文管理器
        self.context_manager = ContextManager()
        # 保留原context接口用于兼容性
        self.context = {}
    
    def execute_task(self, task: dict) -> dict:
        """
        执行单个任务
        
        Args:
            task: 任务定义
            
        Returns:
            任务结果
        """
        skill_name = task.get("skill")
        params = task.get("params", {})
        task_id = task.get("task_id")
        
        if skill_name not in self.skills:
            return {
                "task_id": task_id,
                "success": False,
                "error": f"未知技能: {skill_name}"
            }
        
        skill = self.skills[skill_name]
        
        try:
            # 对于insight生成，传入压缩后的上下文（解决过长问题）
            if skill_name == "insight_generation":
                compressed_ctx = self.context_manager.get_all_compressed()
                params = {**params, **compressed_ctx, "user_request": self.context.get("user_request", "")}
                
                # 添加上下文统计信息（用于调试）
                stats = self.context_manager.get_stats()
                print(f"[Context] 压缩率: {stats.get('compression_ratio')}, 摘要: {self.context_manager.generate_summary()}")
            
            result = skill.execute(params)
            
            # 存储结果到上下文
            self._store_result(skill_name, result)
            
            return {
                "task_id": task_id,
                "skill": skill_name,
                "success": result.get("success", True),
                "result": result
            }
            
        except Exception as e:
            return {
                "task_id": task_id,
                "skill": skill_name,
                "success": False,
                "error": str(e)
            }
    
    def _store_result(self, skill_name: str, result: dict):
        """存储结果到上下文（使用智能压缩）"""
        if skill_name == "gene_query":
            self.context["gene_info"] = result
            self.context_manager.store("gene_info", result)
        elif skill_name == "literature_search":
            self.context["literature"] = result
            self.context_manager.store("literature", result)
        elif skill_name == "pathway_analysis":
            self.context["pathways"] = result
            self.context_manager.store("pathways", result)
        elif skill_name == "disease_association":
            self.context["diseases"] = result
            self.context_manager.store("diseases", result)
    
    def execute_all(self, tasks: List[dict], progress_callback: Callable = None) -> List[dict]:
        """
        执行所有任务
        
        Args:
            tasks: 任务队列
            progress_callback: 进度回调函数 (task_id, status, result)
            
        Returns:
            所有任务的结果
        """
        results = []
        
        for task in tasks:
            task_id = task.get("task_id")
            
            # 回调：开始执行
            if progress_callback:
                progress_callback(task_id, "running", None)
            
            # 执行任务
            result = self.execute_task(task)
            results.append(result)
            
            # 回调：执行完成
            if progress_callback:
                status = "completed" if result.get("success") else "failed"
                progress_callback(task_id, status, result)
        
        return results
    
    def set_user_request(self, request: str):
        """设置用户原始请求"""
        self.context["user_request"] = request
    
    def get_context(self) -> dict:
        """获取当前上下文"""
        return self.context
    
    def reset(self):
        """重置执行器状态"""
        self.context = {}


class Validator:
    """验证器：验证任务执行结果"""
    
    def validate(self, task_result: dict) -> dict:
        """
        验证任务结果
        
        Args:
            task_result: 任务执行结果
            
        Returns:
            验证结果
        """
        skill = task_result.get("skill")
        result = task_result.get("result", {})
        
        issues = []
        suggestions = []
        
        # 根据不同技能进行验证
        if skill == "gene_query":
            if not result.get("success"):
                issues.append("基因查询失败")
                suggestions.append("尝试使用其他基因名称或别名")
            elif not result.get("summary"):
                issues.append("基因摘要为空")
        
        elif skill == "literature_search":
            if not result.get("success"):
                issues.append("文献搜索失败")
            elif result.get("total_count", 0) == 0:
                issues.append("未找到相关文献")
                suggestions.append("尝试使用更广泛的关键词")
            elif result.get("total_count", 0) < 5:
                issues.append("相关文献较少")
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "suggestions": suggestions
        }


if __name__ == "__main__":
    # 测试
    import json
    
    executor = Executor()
    executor.set_user_request("分析BRCA1基因在乳腺癌中的作用")
    
    tasks = [
        {"task_id": "T1", "skill": "gene_query", "params": {"gene_name": "BRCA1"}},
        {"task_id": "T2", "skill": "literature_search", "params": {"query": "BRCA1 breast cancer"}},
        {"task_id": "T3", "skill": "insight_generation", "params": {}}
    ]
    
    def progress(task_id, status, result):
        print(f"  {task_id}: {status}")
    
    print("开始执行任务...")
    results = executor.execute_all(tasks, progress)
    
    print("\n执行结果:")
    for r in results:
        print(f"  {r['task_id']}: {'✅' if r['success'] else '❌'}")
