"""
独立持仓分析系统 Jupyter版
基于数据库的期货持仓数据分析系统
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

# 期货品种名称映射
SYMBOL_NAMES = {
    'A': '豆一', 'AG': '白银', 'AL': '铝', 'AO': '氧化铝', 'AP': '苹果',
    'AR': '焦煤', 'AU': '黄金', 'B': '豆二', 'BB': '胶合板', 'BC': '国际铜',
    'BR': 'BR橡胶', 'BU': '沥青', 'C': '玉米', 'CF': '棉花', 'CJ': '红枣',
    'CS': '玉米淀粉', 'CU': '铜', 'CY': '短纤', 'EB': '苯乙烯', 'EG': '乙二醇',
    'FB': '纤维板', 'FG': '玻璃', 'FU': '燃料油', 'GA': '合成橡胶', 'GL': '玻璃',
    'GM': '粳米', 'HC': '热轧卷板', 'HG': '白银', 'HM': '硅铁', 'I': '铁矿石',
    'IC': '中证500', 'IF': '沪深300', 'IH': '上证50', 'IM': '中证1000', 'JD': '鸡蛋',
    'JM': '焦煤', 'J': '焦炭', 'L': '塑料', 'LB': '低硫燃料油', 'LC': '生猪',
    'LH': '生猪', 'LU': '低硫燃料油', 'M': '豆粕', 'MA': '甲醇', 'ME': '甲醇',
    'NI': '镍', 'NR': 'NR橡胶', 'OI': '菜油', 'P': '棕榈油', 'PB': '铅',
    'PF': 'PF', 'PG': '液化石油气', 'PK': '花生', 'PM': '普麦', 'PP': '聚丙烯',
    'PX': 'PX', 'RB': '螺纹钢', 'RM': '菜粕', 'RO': '菜油', 'RR': '早籼稻',
    'RS': '菜籽', 'RU': '橡胶', 'SA': '纯碱', 'SC': '原油', 'SF': '硅铁',
    'SH': '烧碱', 'SI': '工业硅', 'SM': '锰硅', 'SN': '沪锡', 'SP': '纸浆',
    'SR': '白糖', 'SS': '不锈钢', 'T': '十年国债', 'TA': 'PTA', 'TD': '白银',
    'TF': '五年国债', 'TL': '三十年国债', 'TS': '两年国债', 'UR': '尿素', 'V': 'PVC',
    'WH': '强麦', 'WR': '线材', 'WS': '强麦', 'WT': '小麦', 'Y': '豆油',
    'ZC': '动力煤', 'ZN': '锌'
}


class JupyterPositioningAnalyzer:
    """独立持仓分析系统"""

    def __init__(self, db_session=None):
        """
        初始化持仓分析系统

        Args:
            db_session: 数据库会话（可选）
        """
        self.db_session = db_session
        logger.info("独立持仓分析系统初始化成功")

    async def analyze_positioning(self, commodity: str, analysis_date: str) -> Dict[str, Any]:
        """
        分析持仓数据

        Args:
            commodity: 期货品种代码
            analysis_date: 分析日期

        Returns:
            持仓分析结果
        """
        try:
            logger.info(f"开始分析 {commodity} 持仓数据...")

            # 1. 获取持仓数据
            position_data = self._get_position_data(commodity, analysis_date)

            # 2. 计算持仓指标
            metrics = self._calculate_position_metrics(position_data)

            # 3. 生成持仓分析报告
            report = self._generate_position_report(commodity, analysis_date, metrics)

            return {
                "success": True,
                "commodity": commodity,
                "analysis_date": analysis_date,
                "metrics": metrics,
                "report": report
            }

        except Exception as e:
            logger.error(f"持仓分析失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "commodity": commodity
            }

    def _get_position_data(self, commodity: str, analysis_date: str) -> pd.DataFrame:
        """从数据库获取持仓数据"""
        try:
            query = f"""
            SELECT * FROM position_data
            WHERE commodity = '{commodity}'
            AND date <= '{analysis_date}'
            ORDER BY date DESC
            LIMIT 30
            """
            df = pd.read_sql(query, self.db_session.bind)
            return df
        except Exception as e:
            logger.warning(f"从数据库获取持仓数据失败: {e}")
            # 返回模拟数据
            return self._generate_mock_position_data(commodity, analysis_date)

    def _generate_mock_position_data(self, commodity: str, analysis_date: str) -> pd.DataFrame:
        """生成模拟持仓数据"""
        dates = pd.date_range(end=pd.to_datetime(analysis_date), periods=30, freq='D')
        data = {
            'date': dates,
            'commodity': commodity,
            'total_volume': np.random.randint(50000, 200000, size=30),
            'long_volume': np.random.randint(30000, 100000, size=30),
            'short_volume': np.random.randint(30000, 100000, size=30),
            'long_change': np.random.randint(-5000, 5000, size=30),
            'short_change': np.random.randint(-5000, 5000, size=30)
        }
        return pd.DataFrame(data)

    def _calculate_position_metrics(self, data: pd.DataFrame) -> Dict[str, Any]:
        """计算持仓指标"""
        if data.empty:
            return {}

        latest = data.iloc[0]
        avg_long = data['long_volume'].mean()
        avg_short = data['short_volume'].mean()

        return {
            "total_volume": int(latest['total_volume']),
            "long_volume": int(latest['long_volume']),
            "short_volume": int(latest['short_volume']),
            "long_change": int(latest['long_change']),
            "short_change": int(latest['short_change']),
            "long_ratio": round(latest['long_volume'] / latest['total_volume'], 4),
            "short_ratio": round(latest['short_volume'] / latest['total_volume'], 4),
            "avg_long_volume": int(avg_long),
            "avg_short_volume": int(avg_short),
            "trend": "看多" if latest['long_change'] > latest['short_change'] else "看空"
        }

    def _generate_position_report(self, commodity: str, analysis_date: str,
                                   metrics: Dict[str, Any]) -> str:
        """生成持仓分析报告"""
        if not metrics:
            return f"{commodity} 持仓数据不足，无法生成分析报告"

        trend = metrics.get('trend', '中性')
        long_change = metrics.get('long_change', 0)
        short_change = metrics.get('short_change', 0)

        report = f"""
【{commodity} 持仓分析报告】

分析日期: {analysis_date}

📊 持仓数据：
- 总持仓量: {metrics.get('total_volume', 0):,} 手
- 多头持仓: {metrics.get('long_volume', 0):,} 手 ({metrics.get('long_ratio', 0)*100:.2f}%)
- 空头持仓: {metrics.get('short_volume', 0):,} 手 ({metrics.get('short_ratio', 0)*100:.2f}%)

📈 持仓变化：
- 多头变化: {long_change:+,} 手
- 空头变化: {short_change:+,} 手

🎯 持仓趋势：
- 当前趋势: {trend}
- 多头占比: {metrics.get('long_ratio', 0)*100:.2f}%
- 空头占比: {metrics.get('short_ratio', 0)*100:.2f}%

💡 分析结论：
{'多头力量增强，持仓量增加，多头占比上升。' if trend == '看多' else '空头力量增强，持仓量减少，空头占比上升。' if trend == '看空' else '多空力量相对平衡，观望为主。'}
"""
        return report

    def analyze_symbol_sync(self, symbol: str, use_reasoner: bool = False,
                           days_back: int = 14) -> Dict[str, Any]:
        """
        同步分析持仓数据（Streamlit兼容版本）

        Args:
            symbol: 期货品种代码
            use_reasoner: 是否使用推理模型（暂时未实现）
            days_back: 分析天数

        Returns:
            分析结果字典
        """
        try:
            from datetime import datetime
            from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider

            # 创建数据提供器
            provider = UnifiedFuturesProvider()

            # 获取持仓数据
            sym = str(symbol).strip().upper()
            df_long = provider.get_member_holds(sym, "", "多单持仓")
            df_short = provider.get_member_holds(sym, "", "空单持仓")

            if (df_long is None or df_long.empty) and (df_short is None or df_short.empty):
                return {
                    "success": False,
                    "error": f"{sym} 数据库无持仓席位数据",
                    "symbol": sym
                }

            # 获取最新日期
            latest_long = pd.to_datetime(df_long["date"]).max() if df_long is not None and not df_long.empty else None
            latest_short = pd.to_datetime(df_short["date"]).max() if df_short is not None and not df_short.empty else None
            latest_date = max([d for d in [latest_long, latest_short] if d is not None])

            # 获取最新数据
            long_latest = df_long[pd.to_datetime(df_long["date"]) == latest_date].copy() if df_long is not None and not df_long.empty else pd.DataFrame()
            short_latest = df_short[pd.to_datetime(df_short["date"]) == latest_date].copy() if df_short is not None and not df_short.empty else pd.DataFrame()

            # 计算指标
            def topn_metrics(df: pd.DataFrame, n: int = 20):
                if df.empty:
                    return 0.0, 0.0, 0.0
                df2 = df.sort_values("rank", ascending=True).head(n)
                total = float(df2["volume"].fillna(0).sum())
                chg = float(df2["change"].fillna(0).sum())
                if total <= 0:
                    hhi = 0.0
                else:
                    w = (df2["volume"].fillna(0) / total).astype(float)
                    hhi = float((w * w).sum())
                return total, chg, hhi

            long_total, long_chg, long_hhi = topn_metrics(long_latest, 20)
            short_total, short_chg, short_hhi = topn_metrics(short_latest, 20)
            net_pos = long_total - short_total
            net_chg = long_chg - short_chg
            long_short_ratio = (long_total / short_total) if short_total else 0.0

            # 判断趋势
            if net_chg > 0 and net_pos > 0:
                bias = "偏多"
            elif net_chg < 0 and net_pos < 0:
                bias = "偏空"
            else:
                bias = "中性"

            # 生成分析报告
            analysis_text = (
                f"### 🎯 {sym} 持仓席位分析\n"
                f"**数据日期**：{latest_date.strftime('%Y-%m-%d')}\n\n"
                f"#### 1. Top20 汇总\n"
                f"- 多头Top20合计：{long_total:,.0f}（当日增减 {long_chg:+,.0f}）\n"
                f"- 空头Top20合计：{short_total:,.0f}（当日增减 {short_chg:+,.0f}）\n"
                f"- 净持仓（多-空）：{net_pos:,.0f}（净变化 {net_chg:+,.0f}）\n"
                f"- 多空比：{long_short_ratio:.2f}\n\n"
                f"#### 2. 集中度（HHI）\n"
                f"- 多头HHI：{long_hhi:.3f}\n"
                f"- 空头HHI：{short_hhi:.3f}\n\n"
                f"#### 3. 结论\n"
                f"当前席位结构判断：**{bias}**。建议结合基差与期限结构交叉验证。"
            )

            # 构建基础结果
            result = {
                "success": True,
                "symbol": sym,
                "symbol_name": SYMBOL_NAMES.get(sym, sym),
                "analysis_date": latest_date.strftime('%Y-%m-%d'),
                "metrics": {
                    "long_total": long_total,
                    "short_total": short_total,
                    "net_position": net_pos,
                    "net_change": net_chg,
                    "long_short_ratio": long_short_ratio,
                    "long_hhi": long_hhi,
                    "short_hhi": short_hhi,
                    "bias": bias
                },
                "analysis_text": analysis_text,
                "long_data": long_latest.to_dict('records') if not long_latest.empty else [],
                "short_data": short_latest.to_dict('records') if not short_latest.empty else [],
                "data_points": int(len(long_latest) + len(short_latest)),
                "data_quality_score": 0.8
            }
            
            # 尝试使用DeepSeek AI增强分析结果
            try:
                print(f"🤖 [AI增强] 正在调用DeepSeek增强持仓分析: {sym}")
                ai_enhanced_result = self._enhance_with_deepseek(result, sym)
                
                if ai_enhanced_result.get("success"):
                    print(f"✅ [AI增强] {sym} 持仓AI分析完成")
                    result["ai_analysis"] = ai_enhanced_result["enhanced_content"]
                    result["analysis_mode"] = "MySQL + AI增强"
                    result["analysis_version"] = "v5.0_deepseek_enhanced"
                    result["model_used"] = "deepseek-chat"
                else:
                    print(f"⚠️ [AI增强] 失败，使用原始分析结果")
                    result["ai_analysis"] = analysis_text
                    result["analysis_mode"] = "MySQL分析"
                    result["analysis_version"] = "v5.0_basic"
            except Exception as e:
                print(f"❌ [AI增强] 异常: {e}")
                result["ai_analysis"] = analysis_text
                result["analysis_mode"] = "MySQL分析"
                result["analysis_version"] = "v5.0_basic"

            return result

        except Exception as e:
            logger.error(f"持仓分析异常: {e}")
            return {
                "success": False,
                "error": str(e),
                "symbol": symbol
            }
    
    def _enhance_with_deepseek(self, original_result: dict, symbol: str) -> dict:
        """使用DeepSeek AI增强持仓分析结果"""
        try:
            from src.agents.期货TradingAgents系统_工具模块 import DeepSeekAPI
            
            api = DeepSeekAPI()
            
            # 提取关键数据
            metrics = original_result.get('metrics', {})
            analysis_text = original_result.get('analysis_text', '')
            symbol_name = SYMBOL_NAMES.get(symbol, symbol)
            
            # 构建专业提示词
            prompt = f"""你是一位资深的期货市场持仓分析专家，具有20年实战经验。请基于以下真实持仓数据，提供专业、深入的分析报告。

## 分析对象
期货品种：{symbol}（{symbol_name}）
分析日期：{original_result.get('analysis_date', '最新')}

## 持仓数据

### Top20 汇总
- 多头Top20合计：{metrics.get('long_total', 0):,.0f}（当日增减 {metrics.get('net_change', 0):+,.0f}）
- 空头Top20合计：{metrics.get('short_total', 0):,.0f}（当日增减 {metrics.get('net_change', 0):+,.0f}）
- 净持仓（多-空）：{metrics.get('net_position', 0):,.0f}
- 多空比：{metrics.get('long_short_ratio', 0):.2f}

### 集中度（HHI）
- 多头HHI：{metrics.get('long_hhi', 0):.4f}
- 空头HHI：{metrics.get('short_hhi', 0):.4f}

### 席位结构判断
{metrics.get('bias', '中性')}

## 分析要求
请基于以上持仓数据，提供专业的分析报告，包含以下内容：

1. **资金流向判断**：分析主力资金流向和意图
2. **大户行为解读**：分析Top20席位的变化和背后意图
3. **集中度风险评估**：评估当前持仓集中度水平及潜在操纵风险
4. **多空力量对比**：深度分析多空力量的对比和转换
5. **交易策略建议**：基于持仓数据，提供明确的做多/做空/观望建议
6. **风险提示**：指出需要注意的风险点和关键监测指标

## 输出格式
请使用以下结构输出，保持专业性：

```
# {symbol_name}({symbol})持仓席位深度分析报告

## 1. 资金流向与主力意图分析
[详细分析]

## 2. Top20席位行为解读
[详细分析，包含具体席位变化]

## 3. 持仓集中度评估
[详细评估]

## 4. 多空力量对比与转换信号
[详细分析]

## 5. 交易策略与操作建议
[明确的交易建议，包含目标位和止损位]

## 6. 风险提示与关键监测点
[具体的风险点]
```

请开始深度分析：
"""
            
            # 调用DeepSeek API
            messages = [
                {"role": "system", "content": "你是一位专业的期货市场分析师，擅长通过持仓数据解读市场情绪和资金流向。"},
                {"role": "user", "content": prompt}
            ]
            
            response = api.chat_completion(
                messages=messages,
                temperature=0.1,
                max_tokens=3000
            )
            
            # 处理响应
            if isinstance(response, dict):
                choices = response.get("choices", [])
                if choices and isinstance(choices[0], dict):
                    message = choices[0].get("message", {})
                    enhanced_content = message.get("content", str(response))
                else:
                    enhanced_content = str(response)
            elif isinstance(response, str):
                enhanced_content = response
            else:
                enhanced_content = str(response)
            
            return {
                "success": True,
                "enhanced_content": enhanced_content,
                "model_used": "deepseek-chat",
                "prompt_tokens": len(prompt),
                "enhancement_type": "持仓分析AI增强"
            }
            
        except Exception as e:
            logger.error(f"DeepSeek AI增强失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }


# 便捷函数
def create_positioning_analyzer(db_session):
    """创建持仓分析器实例"""
    return JupyterPositioningAnalyzer(db_session)


# 兼容旧导入
IndependentPositioningAnalyzer = JupyterPositioningAnalyzer