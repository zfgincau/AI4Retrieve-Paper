"""
BioData Agent Demo - 通路分析技能
查询基因相关的生物学通路
"""

import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import NCBI_EMAIL


class PathwayAnalysisSkill:
    """通路分析技能：查询基因所属的生物学通路"""
    
    def __init__(self):
        self.kegg_base = "https://rest.kegg.jp"
    
    def search_pathways(self, gene_symbol: str) -> dict:
        """
        查询基因相关通路
        
        Args:
            gene_symbol: 基因符号
            
        Returns:
            通路信息
        """
        try:
            # 1. 先搜索基因
            search_url = f"{self.kegg_base}/find/genes/{gene_symbol}"
            response = requests.get(search_url, timeout=10)
            
            if response.status_code != 200 or not response.text.strip():
                return {
                    "success": False,
                    "message": f"未找到基因 {gene_symbol} 的KEGG信息"
                }
            
            # 解析基因ID
            lines = response.text.strip().split('\n')
            if not lines:
                return {"success": False, "message": "无法解析基因ID"}
            
            # 取第一个人类基因ID
            gene_id = None
            for line in lines:
                if '\t' in line:
                    parts = line.split('\t')
                    gid = parts[0].strip()
                    if gid.startswith('hsa:'):
                        gene_id = gid
                        break
            
            if not gene_id:
                # 如果没有找到hsa的，取第一个
                gene_id = lines[0].split('\t')[0].strip()
            
            # 2. 查询该基因参与的通路
            pathway_url = f"{self.kegg_base}/link/pathway/{gene_id}"
            pathway_response = requests.get(pathway_url, timeout=10)
            
            if pathway_response.status_code != 200 or not pathway_response.text.strip():
                return {
                    "success": True,
                    "gene_id": gene_id,
                    "pathways": [],
                    "message": "该基因未找到相关通路信息"
                }
            
            # 解析通路
            pathway_lines = pathway_response.text.strip().split('\n')
            pathway_ids = [line.split('\t')[1].strip() for line in pathway_lines if '\t' in line]
            
            # 3. 获取通路详细信息
            pathways = []
            for pid in pathway_ids[:10]:  # 最多取10个通路
                try:
                    info_url = f"{self.kegg_base}/get/{pid}"
                    info_response = requests.get(info_url, timeout=5)
                    
                    if info_response.status_code == 200:
                        info_text = info_response.text
                        # 简单解析NAME行
                        name = "Unknown pathway"
                        for line in info_text.split('\n'):
                            if line.startswith('NAME'):
                                name = line.replace('NAME', '').strip()
                                break
                        
                        # 修复链接：去掉map前缀
                        pathway_id = pid.replace('map', 'hsa') if pid.startswith('map') else pid
                        pathways.append({
                            "id": pid,
                            "name": name,
                            "url": f"https://www.kegg.jp/entry/{pathway_id}"
                        })
                except:
                    continue
            
            return {
                "success": True,
                "gene_id": gene_id,
                "gene_symbol": gene_symbol,
                "pathway_count": len(pathways),
                "pathways": pathways
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def execute(self, params: dict) -> dict:
        """执行技能"""
        gene_symbol = params.get("gene_symbol") or params.get("gene_name") or params.get("query", "")
        
        # 提取基因名
        if " " in gene_symbol:
            import re
            gene_patterns = re.findall(r'\b([A-Z][A-Z0-9]{1,10})\b', gene_symbol)
            if gene_patterns:
                gene_symbol = gene_patterns[0]
        
        if not gene_symbol:
            return {"success": False, "error": "未提供基因名称"}
        
        return self.search_pathways(gene_symbol)


if __name__ == "__main__":
    skill = PathwayAnalysisSkill()
    result = skill.execute({"gene_symbol": "BRCA1"})
    
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))
