"""
BioData Agent Demo - Context Manager
管理任务间数据流转，解决上下文过长问题
"""


class ContextManager:
    """上下文管理器：智能压缩和传递任务间数据"""
    
    def __init__(self):
        self.full_context = {}  # 完整上下文
        self.compressed_context = {}  # 压缩后的上下文
    
    def store(self, key: str, data: dict):
        """存储数据到上下文"""
        self.full_context[key] = data
        # 同时生成压缩版本
        self.compressed_context[key] = self._compress(key, data)
    
    def get_full(self, key: str) -> dict:
        """获取完整数据"""
        return self.full_context.get(key, {})
    
    def get_compressed(self, key: str) -> dict:
        """获取压缩版本数据"""
        return self.compressed_context.get(key, {})
    
    def get_all_compressed(self) -> dict:
        """获取所有压缩版本（用于insight生成）"""
        return self.compressed_context.copy()
    
    def _compress(self, key: str, data: dict) -> dict:
        """
        根据数据类型智能压缩
        
        策略：
        1. 基因信息：保留核心字段，截断长文本
        2. 文献：只保留TOP3 + 统计信息
        3. 通路：只保留TOP5
        4. 疾病关联：只保留前3个
        """
        if key == "gene_info":
            return self._compress_gene_info(data)
        elif key == "literature":
            return self._compress_literature(data)
        elif key == "pathways":
            return self._compress_pathways(data)
        elif key == "diseases":
            return self._compress_diseases(data)
        else:
            return data
    
    def _compress_gene_info(self, data: dict) -> dict:
        """压缩基因信息"""
        if not data.get("success"):
            return data
        
        # 只保留核心字段，截断长文本
        return {
            "success": True,
            "symbol": data.get("symbol", ""),
            "name": data.get("name", "")[:100],  # 截断
            "chromosome": data.get("chromosome", ""),
            "location": data.get("location", ""),
            "gene_type": data.get("gene_type", ""),
            "summary": data.get("summary", "")[:300] + "...",  # 只保留前300字符
            "gene_id": data.get("gene_id", "")
        }
    
    def _compress_literature(self, data: dict) -> dict:
        """压缩文献信息 - 只保留TOP3"""
        if not data.get("success"):
            return data
        
        papers = data.get("papers", [])[:3]  # 只保留前3篇
        compressed_papers = []
        
        for p in papers:
            compressed_papers.append({
                "title": p.get("title", "")[:80],  # 截断标题
                "authors": p.get("authors", "")[:50],  # 截断作者
                "journal": p.get("journal", "")[:30],
                "pubdate": p.get("pubdate", ""),
                "pmid": p.get("pmid", "")
            })
        
        return {
            "success": True,
            "total_count": data.get("total_count", 0),
            "papers": compressed_papers,
            "note": f"已压缩：仅显示TOP3（共{data.get('total_count', 0)}篇）"
        }
    
    def _compress_pathways(self, data: dict) -> dict:
        """压缩通路信息 - 只保留TOP5"""
        if not data.get("success"):
            return data
        
        pathways = data.get("pathways", [])[:5]  # 只保留前5条
        
        return {
            "success": True,
            "gene_symbol": data.get("gene_symbol", ""),
            "pathway_count": data.get("pathway_count", 0),
            "pathways": [
                {
                    "id": p.get("id", ""),
                    "name": p.get("name", "")[:60]  # 截断名称
                }
                for p in pathways
            ],
            "note": f"已压缩：仅显示TOP5（共{data.get('pathway_count', 0)}条）"
        }
    
    def _compress_diseases(self, data: dict) -> dict:
        """压缩疾病关联 - 只保留前3个"""
        if not data.get("success"):
            return data
        
        associations = data.get("associations", [])[:3]  # 只保留前3个
        
        return {
            "success": True,
            "gene_symbol": data.get("gene_symbol", ""),
            "total_associations": data.get("total_associations", 0),
            "associations": associations,
            "note": f"已压缩：仅显示TOP3（共{data.get('total_associations', 0)}项）"
        }
    
    def generate_summary(self) -> str:
        """生成上下文摘要（用于insight生成前的总结）"""
        summary_parts = []
        
        # 基因信息摘要
        if "gene_info" in self.compressed_context:
            gene = self.compressed_context["gene_info"]
            if gene.get("success"):
                summary_parts.append(
                    f"基因：{gene.get('symbol')} - {gene.get('name')[:50]}"
                )
        
        # 通路摘要
        if "pathways" in self.compressed_context:
            pw = self.compressed_context["pathways"]
            if pw.get("success"):
                summary_parts.append(
                    f"通路：{pw.get('pathway_count', 0)}条"
                )
        
        # 疾病摘要
        if "diseases" in self.compressed_context:
            dis = self.compressed_context["diseases"]
            if dis.get("success"):
                summary_parts.append(
                    f"疾病关联：{dis.get('total_associations', 0)}项"
                )
        
        # 文献摘要
        if "literature" in self.compressed_context:
            lit = self.compressed_context["literature"]
            if lit.get("success"):
                summary_parts.append(
                    f"文献：{lit.get('total_count', 0)}篇"
                )
        
        return " | ".join(summary_parts)
    
    def get_stats(self) -> dict:
        """获取上下文统计信息"""
        import json
        
        full_size = len(json.dumps(self.full_context, ensure_ascii=False))
        compressed_size = len(json.dumps(self.compressed_context, ensure_ascii=False))
        
        return {
            "full_size": full_size,
            "compressed_size": compressed_size,
            "compression_ratio": f"{(1 - compressed_size/full_size)*100:.1f}%" if full_size > 0 else "N/A",
            "keys": list(self.full_context.keys())
        }


if __name__ == "__main__":
    # 测试
    cm = ContextManager()
    
    # 模拟存储数据
    cm.store("gene_info", {
        "success": True,
        "symbol": "BRCA1",
        "name": "BRCA1 DNA repair associated",
        "summary": "This gene encodes a nuclear phosphoprotein..." * 50  # 长文本
    })
    
    cm.store("literature", {
        "success": True,
        "total_count": 15000,
        "papers": [{"title": f"Paper {i}", "authors": "Smith et al."} for i in range(10)]
    })
    
    # 查看压缩效果
    stats = cm.get_stats()
    print(f"原始大小: {stats['full_size']} bytes")
    print(f"压缩后: {stats['compressed_size']} bytes")
    print(f"压缩率: {stats['compression_ratio']}")
    print(f"\n摘要: {cm.generate_summary()}")
