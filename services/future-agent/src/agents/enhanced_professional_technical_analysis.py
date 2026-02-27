"""
增强版专业技术分析模块
提供高级技术指标分析和AI增强功能
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class EnhancedProfessionalTechnicalAnalysis:
    """增强版专业技术分析系统"""

    def __init__(self):
        """初始化技术分析系统"""
        logger.info("增强版专业技术分析系统初始化成功")

    async def analyze(self, commodity: str, price_data: pd.DataFrame,
                     analysis_date: str) -> Dict[str, Any]:
        """
        执行技术分析

        Args:
            commodity: 期货品种代码
            price_data: 价格数据
            analysis_date: 分析日期

        Returns:
            技术分析结果
        """
        try:
            logger.info(f"开始 {commodity} 技术分析...")

            # 1. 计算技术指标
            indicators = self._calculate_indicators(price_data)

            # 2. 分析趋势
            trend_analysis = self._analyze_trend(price_data, indicators)

            # 3. 生成交易信号
            signals = self._generate_signals(indicators, trend_analysis)

            # 4. 评估支撑阻力
            support_resistance = self._find_support_resistance(price_data)

            # 5. 生成技术分析报告
            report = self._generate_report(
                commodity, analysis_date, indicators,
                trend_analysis, signals, support_resistance
            )

            return {
                "success": True,
                "commodity": commodity,
                "analysis_date": analysis_date,
                "indicators": indicators,
                "trend": trend_analysis,
                "signals": signals,
                "support_resistance": support_resistance,
                "report": report
            }

        except Exception as e:
            logger.error(f"技术分析失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "commodity": commodity
            }

    def _calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """计算技术指标"""
        indicators = {}

        # 调试信息
        logger.info(f"数据形状: {data.shape}")
        logger.info(f"数据列名: {list(data.columns)}")
        logger.info(f"收盘价类型: {type(data['close'])}")
        logger.info(f"收盘价形状: {data['close'].shape}")

        # 移动平均线
        indicators['ma5'] = data['close'].rolling(window=5).mean().iloc[-1]
        indicators['ma10'] = data['close'].rolling(window=10).mean().iloc[-1]
        indicators['ma20'] = data['close'].rolling(window=20).mean().iloc[-1]
        indicators['ma60'] = data['close'].rolling(window=60).mean().iloc[-1]

        # MACD
        exp12 = data['close'].ewm(span=12, adjust=False).mean()
        exp26 = data['close'].ewm(span=26, adjust=False).mean()
        macd_line = exp12 - exp26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        indicators['macd'] = macd_line.iloc[-1]
        indicators['macd_signal'] = signal_line.iloc[-1]
        indicators['macd_hist'] = macd_line.iloc[-1] - signal_line.iloc[-1]

        # RSI
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        indicators['rsi'] = 100 - (100 / (1 + rs.iloc[-1]))

        # KDJ
        low_min = data['low'].rolling(window=9).min()
        high_max = data['high'].rolling(window=9).max()
        rsv = (data['close'] - low_min) / (high_max - low_min) * 100
        k_series = rsv.ewm(com=2).mean()
        d_series = k_series.ewm(com=2).mean()
        j_series = 3 * k_series - 2 * d_series
        indicators['k'] = k_series.iloc[-1]
        indicators['d'] = d_series.iloc[-1]
        indicators['j'] = j_series.iloc[-1]

        # Bollinger Bands
        bb_mid = data['close'].rolling(window=20).mean()
        bb_std = data['close'].rolling(window=20).std()
        indicators['bb_upper'] = bb_mid.iloc[-1] + 2 * bb_std.iloc[-1]
        indicators['bb_mid'] = bb_mid.iloc[-1]
        indicators['bb_lower'] = bb_mid.iloc[-1] - 2 * bb_std.iloc[-1]

        # ATR (波动率)
        high_low = data['high'] - data['low']
        high_close = np.abs(data['high'] - data['close'].shift())
        low_close = np.abs(data['low'] - data['close'].shift())
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        indicators['atr'] = tr.rolling(window=14).mean().iloc[-1]

        return indicators

    def _analyze_trend(self, data: pd.DataFrame, indicators: Dict) -> Dict[str, Any]:
        """分析趋势"""
        current_price = data['close'].iloc[-1]
        ma5 = indicators.get('ma5', current_price)
        ma20 = indicators.get('ma20', current_price)
        ma60 = indicators.get('ma60', current_price)

        # 短期趋势
        if current_price > ma5:
            short_trend = "上升"
        elif current_price < ma5:
            short_trend = "下降"
        else:
            short_trend = "震荡"

        # 中期趋势
        if ma5 > ma20:
            mid_trend = "上升"
        elif ma5 < ma20:
            mid_trend = "下降"
        else:
            mid_trend = "震荡"

        # 长期趋势
        if ma20 > ma60:
            long_trend = "上升"
        elif ma20 < ma60:
            long_trend = "下降"
        else:
            long_trend = "震荡"

        # 综合趋势强度
        trend_strength = 0
        if short_trend == "上升":
            trend_strength += 1
        if mid_trend == "上升":
            trend_strength += 2
        if long_trend == "上升":
            trend_strength += 3

        if trend_strength >= 5:
            overall_trend = "强势上涨"
        elif trend_strength >= 3:
            overall_trend = "温和上涨"
        elif trend_strength >= 1:
            overall_trend = "弱势上涨"
        elif trend_strength >= -1:
            overall_trend = "弱势下跌"
        elif trend_strength >= -3:
            overall_trend = "温和下跌"
        else:
            overall_trend = "强势下跌"

        return {
            "short_term": short_trend,
            "mid_term": mid_trend,
            "long_term": long_trend,
            "overall": overall_trend,
            "strength": trend_strength
        }

    def _generate_signals(self, indicators: Dict, trend: Dict) -> List[Dict[str, Any]]:
        """生成交易信号"""
        signals = []

        # MACD 信号
        macd = indicators.get('macd', 0)
        macd_signal = indicators.get('macd_signal', 0)
        if macd > macd_signal and macd > 0:
            signals.append({
                "type": "买入",
                "indicator": "MACD",
                "strength": "强",
                "description": "MACD金叉且位于零轴上方，多头信号"
            })
        elif macd < macd_signal and macd < 0:
            signals.append({
                "type": "卖出",
                "indicator": "MACD",
                "strength": "强",
                "description": "MACD死叉且位于零轴下方，空头信号"
            })

        # RSI 信号
        rsi = indicators.get('rsi', 50)
        if rsi < 30:
            signals.append({
                "type": "买入",
                "indicator": "RSI",
                "strength": "中",
                "description": f"RSI({rsi:.2f})超卖，可能反弹"
            })
        elif rsi > 70:
            signals.append({
                "type": "卖出",
                "indicator": "RSI",
                "strength": "中",
                "description": f"RSI({rsi:.2f})超买，可能回调"
            })

        # KDJ 信号
        k = indicators.get('k', 50)
        d = indicators.get('d', 50)
        if k > d and k < 20:
            signals.append({
                "type": "买入",
                "indicator": "KDJ",
                "strength": "强",
                "description": "KDJ低位金叉，买入信号"
            })
        elif k < d and k > 80:
            signals.append({
                "type": "卖出",
                "indicator": "KDJ",
                "strength": "强",
                "description": "KDJ高位死叉，卖出信号"
            })

        # 布林带信号
        bb_upper = indicators.get('bb_upper', 0)
        bb_lower = indicators.get('bb_lower', 0)
        current_price = indicators.get('current_price', 0)

        if current_price < bb_lower:
            signals.append({
                "type": "买入",
                "indicator": "布林带",
                "strength": "中",
                "description": "价格触及下轨，可能反弹"
            })
        elif current_price > bb_upper:
            signals.append({
                "type": "卖出",
                "indicator": "布林带",
                "strength": "中",
                "description": "价格触及上轨，可能回调"
            })

        return signals

    def _find_support_resistance(self, data: pd.DataFrame) -> Dict[str, Any]:
        """寻找支撑阻力位"""
        prices = data['close'].values

        # 简单支撑阻力位算法
        pivot_point = (data['high'].iloc[-1] +
                      data['low'].iloc[-1] +
                      data['close'].iloc[-1]) / 3

        support1 = 2 * pivot_point - data['high'].iloc[-1]
        support2 = pivot_point - (data['high'].iloc[-1] - data['low'].iloc[-1])
        resistance1 = 2 * pivot_point - data['low'].iloc[-1]
        resistance2 = pivot_point + (data['high'].iloc[-1] - data['low'].iloc[-1])

        return {
            "pivot": pivot_point,
            "support_1": support1,
            "support_2": support2,
            "resistance_1": resistance1,
            "resistance_2": resistance2
        }

    def _generate_report(self, commodity: str, analysis_date: str,
                        indicators: Dict, trend: Dict, signals: List,
                        sr: Dict) -> str:
        """生成技术分析报告"""
        report = f"""
【{commodity} 技术分析报告】

分析日期: {analysis_date}

📊 技术指标：
- MA5: {indicators.get('ma5', 0):.2f}
- MA20: {indicators.get('ma20', 0):.2f}
- MA60: {indicators.get('ma60', 0):.2f}
- MACD: {indicators.get('macd', 0):.2f}
- RSI: {indicators.get('rsi', 50):.2f}
- KDJ: K={indicators.get('k', 50):.2f}, D={indicators.get('d', 50):.2f}, J={indicators.get('j', 50):.2f}

📈 趋势分析：
- 短期趋势: {trend.get('short_term', '中性')}
- 中期趋势: {trend.get('mid_term', '中性')}
- 长期趋势: {trend.get('long_term', '中性')}
- 综合趋势: {trend.get('overall', '中性')}

🎯 支撑阻力：
- 轴心点: {sr.get('pivot', 0):.2f}
- 支撑位1: {sr.get('support_1', 0):.2f}
- 支撑位2: {sr.get('support_2', 0):.2f}
- 阻力位1: {sr.get('resistance_1', 0):.2f}
- 阻力位2: {sr.get('resistance_2', 0):.2f}

📊 交易信号：
"""
        if signals:
            for signal in signals:
                report += f"- {signal['type']} ({signal['indicator']}): {signal['description']}\n"
        else:
            report += "- 当前无明显交易信号\n"

        return report
    
    def analyze_symbol_enhanced(self, symbol: str, include_market_info: bool = True, 
                               display_result: bool = False) -> Dict:
        """
        增强版技术分析 - 被适配器调用的方法
        
        Args:
            symbol: 品种代码
            include_market_info: 是否包含市场信息
            display_result: 是否显示结果
            
        Returns:
            Dict: 分析结果
        """
        try:
            # 1. 获取历史数据
            from datetime import datetime, timedelta
            try:
                from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
                provider = UnifiedFuturesProvider()
                end_date = datetime.now()
                start_date = end_date - timedelta(days=120)
                price_data = provider.get_ohlcv(symbol, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
                
                # 调试信息
                logger.info(f"获取到的价格数据类型: {type(price_data)}")
                logger.info(f"价格数据是否为空: {price_data is None or (hasattr(price_data, 'empty') and price_data.empty)}")
                if hasattr(price_data, 'columns'):
                    logger.info(f"价格数据列名: {list(price_data.columns)}")
                
                if price_data is None or price_data.empty:
                    raise ValueError("无法获取历史数据")

                # 转换中文列名为英文列名
                column_mapping = {
                    '时间': 'date',
                    '开盘': 'open',
                    '最高': 'high',
                    '最低': 'low',
                    '收盘': 'close',
                    '成交量': 'volume',
                    '持仓量': 'open_interest'
                }
                price_data = price_data.rename(columns=column_mapping)
                logger.info(f"列名转换后: {list(price_data.columns)}")
            except Exception as e:
                logger.error(f"获取历史数据失败: {e}")
                return {
                    "success": False,
                    "error": f"无法获取历史数据: {e}",
                    "symbol": symbol,
                    "analysis_mode": "Enhanced Technical Analysis"
                }

            # 2. 计算技术指标
            indicators = self._calculate_indicators(price_data)

            # 3. 分析趋势
            trend = self._analyze_trend(price_data, indicators)

            # 4. 生成交易信号
            signals = self._generate_signals(indicators, trend)

            # 5. 计算支撑阻力位
            sr = self._find_support_resistance(price_data)
            
            # 6. 生成报告
            report = self._generate_report(symbol, end_date.strftime('%Y-%m-%d'), 
                                          indicators, trend, signals, sr)
            
            # 7. 构建返回结果
            return {
                "success": True,
                "symbol": symbol,
                "analysis_date": end_date.strftime('%Y-%m-%d'),
                "indicators": indicators,
                "trend": trend,
                "signals": signals,
                "support_resistance": sr,
                "report": report,
                "analysis_mode": "Enhanced Technical Analysis",
                "model_used": "EnhancedProfessionalTechnicalAnalysis",
                "confidence_score": 0.75,
                "data_quality_score": 0.8
            }
            
        except Exception as e:
            logger.error(f"技术分析失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "symbol": symbol,
                "analysis_mode": "Enhanced Technical Analysis"
            }


# 便捷函数
def create_technical_analyzer():
    """创建技术分析器实例"""
    return EnhancedProfessionalTechnicalAnalysis()


# 兼容旧导入
EnhancedProfessionalTechnicalAnalyzer = EnhancedProfessionalTechnicalAnalysis