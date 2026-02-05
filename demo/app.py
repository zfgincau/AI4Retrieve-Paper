"""
BioData Agent Demo - Streamlit 主程序
🧬 智能生物数据分析平台演示
"""

import streamlit as st
import json
import time
from planner import Planner, Orchestrator
from executor import Executor, Validator

# 页面配置
st.set_page_config(
    page_title="BioData Agent Demo",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS - 改进对比度
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #0D47A1;
        text-align: center;
        padding: 1.5rem;
        background: linear-gradient(135deg, #1976D2 0%, #42A5F5 100%);
        border-radius: 12px;
        margin-bottom: 2rem;
        color: white;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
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
    .task-pending { color: #757575; font-weight: bold; }
    .task-running { color: #F57C00; font-weight: bold; }
    .task-completed { color: #2E7D32; font-weight: bold; }
    .task-failed { color: #C62828; font-weight: bold; }
    .result-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        margin: 1.5rem 0;
        border: 1px solid #E0E0E0;
    }
    .insight-box {
        background: linear-gradient(135deg, #FFF8E1 0%, #FFECB3 100%);
        padding: 2rem;
        border-radius: 12px;
        border-left: 6px solid #F57C00;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        color: #E65100;
    }
    .skill-tag {
        display: inline-block;
        background: #E3F2FD;
        color: #0D47A1;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        margin: 0.2rem;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .data-box {
        background: #F5F5F5;
        padding: 1rem;
        border-radius: 8px;
        border-left: 3px solid #1976D2;
        margin: 0.5rem 0;
        font-family: monospace;
        font-size: 0.9rem;
        color: #212121;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """初始化Session State"""
    if 'stage' not in st.session_state:
        st.session_state.stage = 'input'  # input, planning, executing, completed
    if 'planner_result' not in st.session_state:
        st.session_state.planner_result = None
    if 'tasks' not in st.session_state:
        st.session_state.tasks = []
    if 'results' not in st.session_state:
        st.session_state.results = []
    if 'user_request' not in st.session_state:
        st.session_state.user_request = ""


def reset_state():
    """重置状态"""
    st.session_state.stage = 'input'
    st.session_state.planner_result = None
    st.session_state.tasks = []
    st.session_state.results = []
    st.session_state.user_request = ""


def main():
    init_session_state()
    
    # 标题
    st.markdown('<div class="main-header">🧬 BioData Agent Demo</div>', unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>智能生物数据分析平台 - 架构演示</p>", unsafe_allow_html=True)
    
    # 侧边栏 - 系统状态
    with st.sidebar:
        st.header("📊 系统状态")
        
        # 当前阶段指示器
        stages = ['🔵 输入', '🟡 规划', '🟠 执行', '🟢 完成']
        stage_map = {'input': 0, 'planning': 1, 'executing': 2, 'completed': 3}
        current_idx = stage_map.get(st.session_state.stage, 0)
        
        for i, stage in enumerate(stages):
            if i < current_idx:
                st.markdown(f"~~{stage}~~ ✅")
            elif i == current_idx:
                st.markdown(f"**→ {stage}**")
            else:
                st.markdown(f"{stage}")
        
        st.divider()
        
        # 重置按钮
        if st.button("🔄 重新开始", use_container_width=True):
            reset_state()
            st.rerun()
        
        st.divider()
        st.markdown("### 🏗️ 架构组件")
        st.markdown("""
        - **Planner**: 解析意图
        - **Orchestrator**: 任务编排
        - **Executor**: 任务执行
        - **Skills**: 技能调用
        - **Validator**: 结果验证
        """)
    
    # 主区域 - 改为上下布局
    st.header("📝 用户输入")
        
    # 输入区域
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
    
    # 分析结果区域（上下布局）
    st.header("📊 分析结果")
    # 根据阶段显示不同内容
    if st.session_state.stage == 'input':
        st.info("请在上方输入您的分析需求，然后点击「开始分析」按钮。")
        
        with st.expander("📖 系统介绍"):
            st.markdown("""
            **BioData Agent** 是一个智能生物数据分析平台，它能够：
            
            1. **理解需求**：通过AI解析您的自然语言请求
            2. **规划任务**：自动分解为可执行的子任务
            3. **调用工具**：查询基因数据库、搜索文献
            4. **生成洞察**：提供专业的研究建议
            
            **支持的分析类型**：
            - 🧬 基因信息查询 (NCBI Gene)
            - 🔬 生物学通路分析 (KEGG Pathway)
            - 🏥 疾病关联分析 (Literature Mining)
            - 📚 相关文献搜索 (PubMed)
            - 💡 AI研究洞察生成 (DeepSeek)
            """)
    
    elif st.session_state.stage == 'planning':
        st.subheader("📋 Planner 规划中...")
        
        with st.spinner("正在解析您的需求..."):
                # 调用Planner
                planner = Planner()
                result = planner.analyze(st.session_state.user_request)
                st.session_state.planner_result = result
                
                # 调用Orchestrator生成任务
                orchestrator = Orchestrator()
                tasks = orchestrator.plan(result.get("goals", []))
                st.session_state.tasks = tasks
                
                time.sleep(0.5)  # 模拟处理时间
        
        # 显示规划结果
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
        
        # 创建执行器
        executor = Executor()
        executor.set_user_request(st.session_state.user_request)
        
        # 任务状态显示
        task_status = {t['task_id']: 'pending' for t in st.session_state.tasks}
        status_container = st.container()
        
        # 执行任务
        results = []
        progress_bar = st.progress(0)
        
        for i, task in enumerate(st.session_state.tasks):
            task_id = task['task_id']
            
            # 更新状态显示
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
            
            # 执行任务
            with st.spinner(f"执行 {task_id}: {task['name']}..."):
                result = executor.execute_task(task)
                results.append(result)
                time.sleep(0.3)  # 模拟处理
            
            progress_bar.progress((i + 1) / len(st.session_state.tasks))
        
        st.session_state.results = results
        st.session_state.executor_context = executor.get_context()
        st.session_state.stage = 'completed'
        st.rerun()
    
    elif st.session_state.stage == 'completed':
        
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
            reset_state()
            st.rerun()


if __name__ == "__main__":
    main()
