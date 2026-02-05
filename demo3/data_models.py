"""
BioData Agent Demo - 数据模型定义
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime


@dataclass
class Paper:
    """文献数据结构"""
    title: str
    authors: List[str]
    abstract: str
    source: str  # 数据来源：PubMed, arXiv, Semantic Scholar等
    url: str
    doi: Optional[str] = None
    published_date: Optional[str] = None
    
    # 评分信息
    ai_score: float = 0.0
    ai_score_details: Optional[Dict] = None
    citation_count: int = 0
    quality_passed: bool = False
    
    # AI生成的内容
    ai_summary: Optional[str] = None
    relevance_reason: Optional[str] = None
    
    # 分类信息
    category: Optional[str] = None
    is_published: bool = True  # 是否为正式发表的文章（非预印本）
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "title": self.title,
            "authors": self.authors,
            "abstract": self.abstract,
            "source": self.source,
            "url": self.url,
            "doi": self.doi,
            "published_date": self.published_date,
            "ai_score": self.ai_score,
            "ai_score_details": self.ai_score_details,
            "citation_count": self.citation_count,
            "quality_passed": self.quality_passed,
            "ai_summary": self.ai_summary,
            "relevance_reason": self.relevance_reason,
            "category": self.category,
            "is_published": self.is_published
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Paper':
        """从字典创建Paper对象"""
        return cls(
            title=data.get("title", ""),
            authors=data.get("authors", []),
            abstract=data.get("abstract", ""),
            source=data.get("source", ""),
            url=data.get("url", ""),
            doi=data.get("doi"),
            published_date=data.get("published_date"),
            ai_score=data.get("ai_score", 0.0),
            ai_score_details=data.get("ai_score_details"),
            citation_count=data.get("citation_count", 0),
            quality_passed=data.get("quality_passed", False),
            ai_summary=data.get("ai_summary"),
            relevance_reason=data.get("relevance_reason"),
            category=data.get("category"),
            is_published=data.get("is_published", True)
        )


@dataclass
class SearchConfig:
    """检索配置"""
    max_results: int = 10  # 默认10篇，确保各来源都有
    min_score: float = 7.0
    enable_ai_scoring: bool = True
    
    # 数据源配置
    use_semantic_scholar: bool = True
    use_pubmed: bool = True
    use_arxiv: bool = True
    use_biorxiv: bool = True
    use_scopus: bool = False  # 默认关闭，需要用户配置Elsevier API Key
    
    # 筛选配置
    only_published: bool = True  # 只显示正式发表的文章
    top_n_for_context: int = 10  # 用于生成上下文的文章数量
    
    def get_enabled_sources(self) -> List[str]:
        """获取启用的数据源列表"""
        sources = []
        if self.use_semantic_scholar:
            sources.append("Semantic Scholar")
        if self.use_pubmed:
            sources.append("PubMed")
        if self.use_arxiv:
            sources.append("arXiv")
        if self.use_biorxiv:
            sources.append("bioRxiv")
        if self.use_scopus:
            sources.append("Scopus")
        return sources


@dataclass
class SearchProgress:
    """搜索进度信息"""
    current_step: str = ""
    current_source: str = ""
    total_sources: int = 0
    completed_sources: int = 0
    papers_collected: int = 0
    papers_scored: int = 0
    papers_passed: int = 0
    is_complete: bool = False
    error_message: Optional[str] = None
    
    def get_progress_percent(self) -> float:
        """获取进度百分比"""
        if self.total_sources == 0:
            return 0.0
        return (self.completed_sources / self.total_sources) * 100
