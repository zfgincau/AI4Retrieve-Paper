"""
BioData Agent Demo - 基因查询技能
调用NCBI Entrez API查询基因信息
"""

import requests
import xml.etree.ElementTree as ET
from typing import Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import NCBI_BASE_URL, NCBI_EMAIL


class GeneQuerySkill:
    """基因信息查询技能"""
    
    def __init__(self):
        self.base_url = NCBI_BASE_URL
        self.email = NCBI_EMAIL
    
    def search_gene(self, gene_name: str, organism: str = "human") -> dict:
        """
        搜索基因ID
        
        Args:
            gene_name: 基因名称（如BRCA1）
            organism: 物种，默认human
            
        Returns:
            搜索结果
        """
        try:
            # 构建搜索URL
            search_url = f"{self.base_url}/esearch.fcgi"
            params = {
                "db": "gene",
                "term": f"{gene_name}[Gene Name] AND {organism}[Organism]",
                "retmode": "json",
                "retmax": 5,
                "email": self.email
            }
            
            response = requests.get(search_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            id_list = data.get("esearchresult", {}).get("idlist", [])
            
            if not id_list:
                return {"success": False, "error": f"未找到基因: {gene_name}"}
            
            # 获取第一个基因的详细信息
            gene_id = id_list[0]
            return self.get_gene_info(gene_id)
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_gene_info(self, gene_id: str) -> dict:
        """
        获取基因详细信息
        
        Args:
            gene_id: NCBI Gene ID
            
        Returns:
            基因信息字典
        """
        try:
            # 获取基因摘要
            summary_url = f"{self.base_url}/esummary.fcgi"
            params = {
                "db": "gene",
                "id": gene_id,
                "retmode": "json",
                "email": self.email
            }
            
            response = requests.get(summary_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            result = data.get("result", {})
            gene_data = result.get(gene_id, {})
            
            if not gene_data:
                return {"success": False, "error": "无法获取基因信息"}
            
            # 提取关键信息
            info = {
                "success": True,
                "gene_id": gene_id,
                "symbol": gene_data.get("name", ""),
                "name": gene_data.get("description", ""),
                "organism": gene_data.get("organism", {}).get("scientificname", ""),
                "chromosome": gene_data.get("chromosome", ""),
                "location": gene_data.get("maplocation", ""),
                "summary": gene_data.get("summary", ""),
                "aliases": gene_data.get("otheraliases", ""),
                "gene_type": gene_data.get("genetypename", "")
            }
            
            return info
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def execute(self, params: dict) -> dict:
        """
        执行技能
        
        Args:
            params: 包含gene_name或query的参数
            
        Returns:
            执行结果
        """
        gene_name = params.get("gene_name") or params.get("query", "")
        
        # 如果是复杂查询，尝试提取基因名
        if " " in gene_name:
            # 尝试提取常见基因名模式
            import re
            gene_patterns = re.findall(r'\b([A-Z][A-Z0-9]{1,10})\b', gene_name)
            if gene_patterns:
                gene_name = gene_patterns[0]
        
        if not gene_name:
            return {"success": False, "error": "未提供基因名称"}
        
        return self.search_gene(gene_name)


if __name__ == "__main__":
    # 测试
    skill = GeneQuerySkill()
    result = skill.execute({"gene_name": "BRCA1"})
    
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))
