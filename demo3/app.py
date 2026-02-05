"""
BioData Agent Demo - Streamlit 主程序
🧬 智能生物数据分析平台演示
支持：
1. 基因信息查询
2. 文献检索与AI评分
3. 通路分析
4. AI洞察生成
"""

import streamlit as st
import json
import time
from datetime import datetime
from typing import List, Optional

# 导入核心模块
from planner import Planner, Orchestrator
from executor import Executor, Validator
from data_models import Paper, SearchConfig, SearchProgress
from api_config import (
    APIConfig, APIConfigManager, get_config_manager,
    DEFAULT_DEEPSEEK_API_KEY, DEFAULT_DEEPSEEK_BASE_URL,
    has_elsevier_api_key
)
from literature_searcher import LiteratureSearcher, SearchTermGenerator

# 页面配置
st.set_page_config(
    page_title="BioData Agent Demo",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        padding: 1.5rem;
        background: linear-gradient(135deg, #1565C0 0%, #42A5F5 50%, #00BCD4 100%);
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        box-shadow: 0 4px 20px rgba(21, 101, 192, 0.3);
    }
    .step-box {
        background-color: #FAFAFA;
        border-left: 5px solid #1976D2;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0 10px 10px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .goal-item {
        background-color: #E8F5E9;
        padding: 0.8rem 1rem;
        margin: 0.5rem 0;
        border-radius: 8px;
        border-left: 4px solid #2E7D32;
        color: #1B5E20;
        font-weight: 500;
    }
    .paper-card {
        background: white;
        padding: 1.2rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        margin: 0.8rem 0;
        border-left: 4px solid #1976D2;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .paper-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    .score-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.9rem;
    }
    .score-high {
        background: linear-gradient(135deg, #4CAF50, #81C784);
        color: white;
    }
    .score-medium {
        background: linear-gradient(135deg, #FFC107, #FFD54F);
        color: #333;
    }
    .score-low {
        background: linear-gradient(135deg, #FF5722, #FF8A65);
        color: white;
    }
    .progress-text {
        font-family: 'Courier New', monospace;
        background: #263238;
        color: #4CAF50;
        padding: 0.8rem 1rem;
        border-radius: 8px;
        font-size: 0.9rem;
        line-height: 1.6;
    }
    .insight-box {
        background: linear-gradient(135deg, #FFF8E1 0%, #FFECB3 100%);
        padding: 2rem;
        border-radius: 12px;
        border-left: 6px solid #F57C00;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        color: #E65100;
    }
    .config-section {
        background: #F5F5F5;
        padding: 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
    }
    .source-tag {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 12px;
        font-size: 0.8rem;
        margin-right: 0.3rem;
        font-weight: 500;
    }
    .source-pubmed { background: #E3F2FD; color: #1565C0; }
    .source-arxiv { background: #FFF3E0; color: #E65100; }
    .source-biorxiv { background: #E8F5E9; color: #2E7D32; }
    .source-scopus { background: #F3E5F5; color: #7B1FA2; }
    .source-ss { background: #ECEFF1; color: #455A64; }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """初始化Session State"""
    # 主功能状态
    if 'mode' not in st.session_state:
        st.session_state.mode = 'home'  # home, gene_analysis, literature_search, settings
    
    # 基因分析状态
    if 'stage' not in st.session_state:
        st.session_state.stage = 'input'
    if 'planner_result' not in st.session_state:
        st.session_state.planner_result = None
    if 'tasks' not in st.session_state:
        st.session_state.tasks = []
    if 'results' not in st.session_state:
        st.session_state.results = []
    if 'user_request' not in st.session_state:
        st.session_state.user_request = ""
    
    # 文献检索状态
    if 'search_query' not in st.session_state:
        st.session_state.search_query = ""
    if 'search_terms' not in st.session_state:
        st.session_state.search_terms = []
    if 'custom_terms' not in st.session_state:
        st.session_state.custom_terms = ""
    if 'search_results' not in st.session_state:
        st.session_state.search_results = []
    if 'search_context' not in st.session_state:
        st.session_state.search_context = ""
    if 'search_progress' not in st.session_state:
        st.session_state.search_progress = []
    if 'search_config' not in st.session_state:
        st.session_state.search_config = SearchConfig()
    if 'search_stage' not in st.session_state:
        st.session_state.search_stage = 'input'  # input, terms, searching, results
    if 'selected_papers' not in st.session_state:
        st.session_state.selected_papers = {}  # {paper_title: True/False}
    
    # API配置
    if 'api_config' not in st.session_state:
        config_manager = get_config_manager()
        st.session_state.api_config = config_manager.load_config()


def reset_gene_analysis():
    """重置基因分析状态"""
    st.session_state.stage = 'input'
    st.session_state.planner_result = None
    st.session_state.tasks = []
    st.session_state.results = []
    st.session_state.user_request = ""


def reset_literature_search():
    """重置文献检索状态"""
    st.session_state.search_query = ""
    st.session_state.search_terms = []
    st.session_state.custom_terms = ""
    st.session_state.search_results = []
    st.session_state.search_context = ""
    st.session_state.search_progress = []
    st.session_state.search_stage = 'input'
    st.session_state.selected_papers = {}


def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.header("🧬 BioData Agent")
        
        st.divider()
        
        # 功能选择
        st.subheader("📌 功能选择")
        
        if st.button("🏠 首页", use_container_width=True):
            st.session_state.mode = 'home'
            st.rerun()
        
        if st.button("🧬 基因分析", use_container_width=True):
            st.session_state.mode = 'gene_analysis'
            reset_gene_analysis()
            st.rerun()
        
        if st.button("📚 文献检索", use_container_width=True):
            st.session_state.mode = 'literature_search'
            reset_literature_search()
            st.rerun()
        
        if st.button("⚙️ API设置", use_container_width=True):
            st.session_state.mode = 'settings'
            st.rerun()
        
        st.divider()
        
        # 当前模式指示
        mode_names = {
            'home': '🏠 首页',
            'gene_analysis': '🧬 基因分析',
            'literature_search': '📚 文献检索',
            'settings': '⚙️ API设置'
        }
        st.info(f"当前: {mode_names.get(st.session_state.mode, '首页')}")
        
        # API状态
        st.divider()
        st.subheader("🔑 API状态")
        config = st.session_state.api_config
        model_display = "💬 Chat" if config.model == "deepseek-chat" else "🧠 Reasoner"
        st.markdown(f"模型: **{model_display}**")
        
        key_preview = config.api_key[:8] + "..." if config.api_key else "未配置"
        st.markdown(f"Key: `{key_preview}`")


def render_home():
    """渲染首页"""
    st.markdown('<div class="main-header">🧬 BioData Agent Demo</div>', unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666; font-size: 1.2rem;'>智能生物数据分析平台</p>", unsafe_allow_html=True)
    
    st.divider()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### 🧬 基因分析
        
        智能分析基因信息、通路和疾病关联：
        - 🔍 基因信息查询 (NCBI Gene)
        - 🔬 生物学通路分析 (KEGG)
        - 🏥 疾病关联分析
        - 📚 相关文献搜索
        - 💡 AI研究洞察生成
        """)
        
        if st.button("开始基因分析 →", key="home_gene", use_container_width=True):
            st.session_state.mode = 'gene_analysis'
            reset_gene_analysis()
            st.rerun()
    
    with col2:
        st.markdown("""
        ### 📚 文献检索
        
        智能文献检索与分析：
        - 🤖 AI自动生成检索词
        - 🌐 多数据源检索 (PubMed, arXiv等)
        - ⭐ AI评分筛选高质量文献
        - 📝 自动生成文献摘要
        - 📊 生成研究上下文
        """)
        
        if st.button("开始文献检索 →", key="home_lit", use_container_width=True):
            st.session_state.mode = 'literature_search'
            reset_literature_search()
            st.rerun()
    
    st.divider()
    
    # 系统介绍
    with st.expander("📖 系统介绍", expanded=False):
        st.markdown("""
        **BioData Agent** 是一个智能生物数据分析平台，它能够：
        
        1. **理解需求**：通过AI解析您的自然语言请求
        2. **规划任务**：自动分解为可执行的子任务
        3. **调用工具**：查询基因数据库、搜索文献
        4. **生成洞察**：提供专业的研究建议
        
        **支持的数据源**：
        - 📚 PubMed - 生物医学文献
        - 📄 arXiv - 预印本论文
        - 🧬 bioRxiv/medRxiv - 生物医学预印本
        - 🔬 Semantic Scholar - 学术搜索引擎
        - 📖 Scopus - Elsevier学术数据库
        """)


def render_gene_analysis():
    """渲染基因分析页面"""
    st.markdown('<div class="main-header">🧬 基因分析</div>', unsafe_allow_html=True)
    
    # 输入区域
    st.header("📝 用户输入")
    
    user_input = st.text_area(
        "请输入您的分析需求：",
        value=st.session_state.user_request or "",
        height=100,
        placeholder="例如：帮我分析BRCA1基因在乳腺癌中的作用",
        disabled=(st.session_state.stage != 'input')
    )
    
    # 示例按钮
    st.markdown("**快速示例：**")
    example_cols = st.columns(3)
    with example_cols[0]:
        if st.button("BRCA1分析", disabled=(st.session_state.stage != 'input')):
            st.session_state.user_request = "帮我分析BRCA1基因在乳腺癌中的作用"
            st.rerun()
    with example_cols[1]:
        if st.button("TP53研究", disabled=(st.session_state.stage != 'input')):
            st.session_state.user_request = "分析TP53基因与癌症的关系"
            st.rerun()
    with example_cols[2]:
        if st.button("EGFR靶点", disabled=(st.session_state.stage != 'input')):
            st.session_state.user_request = "查找EGFR作为肺癌治疗靶点的研究进展"
            st.rerun()
    
    # 提交按钮
    if st.session_state.stage == 'input':
        if st.button("🚀 开始分析", type="primary", use_container_width=True):
            if user_input.strip():
                st.session_state.user_request = user_input.strip()
                st.session_state.stage = 'planning'
                st.rerun()
            else:
                st.warning("请输入分析需求")
    
    st.divider()
    
    # 分析结果区域
    st.header("📊 分析结果")
    
    if st.session_state.stage == 'input':
        st.info("请在上方输入您的分析需求，然后点击「开始分析」按钮。")
    
    elif st.session_state.stage == 'planning':
        st.subheader("📋 Planner 规划中...")
        
        with st.spinner("正在解析您的需求..."):
            planner = Planner()
            result = planner.analyze(st.session_state.user_request)
            st.session_state.planner_result = result
            
            orchestrator = Orchestrator()
            tasks = orchestrator.plan(result.get("goals", []))
            st.session_state.tasks = tasks
            
            time.sleep(0.5)
        
        st.success("✅ 规划完成！")
        
        st.markdown("**🎯 需求理解：**")
        st.markdown(f"> {result.get('understanding', '...')}")
        
        st.markdown("**📌 目标分解：**")
        for goal in result.get("goals", []):
            st.markdown(f"""
            <div class="goal-item">
                <b>{goal.get('id')}</b>: {goal.get('name')} 
                <span style="color: #888;">({goal.get('type')})</span>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("**📝 任务队列：**")
        for task in st.session_state.tasks:
            st.markdown(f"- **{task['task_id']}**: {task['name']}")
        
        if st.button("▶️ 执行任务", type="primary", use_container_width=True):
            st.session_state.stage = 'executing'
            st.rerun()
    
    elif st.session_state.stage == 'executing':
        st.subheader("⚙️ Executor 执行中...")
        
        executor = Executor()
        executor.set_user_request(st.session_state.user_request)
        
        task_status = {t['task_id']: 'pending' for t in st.session_state.tasks}
        status_container = st.container()
        
        results = []
        progress_bar = st.progress(0)
        
        for i, task in enumerate(st.session_state.tasks):
            task_id = task['task_id']
            
            with status_container:
                st.empty()
                cols = st.columns(len(st.session_state.tasks))
                for j, t in enumerate(st.session_state.tasks):
                    tid = t['task_id']
                    if j < i:
                        cols[j].markdown(f"**{tid}** ✅")
                    elif j == i:
                        cols[j].markdown(f"**{tid}** 🔄")
                    else:
                        cols[j].markdown(f"**{tid}** ⏳")
            
            with st.spinner(f"执行 {task_id}: {task['name']}..."):
                result = executor.execute_task(task)
                results.append(result)
                time.sleep(0.3)
            
            progress_bar.progress((i + 1) / len(st.session_state.tasks))
        
        st.session_state.results = results
        st.session_state.executor_context = executor.get_context()
        st.session_state.stage = 'completed'
        st.rerun()
    
    elif st.session_state.stage == 'completed':
        render_gene_results()


def render_gene_results():
    """渲染基因分析结果"""
    # 显示任务完成状态
    st.markdown("**任务执行状态：**")
    cols = st.columns(len(st.session_state.results))
    for i, result in enumerate(st.session_state.results):
        status = "✅" if result.get("success") else "❌"
        cols[i].markdown(f"**{result['task_id']}** {status}")
    
    st.divider()
    
    # 显示详细结果
    for result in st.session_state.results:
        skill = result.get("skill")
        data = result.get("result", {})
        
        if skill == "gene_query" and data.get("success"):
            with st.expander("🧬 基因信息", expanded=True):
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown(f"**基因符号**: {data.get('symbol', 'N/A')}")
                    st.markdown(f"**全名**: {data.get('name', 'N/A')}")
                    st.markdown(f"**物种**: {data.get('organism', 'N/A')}")
                with col_b:
                    st.markdown(f"**染色体**: {data.get('chromosome', 'N/A')}")
                    st.markdown(f"**位置**: {data.get('location', 'N/A')}")
                    st.markdown(f"**类型**: {data.get('gene_type', 'N/A')}")
                
                if data.get("summary"):
                    st.markdown("**功能描述**:")
                    st.markdown(f"> {data.get('summary', '')[:500]}...")
        
        elif skill == "literature_search" and data.get("success"):
            with st.expander(f"📚 相关文献 (共{data.get('total_count', 0)}篇)", expanded=True):
                papers = data.get("papers", [])[:5]
                for paper in papers:
                    st.markdown(f"""
                    **{paper.get('title', 'N/A')}**  
                    *{paper.get('authors', 'N/A')}*  
                    {paper.get('journal', '')} | {paper.get('pubdate', '')}  
                    [PubMed]({paper.get('url', '#')})
                    """)
                    st.divider()
        
        elif skill == "pathway_analysis" and data.get("success"):
            with st.expander(f"🔬 生物学通路 (共{data.get('pathway_count', 0)}条)", expanded=True):
                pathways = data.get("pathways", [])
                if pathways:
                    for i, pw in enumerate(pathways[:8]):
                        st.markdown(f"""
                        **{i+1}. {pw.get('name', 'N/A')}**  
                        KEGG ID: `{pw.get('id', '')}`  
                        [查看通路图]({pw.get('url', '#')})
                        """)
                        if i < len(pathways) - 1:
                            st.divider()
                else:
                    st.info("未找到相关通路信息")
        
        elif skill == "disease_association" and data.get("success"):
            with st.expander(f"🏥 疾病关联 (共{data.get('total_associations', 0)}项)", expanded=True):
                associations = data.get("associations", [])
                if associations:
                    for assoc in associations:
                        confidence_color = {
                            "high": "🟢",
                            "medium": "🟡",
                            "low": "🟠"
                        }.get(assoc.get("confidence", "low"), "⚪")
                        
                        st.markdown(f"""
                        {confidence_color} **{assoc.get('disease_category', 'N/A')}**  
                        文献支持: {assoc.get('evidence_count', 0)} 篇  
                        置信度: {assoc.get('confidence', 'unknown').upper()}
                        """)
                        st.divider()
                else:
                    st.info("未找到疾病关联信息")
        
        elif skill == "insight_generation" and data.get("success"):
            st.markdown('<div class="insight-box">', unsafe_allow_html=True)
            st.markdown("### 💡 AI研究洞察与建议")
            st.markdown(data.get("insight", "暂无建议"))
            st.markdown('</div>', unsafe_allow_html=True)
    
    # 重新分析按钮
    st.divider()
    if st.button("🔄 进行新的分析", use_container_width=True):
        reset_gene_analysis()
        st.rerun()


def render_literature_search():
    """渲染文献检索页面"""
    st.markdown('<div class="main-header">📚 智能文献检索</div>', unsafe_allow_html=True)
    
    # 根据阶段显示不同内容
    if st.session_state.search_stage == 'input':
        render_search_input()
    elif st.session_state.search_stage == 'terms':
        render_search_terms()
    elif st.session_state.search_stage == 'searching':
        render_searching()
    elif st.session_state.search_stage == 'results':
        render_search_results()


def render_search_input():
    """渲染检索输入页面"""
    st.header("📝 输入您想调研的内容")
    
    # 检索配置
    with st.expander("⚙️ 检索配置", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            max_results = st.slider(
                "最大检索返回数量",
                min_value=5,
                max_value=200,
                value=st.session_state.search_config.max_results,
                step=5,
                help="设置从各数据源收集的最大文献数量（默认10篇）"
            )
            
            min_score = st.slider(
                "最低AI评分",
                min_value=5.0,
                max_value=9.0,
                value=st.session_state.search_config.min_score,
                step=0.5,
                help="只显示AI评分高于此值的文献"
            )
        
        with col2:
            only_published = st.checkbox(
                "只显示正式发表的文章",
                value=st.session_state.search_config.only_published,
                help="勾选后将排除预印本（arXiv, bioRxiv等）"
            )
            
            enable_ai_scoring = st.checkbox(
                "启用AI评分",
                value=st.session_state.search_config.enable_ai_scoring,
                help="使用AI对文献进行相关性和质量评分"
            )
            
            top_n = st.slider(
                "用于生成上下文的文献数量",
                min_value=3,
                max_value=20,
                value=min(st.session_state.search_config.top_n_for_context, max_results),
                help="选择评分最高的N篇文献生成研究上下文"
            )
        
        st.markdown("**数据源选择：**")
        
        # 检查Scopus是否可用
        scopus_available = has_elsevier_api_key()
        
        source_cols = st.columns(5)
        with source_cols[0]:
            use_ss = st.checkbox("Semantic Scholar", value=True)
        with source_cols[1]:
            use_pubmed = st.checkbox("PubMed", value=True)
        with source_cols[2]:
            use_arxiv = st.checkbox("arXiv", value=True)
        with source_cols[3]:
            use_biorxiv = st.checkbox("bioRxiv", value=True)
        with source_cols[4]:
            if scopus_available:
                use_scopus = st.checkbox("Scopus", value=False)
            else:
                use_scopus = st.checkbox("Scopus ⚠️", value=False, disabled=True,
                                        help="需要在API设置中配置Elsevier API Key")
        
        if not scopus_available:
            st.caption("💡 提示：要使用Scopus数据源，请在「API设置」中配置Elsevier API Key")
        
        # 更新配置
        st.session_state.search_config = SearchConfig(
            max_results=max_results,
            min_score=min_score,
            enable_ai_scoring=enable_ai_scoring,
            only_published=only_published,
            top_n_for_context=top_n,
            use_semantic_scholar=use_ss,
            use_pubmed=use_pubmed,
            use_arxiv=use_arxiv,
            use_biorxiv=use_biorxiv,
            use_scopus=use_scopus and scopus_available
        )
    
    st.divider()
    
    # 输入框
    search_query = st.text_area(
        "请输入您想要调研的研究主题：",
        value=st.session_state.search_query,
        height=100,
        placeholder="例如：深度学习在蛋白质结构预测中的应用"
    )
    
    # 示例
    st.markdown("**快速示例：**")
    example_cols = st.columns(3)
    with example_cols[0]:
        if st.button("单细胞AI分析"):
            st.session_state.search_query = "deep learning single cell RNA sequencing analysis"
            st.rerun()
    with example_cols[1]:
        if st.button("药物发现AI"):
            st.session_state.search_query = "artificial intelligence drug discovery and design"
            st.rerun()
    with example_cols[2]:
        if st.button("医学影像AI"):
            st.session_state.search_query = "deep learning medical imaging diagnosis"
            st.rerun()
    
    # 开始检索
    if st.button("🚀 开始检索", type="primary", use_container_width=True):
        if search_query.strip():
            st.session_state.search_query = search_query.strip()
            st.session_state.search_stage = 'terms'
            st.rerun()
        else:
            st.warning("请输入研究主题")


def render_search_terms():
    """渲染检索词生成页面 - 支持编辑、删除、添加"""
    st.header("🔍 AI生成检索词")
    
    # 如果还没有生成检索词，先生成
    if not st.session_state.search_terms:
        with st.spinner("AI正在分析您的研究主题并生成检索词..."):
            generator = SearchTermGenerator()
            
            def callback(msg):
                pass  # 静默
            
            terms = generator.generate_search_terms(
                st.session_state.search_query,
                callback=callback
            )
            st.session_state.search_terms = terms
            st.rerun()
    
    st.success(f"✅ AI已生成检索词，您可以编辑、删除或添加")
    
    st.markdown("**编辑检索词：** （可直接修改，删除行即可移除该检索词）")
    
    # 将检索词转换为可编辑的文本框
    current_terms = "\n".join(st.session_state.search_terms)
    edited_terms = st.text_area(
        "检索词列表（每行一个）：",
        value=current_terms,
        height=250,
        help="您可以直接编辑、删除或添加检索词，每行一个"
    )
    
    # 解析编辑后的检索词
    new_terms = [t.strip() for t in edited_terms.split('\n') if t.strip()]
    
    # 显示统计
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"📊 当前检索词数量：**{len(new_terms)}** 个")
    with col2:
        if len(new_terms) < 3:
            st.warning("⚠️ 建议至少保留3个检索词")
    
    st.divider()
    
    # 操作按钮
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("← 返回修改主题", use_container_width=True):
            st.session_state.search_stage = 'input'
            st.session_state.search_terms = []
            st.rerun()
    
    with col2:
        if st.button("🔄 重新生成", use_container_width=True):
            st.session_state.search_terms = []
            st.rerun()
    
    with col3:
        if st.button("开始检索 →", type="primary", use_container_width=True):
            if len(new_terms) > 0:
                st.session_state.search_terms = new_terms
                st.session_state.search_stage = 'searching'
                st.rerun()
            else:
                st.error("请至少保留一个检索词")


def render_searching():
    """渲染检索进行中页面"""
    st.header("🔄 正在检索中...")
    
    # 进度显示区域
    progress_container = st.empty()
    progress_bar = st.progress(0)
    log_container = st.empty()
    
    # 收集进度日志
    progress_logs = []
    
    def progress_callback(message):
        progress_logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
        log_container.markdown(
            '<div class="progress-text">' + 
            '<br>'.join(progress_logs[-10:]) + 
            '</div>',
            unsafe_allow_html=True
        )
    
    # 执行检索
    try:
        # 解析用户补充的检索词
        additional_terms = []
        if st.session_state.custom_terms:
            additional_terms = [
                term.strip() 
                for term in st.session_state.custom_terms.split('\n') 
                if term.strip()
            ]
        
        # 创建检索器
        searcher = LiteratureSearcher(st.session_state.search_config)
        
        # 执行检索
        papers, context = searcher.search(
            st.session_state.search_query,
            additional_terms=additional_terms,
            callback=progress_callback
        )
        
        progress_bar.progress(100)
        
        # 保存结果
        st.session_state.search_results = papers
        st.session_state.search_context = context
        st.session_state.search_stage = 'results'
        
        time.sleep(1)
        st.rerun()
        
    except Exception as e:
        st.error(f"检索出错: {str(e)}")
        if st.button("返回重试"):
            st.session_state.search_stage = 'input'
            st.rerun()


def render_search_results():
    """渲染检索结果页面 - 支持文献勾选"""
    papers = st.session_state.search_results
    
    # 初始化选择状态（默认全选）
    if not st.session_state.selected_papers:
        st.session_state.selected_papers = {p.title: True for p in papers}
    
    st.header(f"📊 检索结果 ({len(papers)} 篇文献)")
    
    # 统计信息
    selected_count = sum(1 for p in papers if st.session_state.selected_papers.get(p.title, True))
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("总文献数", len(papers))
    with col2:
        st.metric("已选中", f"{selected_count} 篇")
    with col3:
        avg_score = sum(p.ai_score for p in papers) / len(papers) if papers else 0
        st.metric("平均评分", f"{avg_score:.1f}")
    with col4:
        sources = set(p.source for p in papers)
        st.metric("数据源数", len(sources))
    
    st.divider()
    
    # 批量选择操作
    st.markdown("**📋 文献选择：** 勾选您想要用于后续分析的文献")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("✅ 全选", use_container_width=True):
            st.session_state.selected_papers = {p.title: True for p in papers}
            st.rerun()
    with col2:
        if st.button("❌ 全不选", use_container_width=True):
            st.session_state.selected_papers = {p.title: False for p in papers}
            st.rerun()
    with col3:
        if st.button("🔄 反选", use_container_width=True):
            st.session_state.selected_papers = {
                p.title: not st.session_state.selected_papers.get(p.title, True) 
                for p in papers
            }
            st.rerun()
    
    st.divider()
    
    # 筛选和排序
    col1, col2 = st.columns(2)
    with col1:
        sort_by = st.selectbox(
            "排序方式",
            ["AI评分（高到低）", "AI评分（低到高）", "发表日期（新到旧）", "引用数（高到低）"]
        )
    with col2:
        filter_source = st.multiselect(
            "筛选数据源",
            options=list(set(p.source for p in papers)),
            default=list(set(p.source for p in papers))
        )
    
    # 应用筛选和排序
    filtered_papers = [p for p in papers if p.source in filter_source]
    
    if sort_by == "AI评分（高到低）":
        filtered_papers.sort(key=lambda p: p.ai_score, reverse=True)
    elif sort_by == "AI评分（低到高）":
        filtered_papers.sort(key=lambda p: p.ai_score)
    elif sort_by == "发表日期（新到旧）":
        filtered_papers.sort(key=lambda p: p.published_date or "", reverse=True)
    elif sort_by == "引用数（高到低）":
        filtered_papers.sort(key=lambda p: p.citation_count, reverse=True)
    
    st.divider()
    
    # 文献列表（带勾选框）
    for i, paper in enumerate(filtered_papers):
        render_paper_card_with_checkbox(paper, i + 1)
    
    st.divider()
    
    # 显示选中的文献数量
    selected_papers = [p for p in papers if st.session_state.selected_papers.get(p.title, True)]
    st.info(f"📚 已选中 **{len(selected_papers)}** 篇文献用于后续分析")
    
    # 基于上下文的任务
    st.divider()
    st.header("💡 基于选中文献的后续任务")
    
    if len(selected_papers) == 0:
        st.warning("⚠️ 请至少选中一篇文献")
    else:
        # 根据选中的文献重新生成上下文
        task_input = st.text_area(
            "请输入您想要根据选中文献完成的任务：",
            placeholder="例如：请根据这些文献，总结深度学习在蛋白质结构预测领域的主要方法和发展趋势",
            height=100
        )
        
        if st.button("🚀 执行任务", type="primary"):
            if task_input.strip():
                with st.spinner("正在根据选中的文献生成上下文..."):
                    # 根据选中的文献重新生成上下文
                    from literature_searcher import LiteratureCompressor
                    compressor = LiteratureCompressor()
                    context = compressor.compress_for_context(
                        selected_papers, 
                        st.session_state.search_query,
                        max_papers=len(selected_papers)
                    )
                
                with st.spinner("AI正在分析文献并执行任务..."):
                    execute_context_task(task_input, context)
            else:
                st.warning("请输入任务描述")
    
    # 生成的上下文预览
    with st.expander("📄 查看选中文献的上下文", expanded=False):
        if selected_papers:
            from literature_searcher import LiteratureCompressor
            compressor = LiteratureCompressor()
            context = compressor.compress_for_context(
                selected_papers, 
                st.session_state.search_query,
                max_papers=len(selected_papers)
            )
            st.markdown(context)
        else:
            st.warning("没有选中任何文献")
    
    # 重新检索按钮
    st.divider()
    if st.button("🔄 进行新的检索", use_container_width=True):
        reset_literature_search()
        st.rerun()


def render_paper_card_with_checkbox(paper: Paper, index: int):
    """渲染带勾选框的文献卡片"""
    # 评分颜色
    if paper.ai_score >= 8:
        score_class = "score-high"
    elif paper.ai_score >= 7:
        score_class = "score-medium"
    else:
        score_class = "score-low"
    
    # 来源标签颜色
    source_class = {
        "PubMed": "source-pubmed",
        "arXiv": "source-arxiv",
        "bioRxiv": "source-biorxiv",
        "medRxiv": "source-biorxiv",
        "Scopus": "source-scopus",
        "Semantic Scholar": "source-ss"
    }.get(paper.source, "source-ss")
    
    # 使用列布局：勾选框 + 卡片内容
    col_check, col_content = st.columns([0.05, 0.95])
    
    with col_check:
        is_selected = st.checkbox(
            "",
            value=st.session_state.selected_papers.get(paper.title, True),
            key=f"paper_select_{index}_{paper.title[:20]}",
            label_visibility="collapsed"
        )
        st.session_state.selected_papers[paper.title] = is_selected
    
    with col_content:
        # 根据选中状态调整样式
        opacity = "1.0" if is_selected else "0.5"
        border_color = "#1976D2" if is_selected else "#ccc"
        
        st.markdown(f"""
        <div style="background: white; padding: 1rem; border-radius: 10px; 
                    box-shadow: 0 2px 6px rgba(0,0,0,0.1); margin: 0.5rem 0;
                    border-left: 4px solid {border_color}; opacity: {opacity};">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div style="flex: 1;">
                    <h4 style="margin: 0 0 0.5rem 0; color: #1565C0; font-size: 1rem;">{index}. {paper.title}</h4>
                    <p style="color: #666; font-size: 0.85rem; margin: 0.2rem 0;">
                        {', '.join(paper.authors[:3])}{'...' if len(paper.authors) > 3 else ''}
                    </p>
                </div>
                <div>
                    <span class="score-badge {score_class}">⭐ {paper.ai_score:.1f}</span>
                </div>
            </div>
            <div style="margin: 0.5rem 0;">
                <span class="source-tag {source_class}">{paper.source}</span>
                {f'<span style="color: #888; font-size: 0.8rem; margin-left: 0.5rem;">📅 {paper.published_date}</span>' if paper.published_date else ''}
                {f'<span style="color: #888; font-size: 0.8rem; margin-left: 0.5rem;">📖 引用: {paper.citation_count}</span>' if paper.citation_count else ''}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.expander("查看详情", expanded=False):
            st.markdown(f"**摘要：**\n{paper.abstract[:500]}...")
            
            if paper.ai_summary:
                st.markdown(f"**AI总结：**\n{paper.ai_summary}")
            
            if paper.relevance_reason:
                st.markdown(f"**评分理由：** {paper.relevance_reason}")
            
            if paper.url:
                st.markdown(f"[📎 查看原文]({paper.url})")
            
            if paper.doi:
                st.markdown(f"DOI: `{paper.doi}`")



def execute_context_task(task: str, context: str):
    """执行基于文献上下文的任务"""
    from api_config import get_client, get_model
    
    prompt = f"""请根据以下参考文献，完成用户的任务。

{context}

---

**用户任务：** {task}

**重要要求：**
1. 你的回答必须基于上述参考文献的内容
2. 在回答中必须明确引用具体文献，使用格式：[文献1]、[文献2] 等，或 (作者, 年份)
3. 每个重要观点都应标注其来源文献
4. 在回答末尾列出引用的文献清单
5. 使用中文回答

请提供详细、专业、有据可查的分析和回答。"""

    try:
        client = get_client()
        response = client.chat.completions.create(
            model=get_model(),
            messages=[
                {"role": "system", "content": "你是一位专业的生命科学研究助手，擅长文献分析和研究综述。你的回答必须基于提供的参考文献，并明确标注引用来源。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2500
        )
        
        result = response.choices[0].message.content
        
        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
        st.markdown("### 💡 AI分析结果（基于文献）")
        st.markdown(result)
        st.markdown('</div>', unsafe_allow_html=True)
        
    except Exception as e:
        st.error(f"执行任务出错: {str(e)}")


def render_settings():
    """渲染API设置页面"""
    st.markdown('<div class="main-header">⚙️ API设置</div>', unsafe_allow_html=True)
    
    st.markdown("""
    配置API以使用AI功能和数据源检索。
    """)
    
    config = st.session_state.api_config
    config_manager = get_config_manager()
    
    st.divider()
    
    # API配置表单
    with st.form("api_config_form"):
        st.subheader("🤖 DeepSeek API 配置")
        st.caption("用于AI评分、总结、检索词生成等功能")
        
        api_key = st.text_input(
            "API Key",
            value=config.api_key,
            type="password",
            help="以'sk-'开头的API密钥"
        )
        
        base_url = st.text_input(
            "Base URL",
            value=config.base_url,
            help="API服务地址，通常为https://api.deepseek.com"
        )
        
        model = st.selectbox(
            "模型选择",
            options=["deepseek-chat", "deepseek-reasoner"],
            index=0 if config.model == "deepseek-chat" else 1,
            help="deepseek-chat适用于一般对话，deepseek-reasoner适用于复杂推理"
        )
        
        st.divider()
        
        st.subheader("📚 Elsevier API 配置（可选）")
        st.caption("用于Scopus数据库检索，如不配置将跳过Scopus数据源")
        
        elsevier_api_key = st.text_input(
            "Elsevier API Key",
            value=config.elsevier_api_key,
            type="password",
            help="从 https://dev.elsevier.com/ 获取"
        )
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            save_button = st.form_submit_button("💾 保存配置", use_container_width=True)
        with col2:
            test_button = st.form_submit_button("🔌 测试连接", use_container_width=True)
        with col3:
            reset_button = st.form_submit_button("🔄 恢复默认", use_container_width=True)
    
    if save_button:
        new_config = APIConfig(
            api_key=api_key,
            base_url=base_url,
            model=model,
            elsevier_api_key=elsevier_api_key
        )
        
        valid, msg = new_config.validate()
        if valid:
            if config_manager.save_config(new_config):
                st.session_state.api_config = new_config
                st.success("✅ 配置已保存！")
            else:
                st.error("保存配置失败")
        else:
            st.error(f"配置无效: {msg}")
    
    if test_button:
        test_config = APIConfig(
            api_key=api_key,
            base_url=base_url,
            model=model,
            elsevier_api_key=elsevier_api_key
        )
        
        with st.spinner("正在测试DeepSeek连接..."):
            success, msg = test_config.test_connection()
            if success:
                st.success(f"✅ DeepSeek: {msg}")
            else:
                st.error(f"❌ DeepSeek: {msg}")
    
    if reset_button:
        default_config = config_manager.reset_to_default()
        st.session_state.api_config = default_config
        st.success("✅ 已恢复默认配置")
        st.rerun()
    
    st.divider()
    
    # 当前配置状态
    st.subheader("📊 当前配置状态")
    
    current_config = st.session_state.api_config
    elsevier_status = "✅ 已配置" if current_config.has_elsevier_key() else "❌ 未配置"
    st.markdown(f"""
    | 配置项 | 值 |
    |--------|-----|
    | DeepSeek API Key | `{current_config.api_key[:8]}...` |
    | DeepSeek Base URL | `{current_config.base_url}` |
    | 模型 | `{current_config.model}` |
    | Elsevier API Key | {elsevier_status} |
    """)
    
    # 使用说明
    with st.expander("📖 使用说明"):
        st.markdown("""
        ### DeepSeek API 调用方式
        
        ```python
        from openai import OpenAI

        client = OpenAI(
            api_key="your-api-key",
            base_url="https://api.deepseek.com"
        )

        response = client.chat.completions.create(
            model="deepseek-chat",  # 或 "deepseek-reasoner"
            messages=[
                {"role": "system", "content": "You are a helpful assistant"},
                {"role": "user", "content": "Hello"},
            ],
            stream=False
        )

        print(response.choices[0].message.content)
        ```
        
        ### 模型说明
        
        - **deepseek-chat**: 通用对话模型，响应速度快，适合一般任务
        - **deepseek-reasoner**: 推理增强模型，适合复杂分析任务
        """)


def main():
    """主函数"""
    init_session_state()
    
    # 渲染侧边栏
    render_sidebar()
    
    # 根据模式渲染主内容
    if st.session_state.mode == 'home':
        render_home()
    elif st.session_state.mode == 'gene_analysis':
        render_gene_analysis()
    elif st.session_state.mode == 'literature_search':
        render_literature_search()
    elif st.session_state.mode == 'settings':
        render_settings()


if __name__ == "__main__":
    main()
