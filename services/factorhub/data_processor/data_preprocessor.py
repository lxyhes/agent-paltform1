"""
数据预处理模块，负责对股票数据进行清洗、转换、特征提取等预处理操作，为后续分析或建模提供高质量数据
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple  # 类型提示工具
from pathlib import Path
from utils.logger import logger  # 日志工具
from utils.helpers import (
    remove_outliers_3sigma,  # 3σ法移除异常值
    forward_fill,  # 前向填充
    linear_interpolate,  # 线性插值
    calculate_returns,  # 计算收益率
    format_date  # 日期格式化
)

class DataPreprocessor:
    """数据预处理器
    提供股票数据预处理的完整功能，包括复权处理、缺失值填充、异常值移除、
    技术指标计算、数据标准化等操作，并支持通过管道函数一键执行完整流程
    """
    def __init__(self):
        # 初始化日志对象，用于记录预处理过程中的信息和错误
        self.logger = logger

    def adjust_price(self,df: pd.DataFrame,adjust_type: str = "qfq") -> pd.DataFrame:
        """复权处理
        对股票价格进行前复权或后复权处理，修正除权除息对价格的影响
        参数:
            df: 包含股票价格数据的DataFrame，需包含'open','high','low','close'等价格列
            adjust_type: 复权类型，'qfq'为前复权，'hfq'为后复权
        返回:
            处理后的DataFrame
        """
        try:
            if adjust_type == "hfq":  # 后复权
                # AKShare默认返回前复权数据，后复权需要额外复权因子计算
                df = df.copy()  # 避免修改原数据
                logger.warning("后复权功能需要额外复权因子数据，当前为简化处理")
                return df
            elif adjust_type == "qfq":  # 前复权
                # 直接使用AKShare返回的前复权数据
                return df
            else:
                raise ValueError(f"不支持的复权类型: {adjust_type}")
        except Exception as e:
            self.logger.error(f"复权处理失败: {str(e)}")
            return df  # 失败时返回原始数据

    def fill_missing_values(self,df: pd.DataFrame,method: str = "ffill") -> pd.DataFrame:
        """填充缺失值
        按股票分组处理缺失值，支持多种填充方法
        参数:
            df: 包含股票数据的DataFrame，需包含'symbol'（股票代码）和'date'（日期）列
            method: 填充方法，'ffill'为前向填充，'linear'为线性插值，'zero'为填充0
        返回:
            填充缺失值后的DataFrame
        """
        try:
            df = df.copy()  # 避免修改原数据
            # 按股票分组处理（不同股票的数据独立处理）
            for symbol in df['symbol'].unique():
                # 筛选单只股票的数据
                symbol_data = df[df['symbol'] == symbol].copy()
                # 按日期排序并将日期设为索引，便于时间序列处理
                symbol_data = symbol_data.sort_values('date').set_index('date')

                # 需要处理的数值列
                numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
                for col in numeric_columns:
                    if col in symbol_data.columns:  # 确保列存在
                        if method == "ffill":
                            # 前向填充：用前一天的值填充当天缺失值
                            symbol_data[col] = symbol_data[col].fillna(method='ffill')
                        elif method == "linear":
                            # 线性插值：基于前后可用值进行线性填充
                            symbol_data[col] = symbol_data[col].interpolate(method='linear')
                        elif method == "zero":
                            # 填充0：适用于成交量等理论上可能为0的指标
                            symbol_data[col] = symbol_data[col].fillna(0)
                # 将处理后的数据更新回原DataFrame
                df.loc[df['symbol'] == symbol, numeric_columns] = symbol_data[numeric_columns].values
            return df
        except Exception as e:
            self.logger.error(f"缺失值填充失败: {str(e)}")
            return df

    def remove_outliers(self, df: pd.DataFrame,method: str = "3sigma", columns: List[str] = None) -> pd.DataFrame:
        """剔除异常值
        移除数据中的异常值，支持按股票分组处理
        参数:
            df: 包含股票数据的DataFrame
            method: 异常值处理方法，'3sigma'为3σ法则，'quantile'为分位数截断
            columns: 需要处理异常值的列，默认处理价格和成交量相关列
        返回:
            移除异常值后的DataFrame
        """
        try:
            df = df.copy()
            # 默认处理的列
            if columns is None:
                columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
            for col in columns:
                if col in df.columns:  # 确保列存在
                    if method == "3sigma":
                        # 3σ法则：对每只股票单独计算均值和标准差，超出±3σ范围的值视为异常
                        for symbol in df['symbol'].unique():
                            mask = df['symbol'] == symbol  # 筛选单只股票
                            df.loc[mask, col] = remove_outliers_3sigma(df.loc[mask, col])
                    elif method == "quantile":
                        # 分位数截断：用1%和99%分位数作为上下限，超出部分截断到边界值
                        lower = df[col].quantile(0.01)
                        upper = df[col].quantile(0.99)
                        df[col] = df[col].clip(lower=lower, upper=upper)
            return df
        except Exception as e:
            self.logger.error(f"异常值处理失败: {str(e)}")
            return df

    def calculate_technical_indicators(self,df: pd.DataFrame,indicators: List[str] = None) -> pd.DataFrame:
        """计算技术指标
        为每只股票计算指定的技术指标（如均线、RSI、MACD等）
        参数:
            df: 包含股票数据的DataFrame，需包含'close'（收盘价）列
            indicators: 需要计算的技术指标列表，默认包括均线和动量指标
        返回:
            增加了技术指标列的DataFrame
        """
        try:
            # 默认计算的技术指标
            if indicators is None:
                indicators = ['ma5', 'ma10', 'ma20', 'ma60', 'rsi', 'macd']
            result_df = df.copy()
            # 按股票分组计算（不同股票指标独立计算）
            for symbol in df['symbol'].unique():
                symbol_data = df[df['symbol'] == symbol].copy()
                # 按日期排序，确保时间序列正确
                symbol_data = symbol_data.sort_values('date').reset_index(drop=True)

                # 计算移动平均线（MA）
                if 'ma5' in indicators:
                    symbol_data['ma5'] = symbol_data['close'].rolling(5).mean()  # 5日均线
                if 'ma10' in indicators:
                    symbol_data['ma10'] = symbol_data['close'].rolling(10).mean()  # 10日均线
                if 'ma20' in indicators:
                    symbol_data['ma20'] = symbol_data['close'].rolling(20).mean()  # 20日均线
                if 'ma60' in indicators:
                    symbol_data['ma60'] = symbol_data['close'].rolling(60).mean()  # 60日均线

                # 计算RSI（相对强弱指数）
                if 'rsi' in indicators:
                    symbol_data['rsi'] = self._calculate_rsi(symbol_data['close'])

                # 计算MACD（指数平滑异同平均线）
                if 'macd' in indicators:
                    macd_df = self._calculate_macd(symbol_data['close'])
                    # 将MACD相关列合并到数据中
                    symbol_data = pd.concat([symbol_data, macd_df], axis=1)

                # 将计算出的指标更新回结果DataFrame
                for col in symbol_data.columns:
                    if col not in ['symbol', 'date'] + df.columns.tolist():
                        result_df.loc[result_df['symbol'] == symbol, col] = symbol_data[col].values
            return result_df
        except Exception as e:
            self.logger.error(f"技术指标计算失败: {str(e)}")
            return df

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """计算RSI指标（内部辅助方法）
        RSI是衡量价格变动速度和幅度的动量指标，取值范围0-100
        参数:
            prices: 收盘价序列
            period: 计算周期，默认14天

        返回:
            RSI指标序列
        """
        delta = prices.diff()  # 计算价格变动
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()  # 平均上涨幅度
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()  # 平均下跌幅度
        rs = gain / loss  # 相对强度
        rsi = 100 - (100 / (1 + rs))  # RSI计算公式
        return rsi

    def _calculate_macd(self, prices: pd.Series,fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
        """计算MACD指标（内部辅助方法）
        MACD由快线、慢线和柱状图组成，用于判断趋势和动量
        参数:
            prices: 收盘价序列
            fast: 快速EMA周期，默认12
            slow: 慢速EMA周期，默认26
            signal: 信号线周期，默认9
        返回:
            包含macd线、信号线和柱状图的DataFrame
        """
        ema_fast = prices.ewm(span=fast).mean()  # 快速指数移动平均
        ema_slow = prices.ewm(span=slow).mean()  # 慢速指数移动平均
        macd_line = ema_fast - ema_slow  # MACD线（快线-慢线）
        signal_line = macd_line.ewm(span=signal).mean()  # 信号线（MACD线的EMA）
        histogram = macd_line - signal_line  # 柱状图（MACD线-信号线）
        return pd.DataFrame({
            'macd': macd_line,
            'macd_signal': signal_line,
            'macd_histogram': histogram
        })

    def normalize_data(self, df: pd.DataFrame,method: str = "minmax") -> pd.DataFrame:
        """数据标准化
        将数值列缩放到特定范围，消除量纲影响
        参数:
            df: 包含股票数据的DataFrame
            method: 标准化方法，'minmax'为归一化到[0,1]，'zscore'为标准化到均值0标准差1
        返回:
            标准化后的DataFrame
        """
        try:
            df = df.copy()
            # 需要标准化的列
            numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
            for col in numeric_columns:
                if col in df.columns:
                    if method == "minmax":
                        # 归一化：(x - min) / (max - min)
                        min_val = df[col].min()
                        max_val = df[col].max()
                        if max_val != min_val:  # 避免除零
                            df[col] = (df[col] - min_val) / (max_val - min_val)
                    elif method == "zscore":
                        # 标准化：(x - mean) / std
                        mean_val = df[col].mean()
                        std_val = df[col].std()
                        if std_val != 0:  # 避免除零
                            df[col] = (df[col] - mean_val) / std_val
            return df
        except Exception as e:
            self.logger.error(f"数据标准化失败: {str(e)}")
            return df

    def add_returns(self,df: pd.DataFrame,periods: List[int] = [1, 5, 20]) -> pd.DataFrame:
        """添加收益率列
        计算不同周期的收益率（如1日、5日、20日收益率）
        参数:
            df: 包含股票数据的DataFrame，需包含'close'列
            periods: 收益率计算周期列表，默认1、5、20天

        返回:
            增加了收益率列的DataFrame
        """
        try:
            df = df.copy()
            for period in periods:
                col_name = f'return_{period}d'  # 列名格式：return_1d
                # 按股票分组计算（不同股票收益率独立计算）
                df[col_name] = df.groupby('symbol')['close'].transform(
                    lambda x: x.pct_change(period)  # 计算period天的涨跌幅
                )

            return df
        except Exception as e:
            self.logger.error(f"收益率计算失败: {str(e)}")
            return df

    def filter_data(self, df: pd.DataFrame,start_date: str = None,end_date: str = None,symbols: List[str] = None) -> pd.DataFrame:
        """过滤数据
        按日期范围和股票代码筛选数据
        参数:
            df: 原始DataFrame
            start_date: 起始日期（包含）
            end_date: 结束日期（包含）
            symbols: 需要保留的股票代码列表
        返回:
            过滤后的DataFrame
        """
        try:
            result_df = df.copy()
            # 日期过滤
            if start_date:
                result_df = result_df[result_df['date'] >= start_date]
            if end_date:
                result_df = result_df[result_df['date'] <= end_date]

            # 股票过滤
            if symbols:
                result_df = result_df[result_df['symbol'].isin(symbols)]

            return result_df

        except Exception as e:
            self.logger.error(f"数据过滤失败: {str(e)}")
            return df

    def get_data_summary(self, df: pd.DataFrame) -> Dict:
        """获取数据摘要信息
        生成数据的统计摘要，用于了解数据质量和分布

        参数:
            df: 需要分析的DataFrame

        返回:
            包含数据统计信息的字典
        """
        try:
            if df.empty:
                return {"error": "数据为空"}

            summary = {
                "total_records": len(df),  # 总记录数
                "unique_symbols": df['symbol'].nunique(),  # 股票数量
                "date_range": {  # 日期范围
                    "start": df['date'].min().strftime('%Y-%m-%d'),
                    "end": df['date'].max().strftime('%Y-%m-%d')
                },
                "columns": list(df.columns),  # 列名列表
                "missing_values": df.isnull().sum().to_dict(),  # 各列缺失值数量
                "symbols_count": df['symbol'].value_counts().head(10).to_dict()  # 前10只股票的记录数
            }

            return summary

        except Exception as e:
            self.logger.error(f"数据摘要生成失败: {str(e)}")
            return {"error": str(e)}

    def preprocess_pipeline(self,df: pd.DataFrame,adjust_type: str = "qfq",fill_method: str = "ffill",outlier_method: str = "3sigma",
                            add_returns: bool = True,add_indicators: bool = False) -> pd.DataFrame:
        """预处理管道
        按顺序执行一系列预处理步骤，形成完整的预处理流程
        参数:
            df: 原始DataFrame
            adjust_type: 复权类型，'none'为不处理
            fill_method: 缺失值填充方法
            outlier_method: 异常值处理方法，'none'为不处理
            add_returns: 是否添加收益率列
            add_indicators: 是否计算技术指标
        返回:
            完成所有预处理步骤后的DataFrame
        """
        try:
            self.logger.info("开始数据预处理")

            # 1. 复权处理（可选）
            if adjust_type != "none":
                df = self.adjust_price(df, adjust_type)

            # 2. 缺失值填充
            df = self.fill_missing_values(df, fill_method)

            # 3. 异常值处理（可选）
            if outlier_method != "none":
                df = self.remove_outliers(df, outlier_method)

            # 4. 添加收益率（可选）
            if add_returns:
                df = self.add_returns(df)

            # 5. 添加技术指标（可选）
            if add_indicators:
                df = self.calculate_technical_indicators(df)

            self.logger.info(f"数据预处理完成，处理结果: {len(df)}条记录")
            return df

        except Exception as e:
            self.logger.error(f"数据预处理失败: {str(e)}")
            return df