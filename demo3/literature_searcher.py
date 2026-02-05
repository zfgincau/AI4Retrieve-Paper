"""
BioData Agent Demo - 文献检索模块
支持多数据源检索、AI评分、实时进度显示
使用同步方式避免asyncio事件循环冲突
"""

import json
import time
import requests
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Callable
from dataclasses import dataclass

from data_models import Paper, SearchConfig, SearchProgress
from api_config import get_client, get_model, get_elsevier_api_key, has_elsevier_api_key


class SearchTermGenerator:
    """AI检索词生成器"""
    
    def generate_search_terms(self, user_query: str, callback: Callable = None) -> List[str]:
        """
        根据用户输入生成宽泛的检索词
        
        Args:
            user_query: 用户想要调研的内容
            callback: 进度回调函数
            
        Returns:
            生成的检索词列表
        """
        if callback:
            callback("正在使用AI生成检索词...")
        
        prompt = f"""用户想要调研的内容是："{user_query}"

请为用户生成8-12个适合学术文献检索的搜索词。

要求：
1. 搜索词要足够宽泛，能够覆盖相关领域的文献
2. 包含英文专业术语
3. 涵盖不同角度（方法、应用、技术、工具等）
4. 优先使用领域内常用的关键词组合

请直接返回JSON格式的搜索词列表，例如：
["search term 1", "search term 2", ...]

只返回JSON数组，不要其他内容。"""

        try:
            client = get_client()
            response = client.chat.completions.create(
                model=get_model(),
                messages=[
                    {"role": "system", "content": "你是一位学术文献检索专家，擅长设计有效的文献检索策略。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # 解析JSON
            if "```" in result_text:
                result_text = result_text.split("```")[1]
                if result_text.startswith("json"):
                    result_text = result_text[4:]
            result_text = result_text.strip()
            
            terms = json.loads(result_text)
            
            if callback:
                callback(f"AI生成了 {len(terms)} 个检索词")
            
            return terms
            
        except Exception as e:
            if callback:
                callback(f"检索词生成失败: {str(e)}")
            # 返回基于用户查询的默认检索词
            return [
                user_query,
                f"{user_query} deep learning",
                f"{user_query} machine learning",
                f"{user_query} AI",
                f"{user_query} bioinformatics"
            ]


class MultiSourceCollector:
    """多数据源文献收集器"""
    
    def __init__(self, config: SearchConfig):
        self.config = config
    
    def collect_from_semantic_scholar(
        self, 
        search_terms: List[str],
        max_results: int = 100,
        callback: Callable = None
    ) -> List[Paper]:
        """从Semantic Scholar收集文章"""
        papers = []
        base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
        
        if callback:
            callback(f"正在搜索 Semantic Scholar...")
        
        papers_per_term = max(10, max_results // len(search_terms))
        
        for i, term in enumerate(search_terms):
            if len(papers) >= max_results:
                break
            
            try:
                params = {
                    "query": term,
                    "limit": min(50, papers_per_term),
                    "fields": "title,authors,abstract,year,citationCount,externalIds,url,publicationDate,venue",
                    "fieldsOfStudy": "Biology,Medicine,Computer Science"
                }
                
                response = requests.get(base_url, params=params, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("data", [])
                    
                    for item in results:
                        title = item.get("title", "")
                        abstract = item.get("abstract", "")
                        
                        if not title or not abstract:
                            continue
                        
                        authors = [a.get("name", "") for a in item.get("authors", [])[:5]]
                        
                        external_ids = item.get("externalIds", {}) or {}
                        doi = external_ids.get("DOI", "")
                        arxiv_id = external_ids.get("ArXiv", "")
                        
                        if not doi and arxiv_id:
                            doi = f"arXiv:{arxiv_id}"
                        
                        pub_date = item.get("publicationDate", "") or str(item.get("year", ""))
                        citations = item.get("citationCount", 0) or 0
                        venue = str(item.get("venue", "")).lower()
                        
                        # 判断是否为正式发表
                        is_preprint = any(kw in venue for kw in ["biorxiv", "medrxiv", "arxiv", "preprint"])
                        
                        paper = Paper(
                            title=title,
                            authors=authors,
                            abstract=abstract[:2000],
                            source="Semantic Scholar",
                            url=item.get("url", "") or f"https://www.semanticscholar.org/paper/{item.get('paperId', '')}",
                            doi=doi,
                            published_date=pub_date[:10] if pub_date else "",
                            citation_count=citations,
                            is_published=not is_preprint
                        )
                        papers.append(paper)
                        
                        if len(papers) >= max_results:
                            break
                
                time.sleep(1)  # API限流
                
            except Exception as e:
                if callback:
                    callback(f"Semantic Scholar搜索出错: {str(e)[:50]}")
            
            if callback:
                callback(f"Semantic Scholar: 已收集 {len(papers)} 篇 (进度 {i+1}/{len(search_terms)})")
        
        return papers[:max_results]
    
    def collect_from_pubmed(
        self,
        search_terms: List[str],
        max_results: int = 50,
        callback: Callable = None
    ) -> List[Paper]:
        """从PubMed收集文章"""
        papers = []
        base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
        
        if callback:
            callback(f"正在搜索 PubMed...")
        
        papers_per_term = max(5, max_results // len(search_terms))
        
        for i, term in enumerate(search_terms):
            if len(papers) >= max_results:
                break
            
            try:
                # 搜索
                query = f'({term}) AND ("2020"[Date - Publication] : "2026"[Date - Publication])'
                search_params = {
                    "db": "pubmed",
                    "term": query,
                    "retmax": min(20, papers_per_term),
                    "retmode": "json",
                    "sort": "relevance"
                }
                
                response = requests.get(f"{base_url}/esearch.fcgi", params=search_params, timeout=30)
                response.raise_for_status()
                search_data = response.json()
                
                id_list = search_data.get("esearchresult", {}).get("idlist", [])
                
                if not id_list:
                    continue
                
                # 获取详情
                fetch_params = {
                    "db": "pubmed",
                    "id": ",".join(id_list),
                    "retmode": "xml",
                    "rettype": "abstract"
                }
                
                fetch_response = requests.get(f"{base_url}/efetch.fcgi", params=fetch_params, timeout=30)
                fetch_response.raise_for_status()
                
                from xml.etree import ElementTree as ET
                root = ET.fromstring(fetch_response.content)
                
                for article in root.findall(".//PubmedArticle"):
                    try:
                        title_elem = article.find(".//ArticleTitle")
                        title = title_elem.text if title_elem is not None and title_elem.text else ""
                        
                        abstract_texts = []
                        for abstract_elem in article.findall(".//AbstractText"):
                            if abstract_elem.text:
                                abstract_texts.append(abstract_elem.text)
                        abstract = " ".join(abstract_texts)
                        
                        authors = []
                        for author in article.findall(".//Author"):
                            lastname = author.find("LastName")
                            forename = author.find("ForeName")
                            if lastname is not None and lastname.text:
                                name = lastname.text
                                if forename is not None and forename.text:
                                    name = f"{forename.text} {name}"
                                authors.append(name)
                        
                        pmid_elem = article.find(".//PMID")
                        pmid = pmid_elem.text if pmid_elem is not None else ""
                        
                        doi = None
                        for id_elem in article.findall(".//ArticleId"):
                            id_type = id_elem.get("IdType")
                            if id_type == "doi":
                                doi = id_elem.text
                        
                        pub_date = ""
                        date_elem = article.find(".//PubDate")
                        if date_elem is not None:
                            year = date_elem.find("Year")
                            month = date_elem.find("Month")
                            if year is not None and year.text:
                                pub_date = year.text
                                if month is not None and month.text:
                                    pub_date = f"{year.text}-{month.text}"
                        
                        if title and abstract:
                            paper = Paper(
                                title=title,
                                authors=authors[:5],
                                abstract=abstract[:2000],
                                source="PubMed",
                                url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                                doi=doi,
                                published_date=pub_date,
                                is_published=True  # PubMed文章都是正式发表的
                            )
                            papers.append(paper)
                            
                    except Exception:
                        continue
                
                time.sleep(0.5)
                
            except Exception as e:
                if callback:
                    callback(f"PubMed搜索出错: {str(e)[:50]}")
            
            if callback:
                callback(f"PubMed: 已收集 {len(papers)} 篇 (进度 {i+1}/{len(search_terms)})")
        
        return papers[:max_results]
    
    def collect_from_arxiv(
        self,
        search_terms: List[str],
        max_results: int = 50,
        callback: Callable = None
    ) -> List[Paper]:
        """从arXiv收集文章"""
        papers = []
        base_url = "http://export.arxiv.org/api/query"
        
        if callback:
            callback(f"正在搜索 arXiv...")
        
        # 为每个检索词构建arXiv查询
        queries = []
        for term in search_terms:
            queries.append(f'abs:"{term}"')
            queries.append(f'ti:"{term}"')
        
        papers_per_query = max(5, max_results // len(queries))
        
        for i, query in enumerate(queries):
            if len(papers) >= max_results:
                break
            
            try:
                params = {
                    "search_query": query,
                    "start": 0,
                    "max_results": min(20, papers_per_query),
                    "sortBy": "submittedDate",
                    "sortOrder": "descending"
                }
                
                response = requests.get(base_url, params=params, timeout=60)
                
                if response.status_code != 200:
                    continue
                
                from xml.etree import ElementTree as ET
                root = ET.fromstring(response.content)
                
                ns = {"atom": "http://www.w3.org/2005/Atom"}
                
                for entry in root.findall("atom:entry", ns):
                    try:
                        title = entry.find("atom:title", ns)
                        title_text = title.text.strip().replace("\n", " ") if title is not None and title.text else ""
                        
                        abstract = entry.find("atom:summary", ns)
                        abstract_text = abstract.text.strip().replace("\n", " ") if abstract is not None and abstract.text else ""
                        
                        authors = []
                        for author in entry.findall("atom:author", ns):
                            name = author.find("atom:name", ns)
                            if name is not None and name.text:
                                authors.append(name.text)
                        
                        link = entry.find("atom:id", ns)
                        url = link.text if link is not None and link.text else ""
                        
                        published = entry.find("atom:published", ns)
                        pub_date = published.text[:10] if published is not None and published.text else ""
                        
                        arxiv_id = url.split("/abs/")[-1] if "/abs/" in url else None
                        
                        if title_text and abstract_text:
                            paper = Paper(
                                title=title_text,
                                authors=authors[:5],
                                abstract=abstract_text[:2000],
                                source="arXiv",
                                url=url,
                                doi=f"arXiv:{arxiv_id}" if arxiv_id else None,
                                published_date=pub_date,
                                is_published=False  # arXiv是预印本
                            )
                            papers.append(paper)
                            
                    except Exception:
                        continue
                
                time.sleep(1)
                
            except Exception as e:
                if callback:
                    callback(f"arXiv搜索出错: {str(e)[:50]}")
            
            if callback and i % 5 == 0:
                callback(f"arXiv: 已收集 {len(papers)} 篇 (进度 {i+1}/{len(queries)})")
        
        return papers[:max_results]
    
    def collect_from_biorxiv(
        self,
        search_terms: List[str],
        max_results: int = 30,
        callback: Callable = None
    ) -> List[Paper]:
        """从bioRxiv/medRxiv收集文章（通过Semantic Scholar）"""
        papers = []
        base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
        
        if callback:
            callback(f"正在搜索 bioRxiv/medRxiv...")
        
        # 为bioRxiv构建专门的搜索词
        biorxiv_terms = [f"bioRxiv {term}" for term in search_terms[:5]]
        biorxiv_terms += [f"medRxiv {term}" for term in search_terms[:3]]
        
        papers_per_term = max(5, max_results // len(biorxiv_terms))
        
        for i, term in enumerate(biorxiv_terms):
            if len(papers) >= max_results:
                break
            
            try:
                params = {
                    "query": term,
                    "limit": min(25, papers_per_term),
                    "fields": "title,authors,abstract,year,citationCount,externalIds,url,publicationDate,venue",
                    "year": "2023-2026"
                }
                
                response = requests.get(base_url, params=params, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("data", [])
                    
                    for item in results:
                        title = item.get("title", "")
                        abstract = item.get("abstract", "")
                        venue = str(item.get("venue", "")).lower()
                        
                        # 只保留预印本
                        is_preprint = any(kw in venue for kw in ["biorxiv", "medrxiv", "arxiv", "preprint"])
                        external_ids = item.get("externalIds", {}) or {}
                        if external_ids.get("ArXiv"):
                            is_preprint = True
                        
                        if not is_preprint:
                            continue
                        
                        if not title or not abstract:
                            continue
                        
                        authors = [a.get("name", "") for a in item.get("authors", [])[:5]]
                        
                        doi = external_ids.get("DOI", "")
                        arxiv_id = external_ids.get("ArXiv", "")
                        if not doi and arxiv_id:
                            doi = f"arXiv:{arxiv_id}"
                        
                        pub_date = item.get("publicationDate", "") or str(item.get("year", ""))
                        citations = item.get("citationCount", 0) or 0
                        
                        # 判断来源
                        if "biorxiv" in venue:
                            source = "bioRxiv"
                        elif "medrxiv" in venue:
                            source = "medRxiv"
                        else:
                            source = "Preprint"
                        
                        paper = Paper(
                            title=title,
                            authors=authors,
                            abstract=abstract[:2000],
                            source=source,
                            url=item.get("url", "") or (f"https://doi.org/{doi}" if doi else ""),
                            doi=doi,
                            published_date=pub_date[:10] if pub_date else "",
                            citation_count=citations,
                            is_published=False
                        )
                        papers.append(paper)
                        
                        if len(papers) >= max_results:
                            break
                
                time.sleep(1)
                
            except Exception as e:
                if callback:
                    callback(f"bioRxiv搜索出错: {str(e)[:50]}")
            
            if callback:
                callback(f"bioRxiv: 已收集 {len(papers)} 篇 (进度 {i+1}/{len(biorxiv_terms)})")
        
        return papers[:max_results]
    
    def collect_from_scopus(
        self,
        search_terms: List[str],
        max_results: int = 30,
        callback: Callable = None
    ) -> List[Paper]:
        """从Scopus收集文章"""
        papers = []
        base_url = "https://api.elsevier.com/content/search/scopus"
        
        # 检查是否配置了Elsevier API Key
        elsevier_key = get_elsevier_api_key()
        if not elsevier_key:
            if callback:
                callback("⚠️ Scopus: 未配置Elsevier API Key，跳过此数据源")
            return []
        
        if callback:
            callback(f"正在搜索 Scopus...")
        
        headers = {
            "X-ELS-APIKey": elsevier_key,
            "Accept": "application/json"
        }
        
        # 为Scopus构建查询
        queries = [f'TITLE-ABS-KEY("{term}")' for term in search_terms]
        papers_per_query = max(3, max_results // len(queries))
        
        for i, query in enumerate(queries):
            if len(papers) >= max_results:
                break
            
            try:
                params = {
                    "query": query,
                    "count": min(10, papers_per_query),
                    "sort": "-coverDate"
                }
                
                response = requests.get(base_url, headers=headers, params=params, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("search-results", {}).get("entry", [])
                    
                    for entry in results:
                        try:
                            title = entry.get("dc:title", "")
                            abstract = entry.get("dc:description", "") or ""
                            
                            creator = entry.get("dc:creator", "")
                            authors = [creator] if creator else []
                            
                            url = ""
                            links = entry.get("link", [])
                            for link in links:
                                if isinstance(link, dict) and link.get("@ref") == "scopus":
                                    url = link.get("@href", "")
                                    break
                            
                            doi = entry.get("prism:doi", "")
                            if not url and doi:
                                url = f"https://doi.org/{doi}"
                            
                            pub_date = entry.get("prism:coverDate", "")
                            
                            if title:
                                paper = Paper(
                                    title=title,
                                    authors=authors,
                                    abstract=abstract[:2000] if abstract else "摘要暂不可用",
                                    source="Scopus",
                                    url=url,
                                    doi=doi,
                                    published_date=pub_date[:10] if pub_date else "",
                                    is_published=True
                                )
                                papers.append(paper)
                                
                        except Exception:
                            continue
                
                time.sleep(0.5)
                
            except Exception as e:
                if callback:
                    callback(f"Scopus搜索出错: {str(e)[:50]}")
            
            if callback:
                callback(f"Scopus: 已收集 {len(papers)} 篇 (进度 {i+1}/{len(queries)})")
        
        return papers[:max_results]
    
    def collect_all(
        self,
        search_terms: List[str],
        callback: Callable = None
    ) -> List[Paper]:
        """从所有启用的数据源收集文章，确保各来源都有结果"""
        all_papers = []
        
        # 计算启用的数据源数量
        enabled_sources = []
        if self.config.use_semantic_scholar:
            enabled_sources.append("semantic_scholar")
        if self.config.use_pubmed:
            enabled_sources.append("pubmed")
        if self.config.use_arxiv:
            enabled_sources.append("arxiv")
        if self.config.use_biorxiv:
            enabled_sources.append("biorxiv")
        if self.config.use_scopus and has_elsevier_api_key():
            enabled_sources.append("scopus")
        
        source_count = len(enabled_sources)
        if source_count == 0:
            if callback:
                callback("⚠️ 没有启用任何数据源")
            return []
        
        # 确保每个来源至少有2篇结果
        min_per_source = 2
        results_per_source = max(min_per_source, self.config.max_results // source_count)
        
        if callback:
            callback(f"将从 {source_count} 个数据源检索，每个来源目标 {results_per_source} 篇")
        
        if self.config.use_semantic_scholar:
            papers = self.collect_from_semantic_scholar(
                search_terms, 
                max_results=results_per_source,
                callback=callback
            )
            all_papers.extend(papers)
        
        if self.config.use_pubmed:
            papers = self.collect_from_pubmed(
                search_terms,
                max_results=results_per_source,
                callback=callback
            )
            all_papers.extend(papers)
        
        if self.config.use_arxiv:
            papers = self.collect_from_arxiv(
                search_terms,
                max_results=results_per_source,
                callback=callback
            )
            all_papers.extend(papers)
        
        if self.config.use_biorxiv:
            papers = self.collect_from_biorxiv(
                search_terms,
                max_results=results_per_source,
                callback=callback
            )
            all_papers.extend(papers)
        
        if self.config.use_scopus:
            papers = self.collect_from_scopus(
                search_terms,
                max_results=results_per_source,
                callback=callback
            )
            all_papers.extend(papers)
        
        return all_papers


class SmartDeduplicator:
    """智能去重器"""
    
    @staticmethod
    def deduplicate(papers: List[Paper]) -> List[Paper]:
        """去重：DOI优先，标题备用"""
        seen_dois = set()
        seen_titles = set()
        unique_papers = []
        
        for paper in papers:
            # DOI 去重
            if paper.doi and paper.doi not in seen_dois:
                if not paper.doi.startswith("arXiv:"):
                    seen_dois.add(paper.doi)
                    seen_titles.add(paper.title.lower().strip())
                    unique_papers.append(paper)
                    continue
            
            # 标题去重
            title_lower = paper.title.lower().strip()
            if title_lower not in seen_titles:
                seen_titles.add(title_lower)
                if paper.doi:
                    seen_dois.add(paper.doi)
                unique_papers.append(paper)
        
        return unique_papers


class AIEvaluator:
    """AI评估器 - 评分和总结"""
    
    def __init__(self):
        self.min_score = 7.0
    
    def score_paper(self, paper: Paper, user_query: str) -> Tuple[float, Dict]:
        """为单篇文章评分"""
        prompt = f"""请评估以下学术论文与用户研究主题的相关性和质量（1-10分）。

用户研究主题：{user_query}

论文标题：{paper.title}
论文摘要：{paper.abstract[:1500]}

评估维度：
1. relevance（主题相关度）：与用户研究主题的相关程度
2. quality（文章质量）：研究方法、创新性、贡献度
3. practicality（实用性）：方法是否可复现、是否有实际应用价值

请返回JSON格式：
{{
    "relevance": 8,
    "quality": 7,
    "practicality": 8,
    "overall": 7.7,
    "reason": "简要说明评分理由（50字以内）"
}}

只返回JSON，不要其他内容。"""

        try:
            client = get_client()
            response = client.chat.completions.create(
                model=get_model(),
                messages=[
                    {"role": "system", "content": "你是学术论文评估专家，请客观公正地评分。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # 解析JSON
            if "```" in result_text:
                result_text = result_text.split("```")[1]
                if result_text.startswith("json"):
                    result_text = result_text[4:]
            result_text = result_text.strip()
            
            result = json.loads(result_text)
            overall = float(result.get("overall", 5.0))
            
            return overall, result
            
        except Exception as e:
            return 5.0, {"error": str(e)}
    
    def score_papers_batch(
        self, 
        papers: List[Paper], 
        user_query: str,
        min_score: float = 7.0,
        callback: Callable = None
    ) -> List[Paper]:
        """批量评分文章"""
        scored_papers = []
        
        for i, paper in enumerate(papers):
            if callback:
                callback(f"正在评分: {i+1}/{len(papers)} - {paper.title[:40]}...")
            
            score, details = self.score_paper(paper, user_query)
            paper.ai_score = score
            paper.ai_score_details = details
            paper.relevance_reason = details.get("reason", "")
            paper.quality_passed = score >= min_score
            
            scored_papers.append(paper)
            
            time.sleep(0.5)  # API限流
        
        return scored_papers
    
    def summarize_paper(self, paper: Paper) -> str:
        """生成文章一句话总结"""
        prompt = f"""请一句话总结这篇学术文章的核心贡献。

标题：{paper.title}
摘要：{paper.abstract}

要求：
1. 一句话，不超过150字
2. 突出具体的方法/工具/发现
3. 格式："本文提出了XXX方法/工具，用于XXX，实现了XXX。"

只返回总结内容。"""

        try:
            client = get_client()
            response = client.chat.completions.create(
                model=get_model(),
                messages=[
                    {"role": "system", "content": "你是学术论文摘要专家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception:
            return "总结生成失败"
    
    def summarize_papers_batch(
        self, 
        papers: List[Paper],
        callback: Callable = None
    ) -> List[Paper]:
        """批量生成总结"""
        for i, paper in enumerate(papers):
            if callback:
                callback(f"正在生成总结: {i+1}/{len(papers)}")
            
            paper.ai_summary = self.summarize_paper(paper)
            time.sleep(0.3)
        
        return papers


class LiteratureCompressor:
    """文献摘要压缩器 - 为后续任务生成上下文"""
    
    def compress_for_context(
        self, 
        papers: List[Paper], 
        user_query: str,
        max_papers: int = 10
    ) -> str:
        """
        将多篇文献压缩为上下文字符串
        
        Args:
            papers: 文献列表
            user_query: 用户查询
            max_papers: 使用的最大文献数量
            
        Returns:
            压缩后的上下文字符串
        """
        # 按评分排序，取前N篇
        sorted_papers = sorted(papers, key=lambda p: p.ai_score, reverse=True)
        top_papers = sorted_papers[:max_papers]
        
        context_parts = [f"## 用户研究主题\n{user_query}\n"]
        context_parts.append(f"## 参考文献列表（共{len(top_papers)}篇高分文献）\n")
        context_parts.append("**注意：在回答问题时，请务必引用下列文献，格式为 [文献编号] 或 (作者, 年份)**\n")
        
        for i, paper in enumerate(top_papers, 1):
            summary = paper.ai_summary or paper.abstract[:300]
            # 提取年份
            year = paper.published_date[:4] if paper.published_date else "未知"
            # 第一作者
            first_author = paper.authors[0] if paper.authors else "未知作者"
            
            context_parts.append(f"""
### 文献[{i}]: {paper.title}
- **作者**: {', '.join(paper.authors[:3])}{'等' if len(paper.authors) > 3 else ''}
- **年份**: {year}
- **来源**: {paper.source}
- **DOI/链接**: {paper.doi or paper.url or '无'}
- **评分**: {paper.ai_score:.1f}/10
- **核心内容**: {summary}
""")
        
        return "\n".join(context_parts)


class LiteratureSearcher:
    """文献检索主类 - 整合所有功能"""
    
    def __init__(self, config: SearchConfig = None):
        self.config = config or SearchConfig()
        self.term_generator = SearchTermGenerator()
        self.collector = MultiSourceCollector(self.config)
        self.deduplicator = SmartDeduplicator()
        self.evaluator = AIEvaluator()
        self.compressor = LiteratureCompressor()
    
    def search(
        self,
        user_query: str,
        additional_terms: List[str] = None,
        callback: Callable = None
    ) -> Tuple[List[Paper], str]:
        """
        执行完整的文献检索流程
        
        Args:
            user_query: 用户想要调研的内容
            additional_terms: 用户补充的检索词
            callback: 进度回调函数
            
        Returns:
            (筛选后的文献列表, 上下文字符串)
        """
        # 1. 生成检索词
        if callback:
            callback("步骤1: AI正在生成检索词...")
        
        search_terms = self.term_generator.generate_search_terms(user_query, callback)
        
        # 添加用户补充的检索词
        if additional_terms:
            search_terms.extend(additional_terms)
            if callback:
                callback(f"已添加 {len(additional_terms)} 个用户自定义检索词")
        
        # 2. 从多数据源收集文献
        if callback:
            callback(f"步骤2: 从 {len(self.config.get_enabled_sources())} 个数据源收集文献...")
        
        all_papers = self.collector.collect_all(search_terms, callback)
        
        if callback:
            callback(f"共收集到 {len(all_papers)} 篇文献")
        
        # 3. 去重
        if callback:
            callback("步骤3: 正在去重...")
        
        unique_papers = self.deduplicator.deduplicate(all_papers)
        
        if callback:
            callback(f"去重后剩余 {len(unique_papers)} 篇文献")
        
        # 4. 根据配置筛选（只保留正式发表的文章）
        if self.config.only_published:
            unique_papers = [p for p in unique_papers if p.is_published]
            if callback:
                callback(f"筛选正式发表文章后剩余 {len(unique_papers)} 篇")
        
        # 5. AI评分（如果启用）
        if self.config.enable_ai_scoring and unique_papers:
            if callback:
                callback(f"步骤4: AI评分中（共{len(unique_papers)}篇）...")
            
            unique_papers = self.evaluator.score_papers_batch(
                unique_papers, 
                user_query, 
                min_score=self.config.min_score,
                callback=callback
            )
            
            # 筛选通过评分的文章
            passed_papers = [p for p in unique_papers if p.quality_passed]
            
            if callback:
                callback(f"评分≥{self.config.min_score}分的文献: {len(passed_papers)}篇")
        else:
            passed_papers = unique_papers
        
        # 6. 为通过的文章生成总结
        if passed_papers:
            if callback:
                callback("步骤5: 正在生成文献总结...")
            
            passed_papers = self.evaluator.summarize_papers_batch(passed_papers, callback)
        
        # 7. 生成上下文
        if callback:
            callback("步骤6: 正在生成文献上下文...")
        
        context = self.compressor.compress_for_context(
            passed_papers, 
            user_query, 
            max_papers=self.config.top_n_for_context
        )
        
        if callback:
            callback("检索完成！")
        
        return passed_papers, context


# 便捷函数
def quick_search(
    user_query: str,
    max_results: int = 100,
    min_score: float = 7.0,
    only_published: bool = True,
    callback: Callable = None
) -> Tuple[List[Paper], str]:
    """
    快速文献检索
    
    Args:
        user_query: 用户想要调研的内容
        max_results: 最大返回数量
        min_score: 最低评分
        only_published: 是否只返回正式发表的文章
        callback: 进度回调
        
    Returns:
        (文献列表, 上下文字符串)
    """
    config = SearchConfig(
        max_results=max_results,
        min_score=min_score,
        only_published=only_published
    )
    
    searcher = LiteratureSearcher(config)
    return searcher.search(user_query, callback=callback)
