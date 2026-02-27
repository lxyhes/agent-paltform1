"""
因子计算器
支持 MySQL 持久化存储与增量更新
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from multiprocessing import Pool, cpu_count
from concurrent.futures import ProcessPoolExecutor
import time
from sqlalchemy import create_engine, text, inspect
from datetime import datetime
import traceback

from utils.logger import logger
from utils.helpers import save_to_cache, load_from_cache
from utils.config import FACTORS_DIR
from .factor_lib import FactorLibrary
from .custom_factor import CustomFactorManager

# --- 关键修正：确保导入数据库连接字符串 ---
try:
    from utils.config import SQLALCHEMY_DATABASE_URI
except ImportError:
    # 如果导入失败，尝试直接构造或报错提示（防止 NameError）
    logger.error("从 utils.config 导入 SQLALCHEMY_DATABASE_URI 失败，请检查配置文件！")
    SQLALCHEMY_DATABASE_URI = None

class FactorCalculator:
    """因子计算器"""

    def __init__(self):
        self.logger = logger
        self.factor_lib = FactorLibrary()
        self.custom_manager = CustomFactorManager()
        self.cache_enabled = True
        self.parallel_enabled = True

        if not SQLALCHEMY_DATABASE_URI:
            raise ValueError("关键配置缺失: SQLALCHEMY_DATABASE_URI 未定义")

        # 初始化数据库连接
        try:
            self.engine = create_engine(SQLALCHEMY_DATABASE_URI)
        except Exception as e:
            self.logger.error(f"数据库连接失败: {str(e)}")
            raise

    # [新增方法] 生成表名
    def _get_table_name(self, factor_name: str) -> str:
        """生成合法的数据库表名"""
        clean_name = "".join(c for c in factor_name if c.isalnum() or c == '_')
        return f"factor_{clean_name}"

    # [新增方法] 检查并创建表
    def _ensure_table_exists(self, table_name: str):
        """检查并创建特定因子的数据表"""
        inspector = inspect(self.engine)
        if not inspector.has_table(table_name):
            try:
                with self.engine.connect() as conn:
                    # 每个因子独立建表，无需 factor_name 列
                    sql = text(f"""
                        CREATE TABLE IF NOT EXISTS `{table_name}` (
                            date DATE,
                            symbol VARCHAR(20),
                            value DOUBLE,
                            PRIMARY KEY (date, symbol),
                            INDEX idx_date (date),
                            INDEX idx_symbol (symbol)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                    """)
                    conn.execute(sql)
                    conn.commit()
                self.logger.info(f"自动创建因子表: {table_name}")
            except Exception as e:
                self.logger.error(f"创建表 {table_name} 失败: {e}")

    # [修改方法] 检查状态
    def _get_db_status(self, factor_name: str, symbol_list: List[str]) -> Optional[datetime]:
        """检查数据库中该因子的最新日期 (针对独立表)"""
        table_name = self._get_table_name(factor_name)

        # 检查表是否存在
        inspector = inspect(self.engine)
        if not inspector.has_table(table_name):
            return None

        # 查询该表的最新日期
        query = text(f"SELECT MAX(date) FROM `{table_name}`")

        try:
            with self.engine.connect() as conn:
                result = conn.execute(query).scalar()
                if result:
                    if isinstance(result, str):
                        return datetime.strptime(result, "%Y-%m-%d")
                    return datetime.combine(result, datetime.min.time()) if hasattr(result, 'year') else result
                return None
        except Exception as e:
            self.logger.error(f"检查因子 {factor_name} 状态失败: {e}")
            return None

    # [修改方法] 读取数据
    def _load_factor_from_db(self, factor_name: str, start_date: str, end_date: str,
                             symbols: List[str]) -> pd.DataFrame:
        """从独立表加载因子数据"""
        table_name = self._get_table_name(factor_name)

        try:
            inspector = inspect(self.engine)
            if not inspector.has_table(table_name):
                return pd.DataFrame()

            # 动态构建 SQL，读取独立表
            query = text(f"""
                SELECT date, symbol, value 
                FROM `{table_name}`
                WHERE date BETWEEN :start AND :end
                AND symbol IN :symbols
            """)

            df = pd.read_sql(query, self.engine, params={
                "start": start_date, "end": end_date, "symbols": symbols
            })

            if not df.empty:
                df['date'] = pd.to_datetime(df['date'])
                # 关键：将 value 列重命名为 factor_name，以保持与计算结果格式一致
                df = df.rename(columns={'value': factor_name})
                return df
            return pd.DataFrame()

        except Exception as e:
            # ... (保留原有的降级重试逻辑，注意将 SQL 中的表名改为 `{table_name}`) ...
            self.logger.warning(f"读取因子表 {table_name} 失败: {e}")
            return pd.DataFrame()

    def _save_factor_to_db(self, df: pd.DataFrame, factor_name: str):
        """将因子结果保存到数据库 (长表格式)"""
        if df.empty or factor_name not in df.columns:
            return

        table_name = self._get_table_name(factor_name)

        try:
            # 准备数据: 提取 date, symbol, value
            # 1. 确保表存在
            self._ensure_table_exists(table_name)

            # 2. 准备数据: 提取标准列 (date, symbol, value)
            save_df = df[['date', 'symbol', factor_name]].copy()
            save_df.columns = ['date', 'symbol', 'value']
            # [关键修复] 强制转换为 float，防止非数值混入
            save_df['value'] = pd.to_numeric(save_df['value'], errors='coerce')

            # 去除无效值
            save_df = save_df.dropna(subset=['value'])
            #save_df['factor_name'] = factor_name

            if save_df.empty:
                self.logger.warning(f"因子 {factor_name} 计算结果为空或全为NaN，跳过保存")
                return
            # 3. 写入数据库
            save_df.to_sql(table_name, self.engine, if_exists='append', index=False, chunksize=5000)
            self.logger.info(f"因子 {factor_name} -> 表 {table_name}: 新增 {len(save_df)} 条记录")

        except Exception as e:
            if "Duplicate entry" in str(e):
                self.logger.warning(f"表 {table_name} 存在重复主键，部分数据可能未写入(忽略)")
            else:
                self.logger.error(f"保存因子 {factor_name} 失败: {e}")

    def calculate_single_factor(self,
                                factor_name: str,
                                data: pd.DataFrame,
                                symbol_column: str = 'symbol',
                                date_column: str = 'date',
                                use_cache: bool = True) -> pd.DataFrame:
        """计算单个因子 (含数据库增量更新逻辑)"""
        try:
            if data.empty:
                return pd.DataFrame()

            # 统一日期格式
            data[date_column] = pd.to_datetime(data[date_column])
            current_max_date = data[date_column].max()
            current_min_date = data[date_column].min()
            target_symbols = data[symbol_column].unique().tolist()

            # 1. 检查数据库状态
            db_max_date = None
            if use_cache:
                db_max_date = self._get_db_status(factor_name, target_symbols)

            # 2. 判断是否需要计算
            # 情况 A: 数据库完全覆盖所需范围 -> 直接读取返回
            if use_cache and db_max_date and db_max_date >= current_max_date:
                self.logger.info(
                    f"⚡ [Cache Hit] 因子 {factor_name} (表 {self._get_table_name(factor_name)}) 数据已最新")
                cached_df = self._load_factor_from_db(
                    factor_name,
                    current_min_date.strftime('%Y-%m-%d'),
                    current_max_date.strftime('%Y-%m-%d'),
                    target_symbols
                )
                if not cached_df.empty:
                    return cached_df
                # 如果读取为空(可能symbol不一致)，则继续往下走去计算

            # 情况 B: 数据库滞后或无数据 -> 需要计算 (计算全部以保证窗口准确性，但只保存增量)
            self.logger.info(f"🔄 正在计算因子: {factor_name} ...")

            # 执行计算逻辑
            result = pd.DataFrame()
            if factor_name in self.factor_lib.factors:
                result = self.factor_lib.calculate_factor(
                    factor_name, data, symbol_column, date_column
                )
            elif factor_name in [f.name for f in self.custom_manager.list_factors()]:
                result = self.custom_manager.execute_factor(
                    factor_name, data, symbol_column, date_column
                )
            else:
                self.logger.error(f"因子不存在: {factor_name}")
                return pd.DataFrame()

            if result.empty:
                return pd.DataFrame()

            # 3. 增量保存到数据库
            if use_cache:
                if db_max_date:
                    # 仅保存日期晚于数据库最新日期的数据
                    new_data = result[result[date_column] > db_max_date]
                    if not new_data.empty:
                        self.logger.info(
                            f"检测到增量数据: {len(new_data)} 条 ({db_max_date.date()} -> {current_max_date.date()})")
                        self._save_factor_to_db(new_data, factor_name)
                    else:
                        self.logger.info(f"无新数据需要保存")
                else:
                    # 数据库无此因子，全量保存
                    self.logger.info(f"全量初始化因子数据到数据库")
                    self._save_factor_to_db(result, factor_name)

            return result

        except Exception as e:
            self.logger.error(f"计算因子{factor_name}失败: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return pd.DataFrame()

    def calculate_multiple_factors(self,
                                 factor_names: List[str],
                                 data: pd.DataFrame,
                                 symbol_column: str = 'symbol',
                                 date_column: str = 'date',
                                 use_cache: bool = True,
                                 parallel: bool = True) -> pd.DataFrame:
        """计算多个因子"""
        start_time = time.time()

        try:
            # 确保 data 的索引整洁
            if data.index.name == date_column:
                data = data.reset_index()

            if parallel and self.parallel_enabled and len(factor_names) > 1:
                # 并行计算
                result = self._calculate_factors_parallel(
                    factor_names, data, symbol_column, date_column, use_cache
                )
            else:
                # 串行计算
                result = data.copy()
                for i, factor_name in enumerate(factor_names):
                    # 进度日志
                    if len(factor_names) > 5 and i % 5 == 0:
                        self.logger.info(f"进度: {i}/{len(factor_names)} ...")

                    factor_df = self.calculate_single_factor(
                        factor_name, data, symbol_column, date_column, use_cache
                    )
                    if not factor_df.empty and factor_name in factor_df.columns:
                        # 确保对齐合并
                        # 注意：factor_df 通常包含 date, symbol, factor_value
                        # 这里我们将其 merge 回主数据
                        if factor_name not in result.columns:
                            result = pd.merge(
                                result,
                                factor_df[['date', 'symbol', factor_name]],
                                on=['date', 'symbol'],
                                how='left'
                            )
                        else:
                            # 如果列已存在(可能来自并行或其他)，更新它
                            result[factor_name] = factor_df[factor_name]

            elapsed_time = time.time() - start_time
            self.logger.info(f"批量计算{len(factor_names)}个因子完成，耗时: {elapsed_time:.2f}秒")

            return result

        except Exception as e:
            self.logger.error(f"批量计算因子失败: {str(e)}")
            return data.copy()

    def _calculate_factors_parallel(self,
                                  factor_names: List[str],
                                  data: pd.DataFrame,
                                  symbol_column: str,
                                  date_column: str,
                                  use_cache: bool) -> pd.DataFrame:
        """并行计算因子"""
        result_df = data.copy()

        # 准备任务
        tasks = [
            (factor_name, data, symbol_column, date_column, use_cache)
            for factor_name in factor_names
        ]

        # 使用进程池并行计算
        max_workers = min(cpu_count(), len(factor_names),8)# 限制最大并发数防止数据库连接过多

        self.logger.info(f"启动并行计算，进程数: {max_workers}")

        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for task in tasks:
                future = executor.submit(self._calculate_factor_task, *task)
                futures.append(future)

            # 收集结果
            for i, future in enumerate(futures):
                try:
                    factor_df = future.result()
                    if not factor_df.empty:
                        factor_name = factor_names[i]
                        if factor_name in factor_df.columns:
                            if factor_name not in result_df.columns:
                                temp_df = factor_df[['date', 'symbol', factor_name]]
                                result_df = pd.merge(result_df, temp_df, on=['date', 'symbol'], how='left')
                except Exception as e:
                    self.logger.error(f"并行计算因子失败: {str(e)}")

        return result_df

    @staticmethod
    def _calculate_factor_task(factor_name: str,
                             data: pd.DataFrame,
                             symbol_column: str,
                             date_column: str,
                             use_cache: bool) -> pd.DataFrame:
        """单个因子计算任务（用于并行处理）"""
        try:
            calculator = FactorCalculator()
            # 禁用并行避免递归
            calculator.parallel_enabled = False
            return calculator.calculate_single_factor(
                factor_name, data, symbol_column, date_column, use_cache
            )
        except Exception as e:
            print(f"子进程计算异常: {e}")
            return pd.DataFrame()

    def calculate_all_factors(self,
                            data: pd.DataFrame,
                            include_custom: bool = True,
                            symbol_column: str = 'symbol',
                            date_column: str = 'date') -> pd.DataFrame:
        """计算所有可用因子"""
        # 获取所有预置因子
        preset_factors = list(self.factor_lib.factors.keys())

        # 获取启用的自定义因子
        custom_factors = []
        if include_custom:
            custom_factors = [
                f.name for f in self.custom_manager.list_factors()
                if f.enabled
            ]

        all_factors = preset_factors + custom_factors
        self.logger.info(f"计算所有因子: {len(all_factors)}个（预置: {len(preset_factors)}, 自定义: {len(custom_factors)}）")

        return self.calculate_multiple_factors(
            all_factors, data, symbol_column, date_column
        )

    def calculate_factor_by_symbol(self,
                                  factor_name: str,
                                  data: pd.DataFrame,
                                  symbol: str,
                                  date_column: str = 'date') -> pd.Series:
        """计算单只股票的因子值"""
        symbol_data = data[data['symbol'] == symbol].copy()
        symbol_data = symbol_data.sort_values(date_column)

        factor_df = self.calculate_single_factor(factor_name, symbol_data)
        if not factor_df.empty and factor_name in factor_df.columns:
            return factor_df[factor_name]
        else:
            return pd.Series()

    def get_factor_correlation(self,
                              data: pd.DataFrame,
                              factor_names: List[str] = None) -> pd.DataFrame:
        """计算因子间相关性"""
        try:
            if factor_names is None:
                # 获取所有可用因子
                factor_columns = [col for col in data.columns
                                if col not in ['symbol', 'date', 'open', 'high', 'low', 'close', 'volume', 'amount']]
            else:
                factor_columns = factor_names

            # 检查数据
            available_factors = [col for col in factor_columns if col in data.columns]
            if not available_factors:
                return pd.DataFrame()

            # 计算相关性矩阵
            factor_data = data[available_factors].dropna()
            correlation_matrix = factor_data.corr()

            self.logger.info(f"计算{len(available_factors)}个因子的相关性矩阵")
            return correlation_matrix

        except Exception as e:
            self.logger.error(f"计算因子相关性失败: {str(e)}")
            return pd.DataFrame()

    def rank_factor_values(self,
                          data: pd.DataFrame,
                          factor_name: str,
                          ascending: bool = True) -> pd.DataFrame:
        """因子值排序"""
        try:
            if factor_name not in data.columns:
                self.logger.error(f"因子不存在: {factor_name}")
                return data

            result = data.copy()
            result[f'{factor_name}_rank'] = result.groupby('date')[factor_name].rank(
                ascending=ascending, method='min'
            )

            return result

        except Exception as e:
            self.logger.error(f"因子排序失败: {str(e)}")
            return data

    def neutralize_factor(self,
                         data: pd.DataFrame,
                         factor_name: str,
                         neutralize_factors: List[str] = None) -> pd.DataFrame:
        """因子中性化"""
        try:
            if factor_name not in data.columns:
                self.logger.error(f"因子不存在: {factor_name}")
                return data

            result = data.copy()
            neutralized_values = []

            for date in data['date'].unique():
                date_data = data[data['date'] == date].copy()

                if len(date_data) < 3:  # 样本太少
                    neutralized_values.extend(date_data[factor_name].values)
                    continue

                # 准备中性化因子
                if neutralize_factors is None:
                    X_features = []
                else:
                    X_features = [f for f in neutralize_factors if f in date_data.columns]

                if X_features:
                    X = date_data[X_features].values
                    y = date_data[factor_name].values

                    # 线性回归中性化
                    try:
                        from sklearn.linear_model import LinearRegression
                        model = LinearRegression()
                        model.fit(X, y)
                        y_pred = model.predict(X)
                        residual = y - y_pred
                        neutralized_values.extend(residual)
                    except:
                        neutralized_values.extend(date_data[factor_name].values)
                else:
                    neutralized_values.extend(date_data[factor_name].values)

            result[f'{factor_name}_neutralized'] = neutralized_values
            return result

        except Exception as e:
            self.logger.error(f"因子中性化失败: {str(e)}")
            return data

    def calculate_factor_summary(self,
                                data: pd.DataFrame,
                                factor_name: str) -> Dict:
        """计算因子摘要统计"""
        try:
            if factor_name not in data.columns:
                return {"error": "因子不存在"}

            factor_values = data[factor_name].dropna()
            if len(factor_values) == 0:
                return {"error": "无有效因子值"}

            summary = {
                "factor_name": factor_name,
                "total_count": len(data),
                "valid_count": len(factor_values),
                "missing_count": len(data) - len(factor_values),
                "missing_rate": (len(data) - len(factor_values)) / len(data),
                "mean": factor_values.mean(),
                "std": factor_values.std(),
                "min": factor_values.min(),
                "max": factor_values.max(),
                "median": factor_values.median(),
                "q25": factor_values.quantile(0.25),
                "q75": factor_values.quantile(0.75),
                "skewness": factor_values.skew(),
                "kurtosis": factor_values.kurtosis(),
                "date_range": {
                    "start": data['date'].min().strftime('%Y-%m-%d'),
                    "end": data['date'].max().strftime('%Y-%m-%d')
                },
                "symbol_count": data['symbol'].nunique()
            }

            return summary

        except Exception as e:
            self.logger.error(f"计算因子摘要失败: {str(e)}")
            return {"error": str(e)}

    def get_factor_summary(self, data: pd.DataFrame, factor_name: str) -> Dict:
        """获取因子摘要统计 - 兼容性方法"""
        return self.calculate_factor_summary(data, factor_name)

    def calculate_all_preset_factors(self, data: pd.DataFrame) -> pd.DataFrame:
        """一键计算所有预置因子"""
        all_factors = self.factor_lib.get_all_factor_names()
        self.logger.info(f"开始一键计算所有预置因子，共 {len(all_factors)} 个")
        # 默认启用并行计算以提高效率
        return self.calculate_multiple_factors(all_factors, data, parallel=True)