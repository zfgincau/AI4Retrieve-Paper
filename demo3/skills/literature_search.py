"""
BioData Agent Demo - 文献搜索技能
调用PubMed API搜索文献
"""

import requests
from typing import List, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import PUBMED_BASE_URL, NCBI_EMAIL


class LiteratureSearchSkill:
    """文献搜索技能"""
    
    def __init__(self):
        self.base_url = PUBMED_BASE_URL
        self.email = NCBI_EMAIL
    
    def search(self, query: str, max_results: int = 10) -> dict:
        """
        搜索PubMed文献
        
        Args:
            query: 搜索关键词
            max_results: 最大返回结果数
            
        Returns:
            搜索结果
        """
        try:
            # 第一步：搜索获取PMID列表
            search_url = f"{self.base_url}/esearch.fcgi"
            search_params = {
                "db": "pubmed",
                "term": query,
                "retmode": "json",
                "retmax": max_results,
                "sort": "relevance",
                "email": self.email
            }
            
            response = requests.get(search_url, params=search_params, timeout=10)
            response.raise_for_status()
            
            search_data = response.json()
            pmid_list = search_data.get("esearchresult", {}).get("idlist", [])
            total_count = int(search_data.get("esearchresult", {}).get("count", 0))
            
            if not pmid_list:
                return {
                    "success": True,
                    "query": query,
                    "total_count": 0,
                    "papers": [],
                    "message": "未找到相关文献"
                }
            
            # 第二步：获取文献详情
            papers = self.fetch_details(pmid_list)
            
            return {
                "success": True,
                "query": query,
                "total_count": total_count,
                "returned_count": len(papers),
                "papers": papers
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def fetch_details(self, pmid_list: List[str]) -> List[dict]:
        """
        获取文献详细信息
        
        Args:
            pmid_list: PMID列表
            
        Returns:
            文献信息列表
        """
        try:
            # 使用esummary获取摘要信息
            summary_url = f"{self.base_url}/esummary.fcgi"
            params = {
                "db": "pubmed",
                "id": ",".join(pmid_list),
                "retmode": "json",
                "email": self.email
            }
            
            response = requests.get(summary_url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            result = data.get("result", {})
            
            papers = []
            for pmid in pmid_list:
                paper_data = result.get(pmid, {})
                if paper_data and isinstance(paper_data, dict):
                    # 提取作者
                    authors = paper_data.get("authors", [])
                    author_names = ", ".join([a.get("name", "") for a in authors[:3]])
                    if len(authors) > 3:
                        author_names += " et al."
                    
                    papers.append({
                        "pmid": pmid,
                        "title": paper_data.get("title", ""),
                        "authors": author_names,
                        "journal": paper_data.get("fulljournalname", "") or paper_data.get("source", ""),
                        "pubdate": paper_data.get("pubdate", ""),
                        "doi": paper_data.get("elocationid", ""),
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                    })
            
            return papers
            
        except Exception as e:
            print(f"获取文献详情失败: {e}")
            return []
    
    def execute(self, params: dict) -> dict:
        """
        执行技能
        
        Args:
            params: 包含query的参数
            
        Returns:
            执行结果
        """
        query = params.get("query", "")
        max_results = params.get("max_results", 10)
        
        if not query:
            return {"success": False, "error": "未提供搜索关键词"}
        
        return self.search(query, max_results)


if __name__ == "__main__":
    # 测试
    skill = LiteratureSearchSkill()
    result = skill.execute({"query": "BRCA1 breast cancer"})
    
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))
