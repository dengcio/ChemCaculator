import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import datetime

# 直接复用你现有的后端逻辑
from src.calculator import calculate_elements_mode, recalculate_with_actual, calculate_compounds_mode
from src.parser import parse_formula, calculate_molar_mass
from src import csv_export

st.set_page_config(page_title="材料配比与可视化分析系统", page_icon="🔬", layout="wide")

def init_session():
    """初始化 Streamlit 状态机，用于替代 Tkinter 的长生命周期变量"""
    if 'elem_results' not in st.session_state:
        st.session_state.elem_results = None
    if 'elem_correction' not in st.session_state:
        st.session_state.elem_correction = None
    if 'comp_precursors' not in st.session_state:
        st.session_state.comp_precursors = []
    if 'comp_results' not in st.session_state:
        st.session_state.comp_results = None

init_session()

def plot_mass_distribution(results_dict, title="质量分布 (wt%)"):
    """使用 Plotly 绘制质量占比交互式饼图"""
    df = pd.DataFrame(list(results_dict.items()), columns=['Component', 'Mass (g)'])
    fig = px.pie(df, values='Mass (g)', names='Component', title=title, hole=0.4,
                 color_discrete_sequence=px.colors.qualitative.Prism)
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig

def plot_correction_diff(original_dict, corrected_dict):
    """绘制修正前后的质量差异对比图"""
    components = list(original_dict.keys())
    target_masses = [original_dict[c] for c in components]
    actual_masses = [corrected_dict.get(c, 0) for c in components]
    
    fig = go.Figure(data=[
        go.Bar(name='目标质量 (Target)', x=components, y=target_masses, marker_color='#3498db'),
        go.Bar(name='修正/实际质量 (Corrected)', x=components, y=actual_masses, marker_color='#e74c3c')
    ])
    fig.update_layout(barmode='group', title="称量修正对比分析", yaxis_title="质量 (g)")
    return fig

# ==========================================
# UI 布局
# ==========================================
st.title("🔬 材料配比与可视化分析系统")
st.markdown("基于元素单质与前驱体化合物的化学计量比高精度计算。")

tab1, tab2 = st.tabs(["⚛️ 元素单质计算 (Element Mode)", "🧪 含化合物计算 (Compound Mode)"])

# ------------------------------------------
# Tab 1: 元素单质计算 (如 Tb0.3Dy0.7Fe2)
# ------------------------------------------
with tab1:
    col_input, col_vis = st.columns([1, 1.2], gap="large")
    
    with col_input:
        st.subheader("参数输入")
        formula = st.text_input("目标化学式 (Target Formula)", value="Tb0.3Dy0.7Fe2", key="elem_formula")
        
        composition = parse_formula(formula)
        if composition:
            elements = list(composition.keys())
            st.markdown("**输入已知质量的基准元素:**")
            
            # 使用表单进行计算触发
            with st.form("elem_calc_form"):
                base_col1, base_col2 = st.columns(2)
                base_element = base_col1.selectbox("基准元素", elements)
                base_mass = base_col2.number_input("设定质量 (g)", min_value=0.0001, value=5.0, format="%.4f")
                calc_submit = st.form_submit_button("执行理论计算", use_container_width=True)
                
            if calc_submit:
                results = calculate_elements_mode(formula, base_element, base_mass)
                if results:
                    st.session_state.elem_results = {
                        "formula": formula, "base": base_element, "mass": base_mass, "data": results
                    }
                    st.session_state.elem_correction = None # 重置修正状态
                else:
                    st.error("计算失败，请检查化学式或内置原子量表。")
            
            # 修正功能面板
            if st.session_state.elem_results:
                st.divider()
                st.subheader("⚖️ 称量修正")
                with st.form("elem_corr_form"):
                    corr_col1, corr_col2 = st.columns(2)
                    corr_element = corr_col1.selectbox("实际称量异常元素", elements, index=elements.index(base_element))
                    
                    # 默认填入理论质量供参考
                    target_mass = st.session_state.elem_results["data"][corr_element]
                    corr_mass = corr_col2.number_input("实际称量质量 (g)", value=target_mass, format="%.4f")
                    
                    corr_submit = st.form_submit_button("应用修正并重算全局", use_container_width=True)
                
                if corr_submit:
                    corr_results = recalculate_with_actual(formula, corr_element, corr_mass)
                    st.session_state.elem_correction = {
                        "base": corr_element, "mass": corr_mass, "data": corr_results
                    }

    with col_vis:
        if st.session_state.elem_results:
            st.subheader("数据可视化与结果")
            current_data = st.session_state.elem_correction["data"] if st.session_state.elem_correction else st.session_state.elem_results["data"]
            
            # 1. 绘制质量分布饼图
            fig_pie = plot_mass_distribution(current_data, title=f"{formula} 体系质量占比 (wt%)")
            st.plotly_chart(fig_pie, use_container_width=True)
            
            # 2. 如果存在修正，展示修正柱状图对比
            if st.session_state.elem_correction:
                fig_bar = plot_correction_diff(st.session_state.elem_results["data"], current_data)
                st.plotly_chart(fig_bar, use_container_width=True)
            
            # 3. 数据表格展示
            df_display = pd.DataFrame([
                {"元素": k, "质量 (g)": f"{v:.4f}"} for k, v in current_data.items()
            ])
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.metric("合成总质量", f"{sum(current_data.values()):.4f} g")

# ------------------------------------------
# Tab 2: 含化合物计算 (如 BaFeS 体系)
# ------------------------------------------
with tab2:
    col_c_input, col_c_vis = st.columns([1, 1.2], gap="large")
    
    with col_c_input:
        st.subheader("反应体系配置")
        target_comp = st.text_input("目标产物 (Target)", value="BaFeS", key="comp_target")
        
        # 动态添加前驱体
        prec_col1, prec_col2 = st.columns([3, 1])
        new_prec = prec_col1.text_input("前驱体原料 (如 BaS)")
        if prec_col2.button("添加", use_container_width=True) and new_prec:
            if parse_formula(new_prec) and new_prec not in st.session_state.comp_precursors:
                st.session_state.comp_precursors.append(new_prec)
        
        if st.session_state.comp_precursors:
            st.write("当前原料列表:")
            for p in st.session_state.comp_precursors:
                st.code(p)
            if st.button("清空原料列表"):
                st.session_state.comp_precursors = []
                st.rerun()
                
            st.divider()
            with st.form("comp_calc_form"):
                k_idx = st.selectbox("选择已知原料", range(len(st.session_state.comp_precursors)), 
                                     format_func=lambda i: st.session_state.comp_precursors[i])
                k_mass = st.number_input("已知质量 (g)", min_value=0.0001, value=2.0, format="%.4f")
                if st.form_submit_button("执行矩阵配平计算", use_container_width=True):
                    res, err = calculate_compounds_mode(target_comp, st.session_state.comp_precursors, k_idx, k_mass)
                    if err:
                        st.error(err)
                    else:
                        st.session_state.comp_results = res
    
    with col_c_vis:
        if st.session_state.comp_results:
            st.subheader("前驱体质量分配")
            fig_comp_pie = plot_mass_distribution(st.session_state.comp_results, title="前驱体质量占比 (wt%)")
            st.plotly_chart(fig_comp_pie, use_container_width=True)
            
            df_comp = pd.DataFrame([
                {"原料": k, "所需质量 (g)": f"{v:.4f}"} for k, v in st.session_state.comp_results.items()
            ])
            st.dataframe(df_comp, use_container_width=True, hide_index=True)
            st.metric("前驱体总质量", f"{sum(st.session_state.comp_results.values()):.4f} g")
#------------------
# 帮助 模块
#------------------
with st.sidebar:
    st.divider()
    with st.expander("❓ 使用帮助 (Help)"):
        st.markdown("""
        **操作步骤：**
        1. **设定总重**：在上方输入框设定你计划熔炼的合金总质量（单位：g）。
        2. **选择模式**：
           - *元素模式*：输入化学式如 `Tb0.3Dy0.7Fe2`。
           - *化合物模式*：添加前驱体如 `BaS`, `Fe`。
        3. **实时修正**：如果你某一个元素称多了（手抖），在“修正功能”输入实际值，系统会自动重算其他配比，保住化学计量比。
        4. **导出数据**：点击“导出”生成 `ins_.csv`，可直接用于实验记录本。
        """)