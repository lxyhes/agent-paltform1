"""
Streamlit主应用
"""
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from factor_miner.factor_generator import FactorGenerator
from factor_miner.genetic_miner import GeneticFactorMiner
import warnings
warnings.filterwarnings('ignore')

# 设置页面配置
st.set_page_config(
    page_title="FactorHub - 量化因子分析平台",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 导入模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 使用安全导入
from imports import (
    safe_import, DEFAULT_CONFIG, logger,
    AKShareDataProvider, DataPreprocessor, FactorLibrary, FactorCalculator,
    CustomFactorManager, FactorAnalyzer, PortfolioAnalyzer, Backtester,
    FactorStrategy, FactorGenerator, GeneticFactorMiner
)

def main():
    """主函数"""
    st.title("📈 Jamin--量化因子分析系统")
    st.markdown("---")

    # 侧边栏导航
    st.sidebar.title("功能导航")
    page = st.sidebar.selectbox(
        "选择功能模块",
        [
            "📊 数据管理",
            "🔧 因子管理",
            "📈 因子分析",
            "🎯 策略回测",
            "⚡ 因子挖掘",
            "📋 系统概览"
        ]
    )

    # 初始化session state
    if 'data' not in st.session_state:
        st.session_state.data = pd.DataFrame()
    if 'factors' not in st.session_state:
        st.session_state.factors = pd.DataFrame()
    if 'analysis_results' not in st.session_state:
        st.session_state.analysis_results = {}
    if 'backtest_results' not in st.session_state:
        st.session_state.backtest_results = {}

    # 页面路由
    if page == "📊 数据管理":
        data_management_page()
    elif page == "🔧 因子管理":
        factor_management_page()
    elif page == "📈 因子分析":
        factor_analysis_page()
    elif page == "🎯 策略回测":
        backtest_page()
    elif page == "⚡ 因子挖掘":
        factor_mining_page()
    elif page == "📋 系统概览":
        overview_page()


def data_management_page():
    """数据管理页面 - 优化版 (Mysql优先)"""
    st.header("📊 数据管理")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("数据获取配置")

        # 1. 基础配置
        stock_pool = st.selectbox("选择股票池", ["沪深300", "中证500", "创业板", "自定义"], index=0)

        # 初始化 DataProvider
        data_provider = AKShareDataProvider()

        # 确定股票列表
        if stock_pool == "自定义":
            custom_symbols = st.text_area("输入股票代码（每行一个）", "000001\n600000")
            symbols = [s.strip() for s in custom_symbols.split('\n') if s.strip()]
        else:
            pool_map = {"沪深300": "hs300", "中证500": "zz500", "创业板": "cyb"}
            with st.spinner("正在获取股票池成分股..."):
                symbols = data_provider.get_stock_pool(pool_map.get(stock_pool, "hs300"))
            st.caption(f"当前股票池包含 {len(symbols)} 只股票")

        # 日期选择
        c1, c2 = st.columns(2)
        start_date = c1.date_input("开始日期", datetime(2020, 1, 1))
        end_date = c2.date_input("结束日期", datetime.now())

        st.markdown("---")
        st.subheader("数据操作流程")

        # === 步骤 1: 检查本地状态 ===
        st.markdown("#### 步骤 1: 检查本地数据库")
        if st.button("🔍 检查本地数据状态", use_container_width=True):
            status = data_provider.check_local_status(symbols)
            st.session_state['db_status'] = status  # 存入session以便后续判断

            if status.get('has_data', 0) > 0:
                st.info(f"""
                **本地数据库状态**:
                - 覆盖股票: {status['has_data']} / {status['total']}
                - 数据范围: {status['min_date']} 至 **{status['max_date']}**
                - 缺失/未覆盖数: {status.get('missing_count', 0)}
                """)
            else:
                st.warning("本地数据库暂无该股票池数据，请执行更新。")

        # 获取状态缓存
        db_status = st.session_state.get('db_status', {})
        db_max_date = db_status.get('db_latest_date')  # datetime.date object or None

        # === 步骤 2: 增量更新 ===
        st.markdown("#### 步骤 2: 数据同步 (AKShare)")

        need_update = False
        update_msg = "数据库已是最新，无需更新"

        # 判断逻辑：如果数据库为空，或者数据库最新日期 < 用户选择的结束日期
        if not db_max_date:
            need_update = True
            update_msg = "⚠️ 本地无数据，需要全量下载"
        else:
            # 确保类型兼容 (db_max_date 可能是 datetime.date 或 datetime.datetime)
            db_date_val = db_max_date.date() if isinstance(db_max_date, datetime) else db_max_date

            if db_date_val < end_date:
                need_update = True
                update_msg = f"⚠️ 本地数据滞后 ({db_date_val})，需要更新至 {end_date}"
            else:
                update_msg = "✅ 本地数据已覆盖所选日期，可直接加载"

        st.caption(update_msg)

        # 只有需要更新时才高亮按钮
        btn_type = "primary" if need_update else "secondary"

        if st.button("☁️ 同步/更新数据 (增量)", type=btn_type, disabled=not need_update, use_container_width=True):
            progress_bar = st.progress(0)
            status_text = st.empty()

            def update_callback(pct, msg):
                progress_bar.progress(pct)
                status_text.text(msg)

            with st.spinner("正在从 AKShare 同步数据..."):
                count = data_provider.batch_sync_data(symbols, update_callback)
                st.success(f"同步完成！共更新 {count} 只股票数据。")
                # 刷新状态
                st.session_state['db_status'] = data_provider.check_local_status(symbols)
                # 刷新页面以更新按钮状态
                st.rerun()

        # === 步骤 3: 从本地加载 ===
        st.markdown("#### 步骤 3: 加载数据")

        # 只有当本地有数据时才允许点击
        load_disabled = (not db_status.get('has_data'))

        if st.button("💾 从本地数据库加载", type="primary", disabled=load_disabled, use_container_width=True):
            with st.spinner("正在从 MySQL 读取数据..."):
                # 使用高速读取接口
                df = data_provider.fast_load_local_data(
                    symbols,
                    start_date.strftime('%Y-%m-%d'),
                    end_date.strftime('%Y-%m-%d')
                )

                if not df.empty:
                    # 数据预处理
                    preprocessor = DataPreprocessor()
                    processed_data = preprocessor.preprocess_pipeline(df)
                    st.session_state.data = processed_data

                    st.success(f"✅ 加载成功！共 {len(processed_data)} 条记录 (内存读取)")
                else:
                    st.error("❌ 未查询到数据，请检查日期范围或先执行同步。")

    with col2:
        st.subheader("当前数据概览")
        if not st.session_state.data.empty:
            st.success("✅ 数据已加载至内存")
            summary = {
                "记录数": f"{len(st.session_state.data):,}",
                "股票数": st.session_state.data['symbol'].nunique(),
                "日期范围": f"{st.session_state.data['date'].min().date()} 至 {st.session_state.data['date'].max().date()}",
            }
            for key, value in summary.items():
                st.metric(key, value)

            with st.expander("查看前10行"):
                st.dataframe(st.session_state.data.head(10))
        else:
            st.info("尚未加载数据")
            st.markdown("请按左侧步骤操作：\n1. 检查 \n2. 更新 \n3. 加载")

# def data_management_page():
#     """数据管理页面"""
#     st.header("📊 数据管理")
#
#     col1, col2 = st.columns([2, 1])
#
#     with col1:
#         st.subheader("数据获取配置")
#
#         # 数据获取参数
#         # market = st.selectbox("选择市场", ["全部", "沪市", "深市"], index=0)
#         stock_pool = st.selectbox("选择股票池", ["沪深300", "中证500", "创业板", "自定义"], index=0)
#         # 初始化 DataProvider
#         data_provider = AKShareDataProvider()
#
#         if stock_pool == "自定义":
#             custom_symbols = st.text_area("输入股票代码（每行一个）", "000001\n000002\n600036")
#             symbols = [s.strip() for s in custom_symbols.split('\n') if s.strip()]
#         else:
#             symbols = None
#
#         start_date = st.date_input("开始日期", datetime(2020, 1, 1))
#         end_date = st.date_input("结束日期", datetime(2023, 12, 31))
#
#         frequency = st.selectbox("数据频率", ["日线", "周线"], index=0)
#         adjust_type = st.selectbox("复权类型", ["前复权", "后复权", "不复权"], index=0)
#
#         # 数据获取按钮
#         if st.button("🚀 获取数据", type="primary"):
#             with st.spinner("正在获取数据..."):
#                 try:
#                     # 数据提供者
#                     data_provider = AKShareDataProvider()
#
#                     if stock_pool == "自定义" and symbols:
#                         stock_list = pd.DataFrame({'symbol': symbols})
#                     else:
#                         pool_map = {"沪深300": "hs300", "中证500": "zz500", "创业板": "cyb"}
#                         stock_symbols = data_provider.get_stock_pool(pool_map.get(stock_pool, "hs300"))
#                         stock_list = pd.DataFrame({'symbol': stock_symbols})
#
#                     # 获取数据
#                     progress_bar = st.progress(0)
#                     progress_text = st.empty()
#
#                     def progress_callback(progress, symbol):
#                         progress_bar.progress(progress)
#                         progress_text.text(f"正在获取: {symbol}")
#
#                     data = data_provider.get_multiple_stocks_data(
#                         stock_list['symbol'].tolist(),
#                         start_date.strftime('%Y-%m-%d'),
#                         end_date.strftime('%Y-%m-%d'),
#                         'qfq',  # 简化处理
#                         progress_callback
#                     )
#
#                     if not data.empty:
#                         # 数据预处理
#                         preprocessor = DataPreprocessor()
#                         processed_data = preprocessor.preprocess_pipeline(data)
#
#                         st.session_state.data = processed_data
#                         st.success(f"✅ 数据获取成功！共 {len(processed_data)} 条记录")
#                         progress_text.text("数据获取完成！")
#                     else:
#                         st.error("❌ 数据获取失败")
#
#                 except Exception as e:
#                     st.error(f"❌ 获取数据时发生错误: {str(e)}")
#
#     with col2:
#         st.subheader("数据概览")
#         if not st.session_state.data.empty:
#             # 数据摘要
#             summary = {
#                 "记录数": f"{len(st.session_state.data):,}",
#                 "股票数": st.session_state.data['symbol'].nunique(),
#                 "日期范围": f"{st.session_state.data['date'].min().date()} 至 {st.session_state.data['date'].max().date()}",
#                 "缺失值": st.session_state.data.isnull().sum().sum()
#             }
#
#             for key, value in summary.items():
#                 st.metric(key, value)
#             # 数据预览
#             st.subheader("数据预览")
#             st.dataframe(st.session_state.data.head(10))
#         else:
#             st.info("📝 请先获取数据")

def factor_management_page():
    """因子管理页面"""
    st.header("🔧 因子管理")

    if st.session_state.data.empty:
        st.warning("⚠️ 请先在数据管理页面获取数据")
        return

    tab1, tab2, tab3 = st.tabs(["🏛️ 预置因子库", "✍️ 自定义因子", "⚙️ 批量计算任务"])
    # 初始化组件
    factor_lib = FactorLibrary()
    calculator = FactorCalculator()
    categories = factor_lib.get_factor_categories()

    # --- Tab 1: 预置因子库 (支持动态一键计算) ---
    with tab1:
        # 类别选择
        selected_category = st.selectbox("筛选因子类别", ["全部"] + categories)

        # 动态确定计算范围
        if selected_category == "全部":
            target_factors = factor_lib.get_all_factor_names()
            button_label = "🚀 一键计算所有预置因子"
        else:
            # 仅获取属于当前类别的因子键名
            cat_info = factor_lib.list_factors(selected_category)
            target_factors = list(cat_info.keys())
            button_label = f"🚀 一键计算 {selected_category.upper()} 类因子"

        # 渲染一键计算按钮
        if st.button(button_label, type="primary", use_container_width=True):
            if not target_factors:
                st.warning(f"类别 {selected_category} 下暂无可用因子")
            else:
                with st.spinner(f"正在计算 {len(target_factors)} 个因子..."):
                    try:
                        # 执行批量并行计算
                        result = calculator.calculate_multiple_factors(
                            target_factors,
                            st.session_state.data,
                            parallel=True
                        )

                        if not result.empty:
                            for f_name in target_factors:
                                if f_name in result.columns:
                                    st.session_state.factors[f_name] = result[f_name]
                            st.success(f"✅ 已完成 {selected_category} 类别下 {len(target_factors)} 个因子的计算！")
                            st.balloons()
                    except Exception as e:
                        st.error(f"❌ 计算失败: {str(e)}")

        st.markdown("---")

        # 展示当前类别下的因子详情
        factors_info = factor_lib.list_factors(None if selected_category == "全部" else selected_category)
        if factors_info:
            cols = st.columns(2)
            for idx, (f_key, info) in enumerate(factors_info.items()):
                with cols[idx % 2]:
                    with st.expander(f"🔍 {f_key} - {info['name']}"):
                        st.write(f"**描述**: {info['description']}")
                        if st.button(f"单独计算 {f_key}", key=f"single_{f_key}"):
                            res = calculator.calculate_single_factor(f_key, st.session_state.data)
                            if not res.empty:
                                st.session_state.factors[f_key] = res[f_key]
                                st.success(f"{f_key} 计算完成")
    with tab2:
        st.subheader("自定义因子")

        custom_manager = CustomFactorManager()

        factor_name = st.text_input("因子名称")
        factor_description = st.text_area("因子描述")
        factor_category = st.text_input("因子类别", value="custom")

        st.subheader("因子代码")
        factor_code = st.text_area(
            "输入Python代码",
            height=200,
            placeholder="""def calculate_factor(data):
    # 计算因子值
    # data: 包含股票数据的DataFrame
    # 返回: 因子值的Series

    # 示例：计算收盘价的5日移动平均
    return data.groupby('symbol')['close'].transform(lambda x: x.rolling(5).mean())"""
        )

        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 保存因子"):
                if factor_name and factor_code:
                    try:
                        success = custom_manager.add_factor_from_code(
                            factor_name, factor_description, factor_category, factor_code
                        )
                        if success:
                            st.success(f"✅ 因子 {factor_name} 保存成功")
                        else:
                            st.error("❌ 因子保存失败")
                    except Exception as e:
                        st.error(f"❌ 保存因子时发生错误: {str(e)}")
                else:
                    st.error("❌ 请填写因子名称和代码")

        with col2:
            if st.button("📤 上传CSV文件"):
                st.file_uploader("选择CSV文件", type=['csv'])

        # 显示已保存的自定义因子
        st.subheader("已保存的自定义因子")
        custom_factors = custom_manager.list_factors()

        if custom_factors:
            for factor in custom_factors:
                with st.expander(f"{factor.name} ({factor.category})"):
                    st.write(f"描述: {factor.description}")
                    st.write(f"创建时间: {factor.created_at}")
                    st.write(f"版本: {factor.version}")
                    st.code(factor.code, language='python')

    with tab3:
        st.subheader("🎯 批量因子计算 (网格布局)")
        selected_to_calc = []

        # 分类别渲染网格
        for cat in categories:
            st.markdown(f"#### 📂 {cat.upper()}")
            cat_factors = factor_lib.list_factors(cat)

            # 每行4个因子的网格布局
            f_keys = list(cat_factors.keys())
            for i in range(0, len(f_keys), 4):
                row_keys = f_keys[i:i + 4]
                cols = st.columns(4)
                for j, f_key in enumerate(row_keys):
                    with cols[j]:
                        if st.checkbox(f_key, key=f"grid_{f_key}", help=cat_factors[f_key]['description']):
                            selected_to_calc.append(f_key)
            st.markdown("---")

        # 底部操作栏
        col_run, col_clear = st.columns([1, 1])
        with col_run:
            if st.button("🧮 执行勾选计算", use_container_width=True, type="primary"):
                if selected_to_calc:
                    with st.spinner(f"正在计算 {len(selected_to_calc)} 个因子..."):
                        result = calculator.calculate_multiple_factors(selected_to_calc, st.session_state.data)
                        for f in selected_to_calc:
                            if f in result.columns:
                                st.session_state.factors[f] = result[f]
                        st.success("计算完成")
                else:
                    st.warning("请先勾选因子")

        with col_clear:
            if st.button("🗑️ 清空所有结果", use_container_width=True):
                st.session_state.factors = pd.DataFrame()
                st.rerun()

        # --- 重要：保留并优化计算结果展示 ---
        if not st.session_state.factors.empty:
            st.markdown("### 📊 计算结果概览")
            # 获取所有已计算的因子列
            computed_factors = [c for c in st.session_state.factors.columns if
                                c not in st.session_state.data.columns]

            if computed_factors:
                # 1. 核心描述统计表格
                st.dataframe(st.session_state.factors[computed_factors].describe().T, use_container_width=True)

                # 2. 因子缺失情况可视化
                missing_info = st.session_state.factors[computed_factors].isnull().mean() * 100
                if any(missing_info > 0):
                    st.warning(
                        f"注意：部分因子存在缺失值。最大缺失率: {missing_info.max():.2f}% ({missing_info.idxmax()})")

                # 3. 结果预览
                with st.expander("📝 查看因子详细数值 (前10行)"):
                    st.dataframe(st.session_state.factors[computed_factors].head(10))
            else:
                st.info("数据已加载，但尚未提取出有效的因子列。")
        else:
            st.info("💡 尚未计算任何因子。请从上方勾选并点击“执行勾选计算”，或在一键计算中执行。")


def factor_analysis_page():
    """优化后的因子分析页面：分类单选网格布局 (修复不显示问题)"""
    st.header("📈 因子分析")

    # --- 1. 基础检查 ---
    if st.session_state.data.empty:
        st.warning("⚠️ 请先在数据管理页面获取数据")
        return

    # 获取已计算的因子列表
    computed_factors = [col for col in st.session_state.factors.columns
                        if col not in st.session_state.data.columns]

    if not computed_factors:
        st.warning("⚠️ 尚未计算任何因子，请前往“因子管理”页面执行计算")
        return

    # --- 2. 核心修改：分类单选网格布局 ---
    st.subheader("🎯 选择分析对象")

    factor_lib = FactorLibrary()
    # 初始化选择状态，默认选择第一个因子
    if 'selected_analysis_factor' not in st.session_state:
        st.session_state.selected_analysis_factor = computed_factors[0]

    # 获取分类映射
    categories = factor_lib.get_factor_categories()
    if "custom" not in categories:
        categories.append("custom")

    # 建立因子名到类别的映射
    cat_mapping = {}
    for f_name in computed_factors:
        cat_mapping[f_name] = factor_lib._get_factor_category(f_name)

    # 渲染分类选择网格
    with st.container(border=True):
        for cat in categories:
            # 过滤属于当前类别的因子
            cat_factors = [f for f in computed_factors if cat_mapping.get(f) == cat]
            if not cat_factors:
                continue

            st.markdown(f"**📂 {cat.upper()}**")

            # 每行 5 个因子的网格
            cols_per_row = 5
            for i in range(0, len(cat_factors), cols_per_row):
                row_factors = cat_factors[i: i + cols_per_row]
                cols = st.columns(cols_per_row)

                for j, f_name in enumerate(row_factors):
                    with cols[j]:
                        is_active = (st.session_state.selected_analysis_factor == f_name)
                        # 点击按钮切换选中因子并触发页面重绘
                        if st.button(
                                f"📊 {f_name}",
                                key=f"anal_btn_{f_name}",
                                use_container_width=True,
                                type="primary" if is_active else "secondary"
                        ):
                            st.session_state.selected_analysis_factor = f_name
                            st.rerun()
            st.markdown("---")

    # --- 3. 结果分析区（完整保留并确保显示） ---
    selected_factor = st.session_state.selected_analysis_factor

    if selected_factor:
        st.info(f"当前分析因子: **{selected_factor}**")

        # 准备数据
        analysis_data = st.session_state.data.copy()
        analysis_data[selected_factor] = st.session_state.factors[selected_factor]

        # 确保计算了收益率
        if 'return_1d' not in analysis_data.columns:
            analysis_data['return_1d'] = analysis_data.groupby('symbol')['close'].pct_change()

        # 实例化分析器
        analyzer = FactorAnalyzer()
        tab1, tab2, tab3, tab4 = st.tabs(["IC分析", "分层收益", "换手率", "稳定性"])

        with tab1:
            st.subheader("IC分析")

            method = st.selectbox("IC计算方法", ["spearman", "pearson"])
            rolling_window = st.slider("滚动窗口", 20, 120, 60)

            if st.button("📊 执行IC分析"):
                with st.spinner("正在执行IC分析..."):
                    try:
                        ic_results = analyzer.calculate_ic_analysis(
                            analysis_data, selected_factor, 'return_1d', method, rolling_window
                        )

                        if 'error' not in ic_results:
                            # 显示IC统计
                            col1, col2, col3, col4 = st.columns(4)
                            col1.metric("IC均值", f"{ic_results['ic_mean']:.4f}")
                            col2.metric("IR值", f"{ic_results['ir']:.4f}")
                            col3.metric("IC胜率", f"{ic_results['ic_win_rate']:.2%}")
                            col4.metric("IC标准差", f"{ic_results['ic_std']:.4f}")

                            # IC序列图
                            if 'ic_series' in ic_results:
                                fig = go.Figure()
                                fig.add_trace(go.Scatter(
                                    x=ic_results['ic_series'].index,
                                    y=ic_results['ic_series'].values,
                                    mode='lines+markers',
                                    name='IC值'
                                ))
                                fig.add_hline(y=0, line_dash="dash", line_color="red")
                                fig.update_layout(
                                    title=f"{selected_factor} IC序列",
                                    xaxis_title="日期",
                                    yaxis_title="IC值"
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.error("❌ IC分析失败")
                    except Exception as e:
                        st.error(f"❌ IC分析时发生错误: {str(e)}")

        with tab2:
            st.subheader("分层收益分析")

            layers = st.slider("分层数量", 3, 10, 5)

            if st.button("📊 执行分层分析"):
                with st.spinner("正在执行分层分析..."):
                    try:
                        layer_results = analyzer.calculate_layered_returns(
                            analysis_data, selected_factor, 'return_1d', layers
                        )

                        if 'error' not in layer_results:
                            # 显示分层收益统计
                            summary = layer_results['summary']

                            # 创建表格显示各层收益
                            layer_data = []
                            for i in range(1, layers + 1):
                                layer_key = f'layer_{i}'
                                if layer_key in summary:
                                    layer_data.append({
                                        '分层': f'第{i}层',
                                        '累计收益': f"{summary[layer_key]['cumulative_return']:.2%}",
                                        '年化收益': f"{summary[layer_key]['mean_return']*252:.2%}",
                                        '夏普比率': f"{summary[layer_key]['sharpe']:.2f}",
                                        '胜率': f"{summary[layer_key]['win_rate']:.2%}"
                                    })

                            df_layers = pd.DataFrame(layer_data)
                            st.dataframe(df_layers)

                            # 分层收益曲线
                            layer_df = layer_results['layer_data']

                            fig = go.Figure()
                            for i in range(1, layers + 1):
                                layer_key = f'layer_{i}'
                                if layer_key in layer_df.columns:
                                    cum_returns = (1 + layer_df[layer_key]).cumprod()
                                    fig.add_trace(go.Scatter(
                                        x=layer_df['date'],
                                        y=cum_returns,
                                        mode='lines',
                                        name=f'第{i}层'
                                    ))

                            fig.update_layout(
                                title=f"{selected_factor} 分层收益曲线",
                                xaxis_title="日期",
                                yaxis_title="累计收益"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.error("❌ 分层分析失败")
                    except Exception as e:
                        st.error(f"❌ 分层分析时发生错误: {str(e)}")

        with tab3:
            st.subheader("换手率分析")

            top_percent = st.slider("头部比例", 0.05, 0.5, 0.2, 0.05)

            if st.button("📊 执行换手率分析"):
                with st.spinner("正在执行换手率分析..."):
                    try:
                        turnover_results = analyzer.calculate_turnover_analysis(
                            analysis_data, selected_factor, top_percent
                        )

                        if 'error' not in turnover_results:
                            # 显示换手率统计
                            col1, col2, col3 = st.columns(3)
                            col1.metric("平均换手率", f"{turnover_results['avg_turnover']:.2%}")
                            col2.metric("最大换手率", f"{turnover_results['max_turnover']:.2%}")
                            col3.metric("最小换手率", f"{turnover_results['min_turnover']:.2%}")

                            # 换手率时间序列
                            turnover_df = turnover_results['turnover_data']

                            fig = go.Figure()
                            fig.add_trace(go.Scatter(
                                x=turnover_df['date'],
                                y=turnover_df['turnover'],
                                mode='lines+markers',
                                name='换手率'
                            ))

                            fig.update_layout(
                                title=f"{selected_factor} 换手率时间序列",
                                xaxis_title="日期",
                                yaxis_title="换手率"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.error("❌ 换手率分析失败")
                    except Exception as e:
                        st.error(f"❌ 换手率分析时发生错误: {str(e)}")

        with tab4:
            st.subheader("稳定性分析")

            window = st.slider("分析窗口", 20, 120, 60)

            if st.button("📊 执行稳定性分析"):
                with st.spinner("正在执行稳定性分析..."):
                    try:
                        stability_results = analyzer.calculate_stability_analysis(
                            analysis_data, selected_factor, window
                        )

                        if 'error' not in stability_results:
                            # 显示稳定性统计
                            stability_metrics = stability_results['stability_metrics']

                            col1, col2, col3 = st.columns(3)
                            col1.metric("均值变异系数", f"{stability_metrics['mean_cv']:.4f}")
                            col2.metric("标准差变异系数", f"{stability_metrics['std_cv']:.4f}")
                            col3.metric("极差变异系数", f"{stability_metrics['range_cv']:.4f}")

                            # 因子值分布时间序列
                            daily_stats = stability_results['daily_stats']

                            fig = make_subplots(
                                rows=2, cols=1,
                                subplot_titles=['因子值均值', '因子值标准差'],
                                vertical_spacing=0.1
                            )

                            fig.add_trace(go.Scatter(
                                x=daily_stats['date'],
                                y=daily_stats['mean'],
                                mode='lines',
                                name='均值'
                            ), row=1, col=1)

                            fig.add_trace(go.Scatter(
                                x=daily_stats['date'],
                                y=daily_stats['std'],
                                mode='lines',
                                name='标准差'
                            ), row=2, col=1)

                            fig.update_layout(
                                title=f"{selected_factor} 稳定性分析",
                                height=600
                            )
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.error("❌ 稳定性分析失败")
                    except Exception as e:
                        st.error(f"❌ 稳定性分析时发生错误: {str(e)}")


def backtest_page():
    """
    策略回测页面
    功能：配置回测参数、执行回测、展示绩效指标与净值曲线、导出回测报告。
    修复：解决了导出时界面重置的问题，实现了基于内存的 Excel 文件下载。
    """
    st.header("🎯 策略回测")

    # --- 1. 基础数据检查 ---
    if 'data' not in st.session_state or st.session_state.data.empty:
        st.warning("⚠️ 请先在数据管理页面获取数据")
        return

    if 'factors' not in st.session_state or st.session_state.factors.empty:
        st.warning("⚠️ 请先在因子管理页面计算因子")
        return

    # --- 2. 回测配置区域 ---
    with st.expander("⚙️ 回测参数配置", expanded=True):
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("策略设置")
            # 筛选可用的因子列（排除原始行情列）
            available_factors = [col for col in st.session_state.factors.columns
                                 if col not in st.session_state.data.columns]

            if not available_factors:
                st.error("未检测到有效因子，请重新计算")
                return

            selected_factors = st.multiselect(
                "选择核心因子",
                available_factors,
                default=available_factors[:1] if available_factors else None,
                help="选择用于构建策略的因子，支持多因子合成"
            )

            strategy_type = st.selectbox("策略逻辑", ["因子多头策略", "因子多空策略", "Top-Bottom对冲"])

            # 动态参数配置
            c_p1, c_p2 = st.columns(2)
            top_percent = c_p1.slider("多头比例 (Top %)", 0.05, 0.5, 0.2, 0.05)
            bottom_percent = 0.2
            long_only = True

            if strategy_type == "因子多空策略":
                bottom_percent = c_p2.slider("空头比例 (Bottom %)", 0.05, 0.5, 0.2, 0.05)
                long_only = False
            elif strategy_type == "Top-Bottom对冲":
                bottom_percent = top_percent
                long_only = False
                st.caption("ℹ️ 买入排名靠前股票，卖出排名靠后股票，保持资金中性")

        with col2:
            st.subheader("回测环境")
            # 自动获取数据的时间范围作为默认值
            min_date = st.session_state.data['date'].min().to_pydatetime()
            max_date = st.session_state.data['date'].max().to_pydatetime()

            start_date = st.date_input("开始日期", min_date, min_value=min_date, max_value=max_date)
            end_date = st.date_input("结束日期", max_date, min_value=min_date, max_value=max_date)

            initial_capital = st.number_input("初始资金", value=1000000, step=100000, format="%d")

            c_e1, c_e2, c_e3 = st.columns(3)
            commission = c_e1.number_input("手续费", value=0.0003, format="%.4f", step=0.0001)
            slippage = c_e2.number_input("滑点", value=0.0010, format="%.4f", step=0.0001)
            rebalance_freq = c_e3.selectbox("调仓频率", ["月度", "周度", "日度"], index=0)

    # --- 3. 执行回测逻辑 ---
    # 按钮点击仅负责计算数据并存入 session_state
    if st.button("🚀 开始回测", type="primary", use_container_width=True):
        if not selected_factors:
            st.warning("⚠️ 请至少选择一个因子进行回测")
        else:
            with st.spinner("正在执行回测计算..."):
                try:
                    # 3.1 准备回测数据：合并行情与因子
                    backtest_data = st.session_state.data.copy()

                    # 确保因子数据对齐
                    for f in selected_factors:
                        if f in st.session_state.factors.columns:
                            backtest_data[f] = st.session_state.factors[f]

                    # 确保包含收益率用于计算
                    if 'return_1d' not in backtest_data.columns:
                        backtest_data['return_1d'] = backtest_data.groupby('symbol')['close'].pct_change()

                    # 3.2 实例化策略
                    # 这里适配 FactorStrategy 的参数
                    strategy = FactorStrategy(
                        name=f"FactorStrategy_{'_'.join(selected_factors)}",
                        factor_names=selected_factors,
                        top_percent=top_percent,
                        bottom_percent=bottom_percent,
                        long_only=long_only
                    )

                    # 3.3 实例化回测引擎
                    backtester = Backtester(
                        initial_capital=initial_capital,
                        commission=commission,
                        slippage=slippage
                    )

                    # 频率映射
                    freq_map = {"月度": "monthly", "周度": "weekly", "日度": "daily"}

                    # 3.4 运行回测
                    results = backtester.run_backtest(
                        strategy=strategy,
                        data=backtest_data,
                        start_date=start_date.strftime('%Y-%m-%d'),
                        end_date=end_date.strftime('%Y-%m-%d'),
                        frequency=freq_map.get(rebalance_freq, "monthly")
                    )

                    # 3.5 处理结果
                    if 'error' not in results:
                        st.session_state.backtest_results = results
                        st.success("✅ 回测完成！")
                    else:
                        st.error(f"❌ 回测失败: {results['error']}")
                        st.session_state.backtest_results = None

                except Exception as e:
                    st.error(f"❌ 系统错误: {str(e)}")
                    st.session_state.backtest_results = None

    # --- 4. 结果展示区域 ---
    # 检查 session_state 是否有结果，确保刷新后内容保留
    if st.session_state.get('backtest_results'):
        st.markdown("---")
        results = st.session_state.backtest_results

        # 4.1 核心指标卡片
        st.subheader("📊 绩效概览")
        metrics = results['performance_metrics']

        # 使用 columns 布局指标，增加颜色标注
        m1, m2, m3, m4 = st.columns(4)

        total_ret = metrics['total_return']
        color_ret = "normal" if total_ret >= 0 else "off"
        m1.metric("累计收益率", f"{total_ret:.2%}", delta_color=color_ret)

        ann_ret = metrics['annual_return']
        m2.metric("年化收益率", f"{ann_ret:.2%}")

        sharpe = metrics['sharpe_ratio']
        m3.metric("夏普比率 (Sharpe)", f"{sharpe:.2f}")

        dd = metrics['max_drawdown']
        m4.metric("最大回撤", f"{dd:.2%}", delta_color="inverse")

        # 4.2 图表展示
        tab_chart, tab_data = st.tabs(["📈 净值走势", "📋 交易明细"])

        with tab_chart:
            if 'detailed_data' in results and 'portfolio_values' in results['detailed_data']:
                pv_df = results['detailed_data']['portfolio_values']

                # 绘制交互式图表
                fig = px.line(pv_df, x='date', y='value', title="策略账户净值曲线")
                fig.update_layout(xaxis_title="日期", yaxis_title="账户总权益")
                st.plotly_chart(fig, use_container_width=True)

                # 绘制回撤图（可选）
                pv_df['max_val'] = pv_df['value'].cummax()
                pv_df['drawdown'] = (pv_df['value'] - pv_df['max_val']) / pv_df['max_val']
                fig_dd = px.area(pv_df, x='date', y='drawdown', title="回撤走势")
                fig_dd.update_yaxes(tickformat=".1%")
                with st.expander("查看回撤详情"):
                    st.plotly_chart(fig_dd, use_container_width=True)

        with tab_data:
            if 'detailed_data' in results and 'trades' in results['detailed_data']:
                trades_df = results['detailed_data']['trades']
                if not trades_df.empty:
                    st.dataframe(trades_df, use_container_width=True)
                else:
                    st.info("回测期间无交易记录")

        # 4.3 结果导出 (核心修复部分)
        st.subheader("📥 报告导出")

        # 实例化一个临时的 Backtester 对象仅用于调用导出方法，无需重新运行回测
        # 这样避免了界面重置的问题
        exporter = Backtester()
        excel_bytes = exporter.export_results_to_bytes(results)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"Backtest_Result_{timestamp}.xlsx"

        # 使用 download_button 直接下载内存中的字节流
        st.download_button(
            label="📄 下载完整回测报告 (Excel)",
            data=excel_bytes,
            file_name=file_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True
        )


"""
Streamlit主应用
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import warnings

warnings.filterwarnings('ignore')

# 导入模块
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from imports import (
    safe_import, DEFAULT_CONFIG, logger,
    AKShareDataProvider, DataPreprocessor, FactorLibrary, FactorCalculator,
    CustomFactorManager, FactorAnalyzer, PortfolioAnalyzer, Backtester,
    FactorStrategy, FactorGenerator, GeneticFactorMiner
)


# ... (保持 main 函数及其他页面函数不变，仅替换 factor_mining_page) ...
# 请务必保留原文件中的 main(), data_management_page() 等其他函数代码
# 这里只提供 factor_mining_page 的完整替换代码

def factor_mining_page():
    """因子挖掘页面 - 修复版"""
    st.header("⚡ 因子挖掘")

    if 'data' not in st.session_state or st.session_state.data.empty:
        st.warning("⚠️ 请先在数据管理页面获取数据")
        return

    # 初始化 session_state 用于存储挖掘结果，防止交互时消失
    if 'mining_result_cache' not in st.session_state:
        st.session_state.mining_result_cache = None

    # 挖掘配置
    st.subheader("挖掘配置")
    col1, col2 = st.columns(2)
    with col1:
        mining_method = st.selectbox("挖掘方法", ["组合生成", "遗传算法"])
        if mining_method == "组合生成":
            max_complexity = st.slider("最大复杂度", 2, 5, 3)
            max_combinations = st.slider("最大组合数", 50, 500, 200)
            include_simple = st.checkbox("包含简单因子", value=True)
            include_combination = st.checkbox("包含组合因子", value=True)
            include_cross_sectional = st.checkbox("包含截面因子", value=True)
            include_technical = st.checkbox("包含技术因子", value=True)
        else:
            generations = st.slider("迭代代数", 10, 50, 20)
            population_size = st.slider("种群大小", 20, 100, 50)

    with col2:
        target_count = st.slider("目标因子数量", 5, 30, 10)
        return_period = st.selectbox("收益率周期(Target)", ["1日", "5日", "20日"], index=0)

    # 执行挖掘
    if st.button("🚀 开始因子挖掘", type="primary"):
        with st.spinner("正在进行因子挖掘..."):
            try:
                # 1. 准备数据与目标收益 (关键修复：使用未来收益率)
                mining_data = st.session_state.data.copy()
                days = int(''.join(filter(str.isdigit, return_period))) if any(
                    c.isdigit() for c in return_period) else 1

                # [关键修正] 计算未来 N 日收益率作为 Target，并 shift 回当前时间点
                # 这样 Factor(t) 对应的才是 Return(t+N)
                ret_col = f'future_return_{days}d'
                mining_data[ret_col] = mining_data.groupby('symbol')['close'].pct_change(days).shift(-days)
                returns = mining_data[ret_col]

                # 清理无效的 Target 数据（由于 shift 造成的末尾 NaN）
                valid_mask = returns.notna()
                mining_data = mining_data[valid_mask]
                returns = returns[valid_mask]

                final_factors = []  # 存储最终因子列表
                detailed_info = []  # 存储详细展示信息

                # ================= 组合生成 =================
                if mining_method == "组合生成":
                    generator = FactorGenerator()
                    generated_factors = generator.generate_all_factors(
                        mining_data,
                        include_simple=include_simple, include_combination=include_combination,
                        include_cross_sectional=include_cross_sectional, include_technical=include_technical,
                        max_complexity=max_complexity, max_combinations=max_combinations
                    )

                    if generated_factors:
                        # 评估
                        evaluation_results = generator.evaluate_factors(generated_factors, returns)

                        # 整理结果
                        top_factors = evaluation_results[:target_count]
                        for i, (name, score) in enumerate(top_factors):
                            # 保存因子值
                            st.session_state.factors[name] = generated_factors[name]

                            # 获取元数据用于展示
                            meta = generator.factor_metadata.get(name, {})
                            final_factors.append({'name': name, 'score': score})
                            detailed_info.append({
                                "rank": i + 1,
                                "name": name,
                                "type": meta.get("type", "组合因子"),
                                "formula": meta.get("formula", name),
                                "composition": meta.get("composition", "多因子"),
                                "fitness": score
                            })

                # ================= 遗传算法 =================
                elif mining_method == "遗传算法":
                    miner = GeneticFactorMiner(generations=generations, population_size=population_size)
                    mined_factors = miner.mine_factors(mining_data, returns, target_count)

                    for i, f in enumerate(mined_factors):
                        # 保存因子值
                        st.session_state.factors[f.name] = f.factor_values

                        final_factors.append({'name': f.name, 'score': f.fitness})
                        detailed_info.append({
                            "rank": i + 1,
                            "name": f.name,
                            "type": f.factor_type,
                            "formula": f.expression,
                            "composition": "量价数据+算子树",
                            "fitness": f.fitness
                        })

                # 将结果存入 Session Cache
                st.session_state.mining_result_cache = {
                    "method": mining_method,
                    "factors": final_factors,
                    "details": detailed_info,
                    "count": len(final_factors)
                }

                if not final_factors:
                    st.warning("⚠️ 挖掘完成，但未找到有效因子。这可能是因为数据量太少或目标收益率波动过低。")

            except Exception as e:
                st.error(f"❌ 错误: {str(e)}")
                # 出错时清空缓存
                st.session_state.mining_result_cache = None

    # --- 结果展示区域 (从 Session 中读取，保证持久显示) ---
    result_cache = st.session_state.get('mining_result_cache')

    if result_cache and result_cache["count"] > 0:
        st.success(f"✅ 成功挖掘并筛选出 {result_cache['count']} 个有效因子")

        # [原有功能部分：表格 + 图表]
        st.subheader("📊 挖掘结果概览")
        results_df = pd.DataFrame(result_cache["factors"])
        results_df.columns = ['因子名称', '有效性(IC)']

        c1, c2 = st.columns([1, 2])
        with c1:
            st.dataframe(results_df, use_container_width=True, height=400)
        with c2:
            fig = go.Figure(data=[go.Bar(
                x=results_df['因子名称'],
                y=results_df['有效性(IC)'],
                marker_color='#4CAF50'
            )])
            fig.update_layout(title="因子有效性(IC)排名", xaxis_title="因子名称", yaxis_title="IC值")
            st.plotly_chart(fig, use_container_width=True)

        st.info("💡 提示：以上因子已自动添加到因子库，可前往【因子分析】页面进行深入回测。")

        # ================= [新增功能: 详细展示] =================
        st.markdown("---")
        st.subheader("📋 挖掘因子详细报告")

        # 准备数据
        details = result_cache["details"]

        tab1, tab2 = st.tabs(["📊 因子画像列表", "🔍 计算逻辑透视"])

        with tab1:
            # 构造适合展示的 DataFrame
            df_display = pd.DataFrame(details)
            st.dataframe(
                df_display[['rank', 'name', 'type', 'fitness', 'formula']],
                column_config={
                    "rank": st.column_config.NumberColumn("排名", format="#%d", width="small"),
                    "name": "因子名称",
                    "type": st.column_config.TextColumn("类型", width="small"),
                    "fitness": st.column_config.ProgressColumn(
                        "有效性(IC)", min_value=0, max_value=1, format="%.4f"
                    ),
                    "formula": "计算逻辑"
                },
                use_container_width=True,
                hide_index=True
            )

        with tab2:
            # 使用 Expander 展示详细卡片
            for item in details:
                # 标题显示关键信息
                label = f"No.{item['rank']} | {item['name']} | IC: {item['fitness']:.4f}"
                with st.expander(label):
                    c1, c2 = st.columns([1, 2])
                    with c1:
                        st.markdown(f"**🏷️ 因子类型:** `{item['type']}`")
                        st.markdown(f"**🧱 数据组成:** {item['composition']}")
                        st.metric("IC Score", f"{item['fitness']:.4f}")
                    with c2:
                        st.markdown("**📐 计算公式 / 表达式:**")
                        st.code(item['formula'], language="python" if "def" in str(item['formula']) else "text")
                        if "genetic" in str(item['type']):
                            st.caption("注：这是由遗传算法进化生成的S-表达式，表示因子树的结构。")
        # ========================================================
# def factor_mining_page():
#     """因子挖掘页面"""
#     st.header("⚡ 因子挖掘")
#
#     if 'data' not in st.session_state or st.session_state.data.empty:
#         st.warning("⚠️ 请先在数据管理页面获取数据")
#         return
#
#     # # 初始化 session_state 用于存储挖掘结果，防止刷新丢失
#     # if 'mining_results' not in st.session_state:
#     #     st.session_state.mining_results = []
#     #
#     # if 'mining_results_detail' not in st.session_state:
#     #     st.session_state.mining_results_detail = []
#     #
#     # # 初始化结果存储 (用于持久化展示)
#     # if 'mining_results_display' not in st.session_state:
#     #     st.session_state.mining_results_display = []
#
#     # 挖掘配置
#     st.subheader("挖掘配置")
#
#     col1, col2 = st.columns(2)
#
#     with col1:
#         mining_method = st.selectbox("挖掘方法", ["组合生成", "遗传算法", "随机森林"])
#
#         if mining_method == "组合生成":
#             max_complexity = st.slider("最大复杂度", 2, 5, 3)
#             max_combinations = st.slider("最大组合数", 50, 500, 200)
#             include_simple = st.checkbox("包含简单因子", value=True)
#             include_combination = st.checkbox("包含组合因子", value=True)
#             include_cross_sectional = st.checkbox("包含截面因子", value=True)
#             include_technical = st.checkbox("包含技术因子", value=True)
#
#         elif mining_method == "遗传算法":
#             population_size = st.slider("种群大小", 20, 100, 50)
#             generations = st.slider("迭代代数", 10, 50, 20)
#             mutation_rate = st.slider("变异率", 0.05, 0.3, 0.1)
#             crossover_rate = st.slider("交叉率", 0.5, 0.9, 0.7)
#
#     with col2:
#         target_count = st.slider("目标因子数量", 5, 30, 10)
#         evaluation_method = st.selectbox("评估方法", ["IC值", "夏普比率", "信息比率"])
#
#         # 收益率数据
#         st.subheader("收益率配置")
#         return_period = st.selectbox("收益率周期", ["1日", "5日", "20日"], index=0)
#
#     # 执行挖掘
#     if st.button("🚀 开始因子挖掘", type="primary"):
#         with st.spinner("正在进行因子挖掘..."):
#             try:
#                 # 准备数据
#                 mining_data = st.session_state.data.copy()
#                 # 安全处理中文周期字符串
#                 try:
#                     # 清理字符串，移除所有非数字字符
#                     import re
#                     period_str = re.sub(r'[^\d]', '', return_period)
#                     # if not period_str:
#                     #     raise ValueError(f"无法从收益率周期中提取数字: {return_period}")
#                     period_days = int(period_str)
#                     # st.info(f"解析收益率周期: {return_period} -> {period_days}天")
#                 except:
#                     period_days = 1
#
#                 return_col = f'return_{period_days}d'
#                 mining_data[return_col] = mining_data.groupby('symbol')['close'].pct_change(period_days)
#                 #returns = mining_data[return_col]
#
#                 if mining_method == "组合生成":
#                     generator = FactorGenerator()
#
#                     # 生成因子
#                     with st.spinner("正在生成因子..."):
#                         generated_factors = generator.generate_all_factors(
#                             mining_data,
#                             include_simple=include_simple,
#                             include_combination=include_combination,
#                             include_cross_sectional=include_cross_sectional,
#                             include_technical=include_technical,
#                             max_complexity=max_complexity,
#                             max_combinations=max_combinations
#                         )
#
#                     if generated_factors:
#                         st.success(f"✅ 生成了 {len(generated_factors)} 个因子")
#
#                         # 评估因子
#                         with st.spinner("正在评估因子有效性..."):
#                             returns = mining_data[return_col]
#                             evaluation_results = generator.evaluate_factors(
#                                 generated_factors, returns, evaluation_method.lower()
#                             )
#
#                         if evaluation_results:
#                             st.subheader("📊 挖掘结果")
#
#                             # [原有功能 2: 简单表格]
#                             results_df = pd.DataFrame(evaluation_results, columns=['因子名称', '有效性'])
#                             st.dataframe(results_df.head(target_count))
#
#                             # [原有功能 3: 图表]
#                             fig = go.Figure(data=[
#                                 go.Bar(x=results_df['因子名称'][:target_count],
#                                        y=results_df['有效性'][:target_count])
#                             ])
#                             fig.update_layout(title=f"前{target_count}个因子有效性排名", xaxis_title="因子名称",
#                                               yaxis_title="有效性")
#                             st.plotly_chart(fig, use_container_width=True)
#
#                             # [原有功能 4: 添加到因子库]
#                             top_factors = evaluation_results[:target_count]
#                             for factor_name, score in top_factors:
#                                 if factor_name in generated_factors:
#                                     st.session_state.factors[factor_name] = generated_factors[factor_name]
#                             st.success(f"✅ 已将前{target_count}个因子添加到因子库")
#
#                             # ================= [新增功能: 详细展示] =================
#                             st.markdown("---")
#                             st.subheader("📋 挖掘因子详细报告")
#
#                             # 准备详细数据
#                             detailed_list = []
#                             for i, (name, score) in enumerate(top_factors):
#                                 meta = generator.factor_metadata.get(name, {})
#                                 detailed_list.append({
#                                     "rank": i + 1,
#                                     "name": name,
#                                     "type": meta.get("type", "组合因子"),
#                                     "formula": meta.get("formula", name),
#                                     "composition": meta.get("composition", "多因子"),
#                                     "fitness": score
#                                 })
#
#                             # 渲染 Tab
#                             tab1, tab2 = st.tabs(["📊 因子排名概览", "🔍 计算逻辑详情"])
#
#                             with tab1:
#                                 df_detail = pd.DataFrame(detailed_list)
#                                 st.dataframe(
#                                     df_detail[['rank', 'name', 'type', 'fitness']],
#                                     column_config={
#                                         "rank": "排名",
#                                         "name": "因子名称",
#                                         "type": "类型",
#                                         "fitness": st.column_config.ProgressColumn(
#                                             "有效性(IC)", min_value=0, max_value=1, format="%.4f"
#                                         )
#                                     },
#                                     use_container_width=True,
#                                     hide_index=True
#                                 )
#
#                             with tab2:
#                                 for item in detailed_list:
#                                     with st.expander(f"No.{item['rank']} {item['name']} (IC: {item['fitness']:.4f})"):
#                                         c1, c2 = st.columns(2)
#                                         with c1:
#                                             st.markdown(f"**🏷️ 类型:** `{item['type']}`")
#                                             st.markdown(f"**🧱 组成:** {item['composition']}")
#                                         with c2:
#                                             st.markdown("**📐 公式:**")
#                                             st.code(item['formula'])
#                             # ========================================================
#
#                         else:
#                             st.warning("⚠️ 没有找到有效的因子")
#                     else:
#                         st.warning("⚠️ 没有生成任何因子")
#                     #     if evaluation_results:
#                     #         # 显示结果
#                     #         st.subheader("📊 挖掘结果")
#                     #
#                     #         # 结果表格
#                     #         results_df = pd.DataFrame(evaluation_results, columns=['因子名称', '有效性'])
#                     #         st.dataframe(results_df.head(target_count))
#                     #
#                     #         # 可视化
#                     #         fig = go.Figure(data=[
#                     #             go.Bar(x=results_df['因子名称'][:target_count],
#                     #                  y=results_df['有效性'][:target_count])
#                     #         ])
#                     #         fig.update_layout(
#                     #             title=f"前{target_count}个因子有效性排名",
#                     #             xaxis_title="因子名称",
#                     #             yaxis_title="有效性"
#                     #         )
#                     #         st.plotly_chart(fig, use_container_width=True)
#                     #
#                     #         # 添加优质因子到session state
#                     #         top_factors = evaluation_results[:target_count]
#                     #         for factor_name, score in top_factors:
#                     #             if factor_name in generated_factors:
#                     #                 st.session_state.factors[factor_name] = generated_factors[factor_name]
#                     #
#                     #         # 保存结果用于详细展示 (Added)
#                     #         mining_results = []
#                     #         for i, (name, score) in enumerate(evaluation_results):
#                     #             metadata = generator.factor_metadata.get(name, {})
#                     #             mining_results.append({
#                     #                 'rank': i + 1,
#                     #                 'name': name,
#                     #                 'type': metadata.get('type', '组合因子'),
#                     #                 'formula': metadata.get('formula', '由算子合成'),
#                     #                 'composition': metadata.get('composition', '量价数据'),
#                     #
#                     #                 'fitness': score,
#                     #                 'generation': 0
#                     #             })
#                     #         st.session_state.mining_results = mining_results
#                     #         st.success(f"✅ 已将前{target_count}个因子添加到因子库")
#                     #
#                     #         # [新增] 构建详细结果数据并存入 session_state
#                     #         details = []
#                     #         top_factors_list = evaluation_results[:target_count]
#                     #         for rank, (name, score) in enumerate(top_factors_list):
#                     #             meta = generator.factor_metadata.get(name, {})
#                     #             details.append({
#                     #                 "排名": rank + 1,
#                     #                 "因子名称": name,
#                     #                 "因子类型": meta.get("type", "未知类型"),
#                     #                 "计算公式": meta.get("formula", name),
#                     #                 "数据组成": meta.get("composition", "未知"),
#                     #                 "有效性(IC)": score
#                     #             })
#                     #         st.session_state.mining_results_detail = details
#                     #
#                     #     else:
#                     #         st.warning("⚠️ 没有找到有效的因子")
#                     # else:
#                     #     st.warning("⚠️ 没有生成任何因子")
#
#                 elif mining_method == "遗传算法":
#                     miner = GeneticFactorMiner(
#                         population_size=population_size,
#                         generations=generations,
#                         mutation_rate=mutation_rate,
#                         crossover_rate=crossover_rate
#                     )
#
#                     # 执行挖掘
#                     with st.spinner("正在进行遗传算法挖掘..."):
#                         returns = mining_data[return_col]
#                         mined_factors = miner.mine_factors(mining_data, returns, target_count)
#
#                     if mined_factors:
#                         st.success(f"✅ 挖掘完成，获得 {len(mined_factors)} 个优质因子")
#
#                         # 显示结果
#                         st.subheader("📊 挖掘结果")
#
#                         results_data = []
#                         mining_results_detailed = []  # List to save to session state
#                         for i, factor in enumerate(mined_factors):
#                             results_data.append({
#                                 '排名': i + 1,
#                                 '因子名称': factor.name,
#                                 '表达式': factor.expression,
#                                 '适应度': f"{factor.fitness:.4f}",
#                                 '代数': factor.generation
#                             })
#
#                         mining_results_detailed.append({
#                             'rank': i + 1,
#                             'name': factor.name,
#                             'type': "遗传进化因子",
#                             'formula': factor.expression,
#                             'composition': "原始量价+算子树",
#                             'fitness': factor.fitness
#                         })
#                         st.session_state.mining_results = mining_results_detailed
#
#                         results_df = pd.DataFrame(results_data)
#                         st.dataframe(results_df)
#
#                         # 可视化适应度分布
#                         fig = go.Figure(data=[
#                             go.Bar(x=[f.name for f in mined_factors],
#                                  y=[f.fitness for f in mined_factors])
#                         ])
#                         fig.update_layout(
#                             title="挖掘因子适应度分布",
#                             xaxis_title="因子名称",
#                             yaxis_title="适应度"
#                         )
#                         st.plotly_chart(fig, use_container_width=True)
#
#                         for factor in mined_factors:
#                             st.session_state.factors[factor.name] = factor.factor_values
#                         st.success("✅ 已将挖掘的因子添加到因子库")
#
#                         # ================= [新增功能: 详细展示] =================
#                         st.markdown("---")
#                         st.subheader("📋 挖掘因子详细报告")
#
#                         tab1, tab2 = st.tabs(["📊 因子排名概览", "🔍 计算逻辑详情"])
#
#                         with tab1:
#                             genetic_details = []
#                             for i, f in enumerate(mined_factors):
#                                 genetic_details.append({
#                                     "rank": i + 1, "name": f.name, "type": f.factor_type, "fitness": f.fitness,
#                                     "formula": f.expression
#                                 })
#                             df_gen = pd.DataFrame(genetic_details)
#                             st.dataframe(
#                                 df_gen[['rank', 'name', 'type', 'fitness']],
#                                 column_config={
#                                     "fitness": st.column_config.ProgressColumn("有效性", format="%.4f")
#                                 },
#                                 use_container_width=True, hide_index=True
#                             )
#
#                         with tab2:
#                             for i, f in enumerate(mined_factors):
#                                 with st.expander(f"No.{i + 1} {f.name} (IC: {f.fitness:.4f})"):
#                                     st.code(f.expression, language="python")
#                         # ========================================================
#                     else:
#                         st.warning("⚠️ 挖掘失败，没有找到有效因子")
#             except Exception as e:
#                 st.error(f"❌ 因子挖掘时发生错误: {str(e)}")
#
#     if st.session_state.mining_results:
#         st.markdown("---")
#         st.subheader("📋 挖掘因子详细报告")
#
#         # 1. 使用 Tabs 分类展示
#         tab_list, tab_detail = st.tabs(["📊 排名概览", "🔍 计算逻辑详情"])
#
#         with tab_list:
#             df_results = pd.DataFrame(st.session_state.mining_results)
#             st.dataframe(
#                 df_results[['rank', 'name', 'type', 'fitness']],
#                 column_config={
#                     "rank": "排名",
#                     "name": "因子标识",
#                     "type": "因子类型",
#                     "fitness": st.column_config.ProgressColumn("有效性(IC)", min_value=0, max_value=1)
#                 },
#                 use_container_width=True,
#                 hide_index=True
#             )
#
#         with tab_detail:
#             # 2. 详细解析每个因子的组成
#             for f in st.session_state.mining_results[:10]:  # 展示前10名
#                 with st.expander(f"因子详情: {f['name']} (Rank {f['rank']})"):
#                     c1, c2 = st.columns(2)
#                     with c1:
#                         st.write(f"**因子类型:** :blue[{f['type']}]")
#                         st.write(f"**数据组成:** {f['composition']}")
#                     with c2:
#                         st.write(f"**适应度得分:** {f['fitness']:.4f}")
#
#                     st.info(f"**计算方式 (公式):**\n\n `{f['formula']}`")
#
#                     # 模拟计算逻辑解析
#                     if "ma" in f['formula'].lower():
#                         st.caption("注：该因子包含移动平均逻辑，反映了价格/成交量的趋势特征。")
#                     if "rank" in f['formula'].lower():
#                         st.caption("注：该因子包含截面排名逻辑，消除了量纲影响，反映相对强弱。")
#
#     # [新增] 页面底部显示详细信息区域
#     if st.session_state.mining_results_detail:
#         st.markdown("---")
#         st.subheader("📋 因子详细画像")
#
#         # 创建两个选项卡：列表模式 和 详情模式
#         tab_list, tab_card = st.tabs(["📊 因子列表", "🔍 详细透视"])
#
#         with tab_list:
#             df_detail = pd.DataFrame(st.session_state.mining_results_detail)
#             st.dataframe(
#                 df_detail,
#                 column_config={
#                     "有效性(IC)": st.column_config.ProgressColumn(
#                         "有效性(IC)",
#                         help="因子的信息系数(IC)绝对值",
#                         format="%.4f",
#                         min_value=0,
#                         max_value=1,
#                     ),
#                 },
#                 use_container_width=True,
#                 hide_index=True
#             )
#
#         with tab_card:
#             # 使用 Expander 展示每个因子的详细卡片
#             for item in st.session_state.mining_results_detail:
#                 with st.expander(f"No.{item['排名']} {item['因子名称']} (IC: {item['有效性(IC)']:.4f})"):
#                     c1, c2 = st.columns(2)
#                     with c1:
#                         st.markdown(f"**🏷️ 类型:** `{item['因子类型']}`")
#                         st.markdown(f"**🧱 组成:** {item['数据组成']}")
#                     with c2:
#                         st.markdown(f"**📐 表达式:**")
#                         st.code(item['计算公式'], language="python" if mining_method == "组合生成" else "text")
#
#                     # 简单的解释性文字
#                     if "ma" in str(item['计算公式']).lower():
#                         st.caption("ℹ️ 该因子包含均线逻辑，可能捕捉了趋势特征。")
#                     if "rank" in str(item['计算公式']).lower():
#                         st.caption("ℹ️ 该因子包含排名逻辑，属于截面类因子。")

def overview_page():
    """系统概览页面"""
    st.header("📋 系统概览")

    # 系统状态
    st.subheader("🔧 系统状态")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("数据状态", "✅ 已就绪" if not st.session_state.data.empty else "❌ 未加载")

    with col2:
        factor_count = len([col for col in st.session_state.factors.columns if col not in st.session_state.data.columns])
        st.metric("已计算因子", factor_count)

    with col3:
        analysis_count = len(st.session_state.analysis_results)
        st.metric("分析结果", analysis_count)

    with col4:
        backtest_count = len(st.session_state.backtest_results)
        st.metric("回测结果", backtest_count)

    # 数据概览
    if not st.session_state.data.empty:
        st.subheader("📊 数据概览")

        col1, col2 = st.columns(2)

        with col1:
            # 数据统计
            data_summary = {
                "记录数": f"{len(st.session_state.data):,}",
                "股票数": st.session_state.data['symbol'].nunique(),
                "交易日期数": st.session_state.data['date'].nunique(),
                "数据列数": len(st.session_state.data.columns)
            }

            for key, value in data_summary.items():
                st.metric(key, value)

        with col2:
            # 数据范围
            date_range = {
                "开始日期": st.session_state.data['date'].min().date(),
                "结束日期": st.session_state.data['date'].max().date(),
                "数据天数": (st.session_state.data['date'].max() - st.session_state.data['date'].min()).days
            }

            for key, value in date_range.items():
                st.metric(key, value if isinstance(value, str) else f"{value:,}")

    # 因子概览
    if not st.session_state.factors.empty:
        st.subheader("🔧 因子概览")

        factor_columns = [col for col in st.session_state.factors.columns if col not in st.session_state.data.columns]

        if factor_columns:
            # 因子统计
            factor_stats = st.session_state.factors[factor_columns].describe()
            st.dataframe(factor_stats)

    # 最近活动
    st.subheader("📈 最近活动")

    activities = []

    if not st.session_state.data.empty:
        activities.append({
            "时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "活动": f"加载了 {len(st.session_state.data):,} 条数据记录",
            "状态": "✅ 成功"
        })

    if factor_columns:
        activities.append({
            "时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "活动": f"计算了 {len(factor_columns)} 个因子",
            "状态": "✅ 成功"
        })

    if st.session_state.backtest_results:
        activities.append({
            "时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "活动": "完成了策略回测",
            "状态": "✅ 成功"
        })

    if activities:
        activities_df = pd.DataFrame(activities)
        st.dataframe(activities_df)

    # 使用说明
    st.subheader("📖 使用说明")

    with st.expander("🚀 快速开始"):
        st.markdown("""
        1. **数据管理**: 选择股票池和时间范围，获取市场数据
        2. **因子管理**: 计算预置因子或创建自定义因子
        3. **因子分析**: 分析因子的有效性、稳定性和收益特征
        4. **策略回测**: 基于因子构建投资策略并进行回测
        5. **因子挖掘**: 使用算法自动发现新的有效因子
        """)

    with st.expander("⚙️ 系统配置"):
        st.markdown("""
        - **数据源**: AKShare (实时市场数据)
        - **因子库**: 内置技术指标和基本面因子
        - **回测引擎**: 基于事件驱动的回测框架
        - **挖掘算法**: 遗传算法和组合生成方法
        - **可视化**: Plotly交互式图表
        """)

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "run":
        main()
    else:
        main()