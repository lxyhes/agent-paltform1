#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
期货Trading Agents系统 - 基础架构
提供系统核心的数据结构和基础功能
"""

import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from pathlib import Path
from enum import Enum
import pandas as pd

import sys
import os
import asyncio
import traceback
from datetime import datetime

# ==========================================
# 1. 路径与配置强力修复
# ==========================================
try:
    # 尝试找到项目根目录
    current_file = os.path.abspath(__file__)
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_file))))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    # 导入配置并注入环境变量
    from config.secrets import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

    os.environ["DEEPSEEK_API_KEY"] = DEEPSEEK_API_KEY.strip()
    os.environ["DEEPSEEK_BASE_URL"] = DEEPSEEK_BASE_URL.strip()
except ImportError:
    print("⚠️ [基础架构] 无法加载 secrets，将依赖系统环境变量")
except Exception as e:
    print(f"⚠️ [基础架构] 路径修复异常: {e}")

# 导入分析模块
try:
    from qihuo.professional_positioning_ai_analyzer import ProfessionalPositioningAnalysisEngine
    from src.agents.期货TradingAgents系统_工具模块 import DeepSeekAPI
    from src.agents.analysts.technical_analyst import TechnicalAnalyst

    _IMPORT_SUCCESS = True
except ImportError as e:
    print(f"⚠️ [基础架构] 模块导入失败: {e}")
    _IMPORT_SUCCESS = False
    DeepSeekAPI = None
    ProfessionalPositioningAnalysisEngine = None
    TechnicalAnalyst = None

# 导入专业辩论、交易员、风控模块（使用延迟导入避免循环导入）
_PROFESSIONAL_MODULES_AVAILABLE = False
FuturesResearchManager = None
ProfessionalTrader = None
RiskManagementTeam = None
FuturesBullResearcher = None
FuturesBearResearcher = None

def _import_professional_modules():
    """延迟导入专业模块"""
    global _PROFESSIONAL_MODULES_AVAILABLE
    global FuturesResearchManager, ProfessionalTrader, RiskManagementTeam
    global FuturesBullResearcher, FuturesBearResearcher

    if _PROFESSIONAL_MODULES_AVAILABLE:
        print(f"✅ [基础架构] 专业模块已加载")
        return True

    try:
        print(f"🔄 [基础架构] 开始延迟导入专业模块...")
        from src.agents.期货TradingAgents系统_研究经理 import FuturesResearchManager as _ResearchManager
        from src.agents.期货TradingAgents系统_交易员 import FuturesTrader as _Trader
        from src.agents.期货TradingAgents系统_风险管理团队 import FuturesRiskManager as _RiskManager
        from src.agents.期货TradingAgents系统_看涨研究员 import FuturesBullResearcher as _BullResearcher
        from src.agents.期货TradingAgents系统_看跌研究员 import FuturesBearResearcher as _BearResearcher

        FuturesResearchManager = _ResearchManager
        ProfessionalTrader = _Trader
        RiskManagementTeam = _RiskManager
        FuturesBullResearcher = _BullResearcher
        FuturesBearResearcher = _BearResearcher

        _PROFESSIONAL_MODULES_AVAILABLE = True
        print(f"✅ [基础架构] 专业模块加载成功")
        return True
    except ImportError as e:
        print(f"⚠️ [基础架构] 专业模块导入失败: {e}")
        import traceback
        traceback.print_exc()
        _PROFESSIONAL_MODULES_AVAILABLE = False
        return False


# ============================================================================
# 1. 枚举定义
# ============================================================================

class AnalysisStatus(Enum):
    """分析状态枚举"""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class DebateStance(Enum):
    """辩论立场枚举"""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


# ============================================================================
# 2. 核心数据结构
# ============================================================================

@dataclass
class ModuleAnalysisResult:
    """模块分析结果"""
    module_name: str
    commodity: str
    analysis_date: str
    status: AnalysisStatus
    result_data: Dict[str, Any] = field(default_factory=dict)
    confidence_score: float = 0.0
    execution_time: float = 0.0
    error_message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class CrossModuleRelationship:
    """跨模块关系"""
    module1: str
    module2: str
    relationship_type: str
    strength: float
    description: str


@dataclass
class FuturesAnalysisState:
    """期货分析状态"""
    commodity: str
    analysis_date: str

    # 六大分析模块结果
    inventory_analysis: Optional[ModuleAnalysisResult] = None
    positioning_analysis: Optional[ModuleAnalysisResult] = None
    term_structure_analysis: Optional[ModuleAnalysisResult] = None
    technical_analysis: Optional[ModuleAnalysisResult] = None
    basis_analysis: Optional[ModuleAnalysisResult] = None
    news_analysis: Optional[ModuleAnalysisResult] = None

    # 跨模块关系
    cross_module_relationships: List[CrossModuleRelationship] = field(default_factory=list)

    # 元数据
    start_time: str = field(default_factory=lambda: datetime.now().isoformat())
    completion_time: Optional[str] = None
    total_execution_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_analysis_progress(self) -> float:
        """获取分析进度"""
        modules = [
            self.inventory_analysis,
            self.positioning_analysis,
            self.term_structure_analysis,
            self.technical_analysis,
            self.basis_analysis,
            self.news_analysis
        ]

        completed_count = sum(1 for module in modules if module and module.status == AnalysisStatus.COMPLETED)
        return completed_count / len(modules)

    def get_completed_modules(self) -> List[str]:
        """获取已完成模块列表"""
        completed = []
        modules = {
            'inventory': self.inventory_analysis,
            'positioning': self.positioning_analysis,
            'term_structure': self.term_structure_analysis,
            'technical': self.technical_analysis,
            'basis': self.basis_analysis,
            'news': self.news_analysis
        }

        for name, module in modules.items():
            if module and module.status == AnalysisStatus.COMPLETED:
                completed.append(name)

        return completed

    def get_module_result(self, module_name: str) -> Optional[ModuleAnalysisResult]:
        """获取指定模块结果"""
        module_map = {
            'inventory': self.inventory_analysis,
            'positioning': self.positioning_analysis,
            'term_structure': self.term_structure_analysis,
            'technical': self.technical_analysis,
            'basis': self.basis_analysis,
            'news': self.news_analysis
        }
        return module_map.get(module_name)

    def set_module_result(self, module_name: str, result: ModuleAnalysisResult):
        """设置模块结果"""
        if module_name == 'inventory':
            self.inventory_analysis = result
        elif module_name == 'positioning':
            self.positioning_analysis = result
        elif module_name == 'term_structure':
            self.term_structure_analysis = result
        elif module_name == 'technical':
            self.technical_analysis = result
        elif module_name == 'basis':
            self.basis_analysis = result
        elif module_name == 'news':
            self.news_analysis = result


# ============================================================================
# 3. 配置管理系统
# ============================================================================

class FuturesTradingAgentsConfig:
    """期货Trading Agents配置管理器"""

    def __init__(self, config_file: str = None, custom_config: Dict = None):
        self.config_file = config_file or "期货TradingAgents系统_配置文件.json"
        self.config = self._load_config()

        # 合并自定义配置
        if custom_config:
            self.config.update(custom_config)

        self._set_defaults()
            # 👇 ============== 核心修复：强制注入 secrets.py 中的 Key ==============
        try:
            # 尝试动态导入 secrets，解决路径问题
            import sys
            import os
            # 获取当前文件所在目录的上上上级目录 (项目根目录)
            current_path = os.path.dirname(os.path.abspath(__file__))
            root_path = os.path.dirname(os.path.dirname(os.path.dirname(current_path)))
            if root_path not in sys.path:
                sys.path.append(root_path)

            from config.secrets import DEEPSEEK_API_KEY

            if DEEPSEEK_API_KEY and "YOUR" not in DEEPSEEK_API_KEY:
                    # 确保字典结构存在
                    if "api_settings" not in self.config: self.config["api_settings"] = {}
                    if "deepseek" not in self.config["api_settings"]: self.config["api_settings"]["deepseek"] = {}

                    # 强制覆盖配置中的 Key
                    self.config["api_settings"]["deepseek"]["api_key"] = DEEPSEEK_API_KEY.strip()
                    # 同时更新环境变量，供 openai 库等使用
                    os.environ["DEEPSEEK_API_KEY"] = DEEPSEEK_API_KEY.strip()
                    print(f"✅ [配置中心] 已从 secrets.py 强制注入 API Key 到系统配置")
        except Exception as e:
                print(f"⚠️ [配置中心] Key 注入警告: {e}")



    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        config_path = Path(self.config_file)

        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"配置文件加载失败: {e}")
                return self._get_default_config()
        else:
            print(f"配置文件不存在: {config_path}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "data_root_dir": "qihuo/database",
            "results_dir": "qihuo/trading_agents_results",
            "logs_dir": "logs",
            "cache_dir": "cache",
            "supported_commodities": [
                "AG", "AU", "CU", "AL", "ZN", "PB", "NI", "SN", "RB", "HC", "I", "JM", "J",
                "BU", "FU", "RU", "NR", "L", "V", "PP", "EG", "TA", "MA", "CF", "SR", "RM",
                "OI", "M", "Y", "A", "C", "CS", "JD", "AP", "CJ", "SA", "FG", "SF", "SM",
                "ZC", "UR", "LH", "PF", "PK", "PS", "LC", "SI"
            ],
            "api_settings": {
                "deepseek": {
                    "api_key": "YOUR_DEEPSEEK_API_KEY_HERE",  # 请配置你的API密钥
                    "base_url": "https://api.deepseek.com",
                    "timeout": 120
                },
                "serper": {
                    "api_key": "YOUR_SERPER_API_KEY_HERE",  # 可选，用于新闻搜索
                    "base_url": "https://google.serper.dev/search"
                }
            },
            "analysis_settings": {
                "use_cache": True,
                "cache_duration": 3600,
                "max_retries": 3,
                "parallel_analysis": True
            },
            "logging": {
                "level": "INFO",
                "console_logging": True,
                "file_logging": True
            }
        }

    def _set_defaults(self):
        """设置默认值"""
        defaults = self._get_default_config()

        for key, value in defaults.items():
            if key not in self.config:
                self.config[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any):
        """设置配置值"""
        keys = key.split('.')
        config = self.config

        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return self.config


# ============================================================================
# 4. 分析整合器
# ============================================================================

class FuturesAnalysisIntegrator:
    """期货分析整合器 - 核心控制器"""

    def __init__(self, data_root_dir: str = None, config: Dict = None):
        self.data_root = data_root_dir
        self.config = config or {}
        # 初始化共享的 API 客户端
        if DeepSeekAPI is not None:
            self.llm_client = DeepSeekAPI()
        else:
            self.llm_client = None
            print("⚠️ [基础架构] DeepSeekAPI 不可用，LLM 功能将受限")
        self.logger = logging.getLogger("FuturesAnalysisIntegrator")

        # 支持的模块
        self.supported_modules = {
            'inventory': self._run_real_time_inventory_analysis,
            'positioning': self._run_real_time_positioning_analysis,
            'term_structure': self._run_real_time_term_structure_analysis,
            'technical': self._run_real_time_technical_analysis,
            'basis': self._run_real_time_basis_analysis,
            'news': self._run_real_time_news_analysis
        }

    async def collect_all_analyses(self, symbol, date_str, selected_modules: Optional[List[str]] = None):
        """
        收集分析师报告（Streamlit 兼容版）
        - 支持按 selected_modules 选择模块
        - 默认使用 supported_modules 中的实现（对应 Streamlit 适配器的输出 schema）
        - 提供详细的错误诊断和状态报告
        """
        print(f"🚀 [分析集成器] 启动全维度分析任务: {symbol} @ {date_str}")

        state = FuturesAnalysisState(commodity=symbol, analysis_date=date_str)

        modules_in_order = ["inventory", "positioning", "term_structure", "technical", "basis", "news"]
        requested = modules_in_order if selected_modules is None else selected_modules
        
        # 检查请求的模块是否在支持列表中
        unsupported_modules = [m for m in requested if m not in self.supported_modules]
        if unsupported_modules:
            print(f"⚠️ [分析集成器] 请求的模块不支持: {unsupported_modules}")
        
        modules_to_run = [m for m in modules_in_order if m in requested and m in self.supported_modules]

        if not modules_to_run:
            print(f"❌ [分析集成器] 没有可运行的分析模块")
            print(f"   请求的模块: {requested}")
            print(f"   支持的模块: {list(self.supported_modules.keys())}")
            
            for module_name in modules_in_order:
                if module_name in requested:
                    error_msg = f"模块 {module_name} 不在支持列表中"
                    if module_name in unsupported_modules:
                        error_msg = f"模块 {module_name} 未实现或初始化失败"
                    state.set_module_result(
                        module_name,
                        ModuleAnalysisResult(
                            module_name=module_name,
                            commodity=symbol,
                            analysis_date=date_str,
                            status=AnalysisStatus.FAILED,
                            error_message=error_msg,
                        ),
                    )
                else:
                    state.set_module_result(
                        module_name,
                        ModuleAnalysisResult(
                            module_name=module_name,
                            commodity=symbol,
                            analysis_date=date_str,
                            status=AnalysisStatus.NOT_STARTED,
                            error_message="未选择该模块",
                        ),
                    )
            state.completion_time = datetime.now().isoformat()
            state.total_execution_time = 0.0
            return state

        print(f"✅ [分析集成器] 准备运行 {len(modules_to_run)} 个分析模块: {modules_to_run}")

        parallel = bool(self.config.get("analysis_settings", {}).get("parallel_analysis", True))
        start_time = datetime.now()

        async def run_one(module_name: str) -> ModuleAnalysisResult:
            """运行单个分析模块，提供详细的错误诊断"""
            module_start = datetime.now()
            print(f"\n{'='*60}")
            print(f"📊 [分析集成器] 开始执行模块: {module_name}")
            print(f"{'='*60}")
            
            try:
                runner = self.supported_modules[module_name]
                print(f"✅ [分析集成器] 模块 {module_name} 找到执行器")
                
                result = await runner(symbol, date_str)
                
                module_time = (datetime.now() - module_start).total_seconds()
                print(f"⏱️ [分析集成器] 模块 {module_name} 执行时间: {module_time:.2f}秒")
                print(f"📊 [分析集成器] 模块 {module_name} 状态: {result.status}")
                
                if result.status == AnalysisStatus.FAILED:
                    print(f"❌ [分析集成器] 模块 {module_name} 失败原因: {result.error_message}")
                    # 添加诊断信息
                    if not hasattr(result, 'diagnostic_info'):
                        result.diagnostic_info = {
                            "module": module_name,
                            "symbol": symbol,
                            "date": date_str,
                            "execution_time": module_time,
                            "error_type": type(result.error_message).__name__ if isinstance(result.error_message, Exception) else "String"
                        }
                elif result.status == AnalysisStatus.COMPLETED:
                    print(f"✅ [分析集成器] 模块 {module_name} 执行成功")
                    if result.result_data:
                        print(f"   结果包含: {list(result.result_data.keys())}")
                
                return result
                
            except ImportError as e:
                module_time = (datetime.now() - module_start).total_seconds()
                error_msg = f"导入模块失败: {str(e)}\n请检查适配器文件是否存在或Python路径是否正确"
                print(f"❌ [分析集成器] 模块 {module_name} 导入失败: {str(e)}")
                return ModuleAnalysisResult(
                    module_name=module_name,
                    commodity=symbol,
                    analysis_date=date_str,
                    status=AnalysisStatus.FAILED,
                    error_message=error_msg,
                    execution_time=module_time,
                    diagnostic_info={
                        "error_type": "ImportError",
                        "error_details": str(e),
                        "module_name": module_name,
                        "execution_time": module_time
                    }
                )
            except AttributeError as e:
                module_time = (datetime.now() - module_start).total_seconds()
                error_msg = f"适配器接口错误: {str(e)}\n请检查适配器是否实现了必需的方法"
                print(f"❌ [分析集成器] 模块 {module_name} 接口错误: {str(e)}")
                return ModuleAnalysisResult(
                    module_name=module_name,
                    commodity=symbol,
                    analysis_date=date_str,
                    status=AnalysisStatus.FAILED,
                    error_message=error_msg,
                    execution_time=module_time,
                    diagnostic_info={
                        "error_type": "AttributeError",
                        "error_details": str(e),
                        "module_name": module_name,
                        "execution_time": module_time
                    }
                )
            except Exception as e:
                module_time = (datetime.now() - module_start).total_seconds()
                import traceback
                error_msg = f"执行失败: {str(e)}\n堆栈信息:\n{traceback.format_exc()}"
                print(f"❌ [分析集成器] 模块 {module_name} 执行异常: {str(e)}")
                print(f"   堆栈信息:\n{traceback.format_exc()}")
                return ModuleAnalysisResult(
                    module_name=module_name,
                    commodity=symbol,
                    analysis_date=date_str,
                    status=AnalysisStatus.FAILED,
                    error_message=error_msg,
                    execution_time=module_time,
                    diagnostic_info={
                        "error_type": type(e).__name__,
                        "error_details": str(e),
                        "module_name": module_name,
                        "execution_time": module_time,
                        "traceback": traceback.format_exc()
                    }
                )

        if parallel:
            print(f"🔄 [分析集成器] 使用并行模式运行模块")
            tasks = {m: asyncio.create_task(run_one(m)) for m in modules_to_run}
            for module_name, task in tasks.items():
                state.set_module_result(module_name, await task)
        else:
            print(f"🔄 [分析集成器] 使用串行模式运行模块")
            for module_name in modules_to_run:
                state.set_module_result(module_name, await run_one(module_name))

        # 处理未运行的模块
        for module_name in modules_in_order:
            if state.get_module_result(module_name) is None:
                if module_name in requested:
                    error_msg = f"模块 {module_name} 未执行，可能初始化失败或不在支持列表中"
                    print(f"⚠️ [分析集成器] 模块 {module_name} 未执行")
                    state.set_module_result(
                        module_name,
                        ModuleAnalysisResult(
                            module_name=module_name,
                            commodity=symbol,
                            analysis_date=date_str,
                            status=AnalysisStatus.FAILED,
                            error_message=error_msg,
                            execution_time=0.0
                        ),
                    )
                else:
                    state.set_module_result(
                        module_name,
                        ModuleAnalysisResult(
                            module_name=module_name,
                            commodity=symbol,
                            analysis_date=date_str,
                            status=AnalysisStatus.NOT_STARTED,
                            error_message="未选择该模块",
                        ),
                    )

        state.completion_time = datetime.now().isoformat()
        state.total_execution_time = (datetime.now() - start_time).total_seconds()
        
        # 打印汇总信息
        print(f"\n{'='*60}")
        print(f"📊 [分析集成器] 分析任务完成汇总")
        print(f"{'='*60}")
        for module_name in modules_in_order:
            result = state.get_module_result(module_name)
            status_emoji = "✅" if result.status == AnalysisStatus.COMPLETED else "❌"
            print(f"{status_emoji} {module_name}: {result.status}")
            if result.status == AnalysisStatus.FAILED:
                print(f"   失败原因: {result.error_message[:100]}...")
        
        print(f"⏱️ 总执行时间: {state.total_execution_time:.2f}秒")
        print(f"{'='*60}\n")
        
        return state

    async def _run_real_time_inventory_analysis(self, commodity: str, analysis_date: str) -> ModuleAnalysisResult:
        """运行实时库存分析"""
        start_time = datetime.now()
        print(f"📦 [库存分析] 开始分析: {commodity}")

        try:
            # 导入适配器
            try:
                from src.ui.components.streamlit_inventory_analysis_adapter import analyze_inventory_for_streamlit
                print(f"✅ [库存分析] 适配器导入成功")
            except ImportError as e1:
                try:
                    from streamlit_inventory_analysis_adapter import analyze_inventory_for_streamlit
                    print(f"✅ [库存分析] 适配器导入成功（本地路径）")
                except ImportError as e2:
                    error_msg = f"无法导入库存分析适配器\n尝试1: {str(e1)}\n尝试2: {str(e2)}"
                    print(f"❌ [库存分析] {error_msg}")
                    return ModuleAnalysisResult(
                        module_name="inventory",
                        commodity=commodity,
                        analysis_date=analysis_date,
                        status=AnalysisStatus.FAILED,
                        error_message=error_msg,
                        execution_time=(datetime.now() - start_time).total_seconds(),
                        diagnostic_info={
                            "import_error_1": str(e1),
                            "import_error_2": str(e2),
                            "suggestion": "请检查 src/ui/components/streamlit_inventory_analysis_adapter.py 文件是否存在"
                        }
                    )

            # 调用分析
            print(f"🔄 [库存分析] 调用分析函数...")
            result_data = await analyze_inventory_for_streamlit(commodity, analysis_date, use_ultimate=True)

            # 计算执行时间
            execution_time = (datetime.now() - start_time).total_seconds()
            print(f"⏱️ [库存分析] 分析完成，耗时: {execution_time:.2f}秒")

            # 构建结果
            if result_data.get("success", False):
                print(f"✅ [库存分析] 分析成功")
                return ModuleAnalysisResult(
                    module_name="inventory",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.COMPLETED,
                    result_data=result_data,
                    confidence_score=result_data.get("confidence_score", 0.75),
                    execution_time=execution_time
                )
            else:
                error_text = result_data.get("error", "未知错误") if isinstance(result_data, dict) else "未知错误"
                print(f"❌ [库存分析] 分析失败: {error_text}")
                
                # 检查是否是数据缺失问题
                if any(k in str(error_text) for k in ["暂无", "无数据", "缺失", "empty", "not found"]):
                    print(f"⚠️ [库存分析] 数据缺失，尝试使用模拟数据")
                    # 返回部分成功，使用降级模式
                    patched = dict(result_data) if isinstance(result_data, dict) else {"error": str(error_text)}
                    patched.setdefault("analysis_content", "库存数据缺失，已使用降级模式进行分析。")
                    patched.setdefault("confidence_score", 0.5)
                    patched["success"] = True
                    patched["analysis_mode"] = "降级模式"
                    print(f"✅ [库存分析] 降级模式分析完成")
                    return ModuleAnalysisResult(
                        module_name="inventory",
                        commodity=commodity,
                        analysis_date=analysis_date,
                        status=AnalysisStatus.COMPLETED,
                        result_data=patched,
                        confidence_score=patched.get("confidence_score", 0.5),
                        execution_time=execution_time,
                        warning_message="使用降级模式，数据可能不完整"
                    )
                else:
                    # 真正的错误
                    return ModuleAnalysisResult(
                        module_name="inventory",
                        commodity=commodity,
                        analysis_date=analysis_date,
                        status=AnalysisStatus.FAILED,
                        error_message=error_text,
                        execution_time=execution_time,
                        diagnostic_info={
                            "result_keys": list(result_data.keys()) if isinstance(result_data, dict) else "not_dict",
                            "full_error": str(result_data)
                        }
                    )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            import traceback
            error_msg = f"库存分析过程中发生异常: {str(e)}\n堆栈信息:\n{traceback.format_exc()}"
            print(f"❌ [库存分析] 异常: {str(e)}")
            print(f"   堆栈信息:\n{traceback.format_exc()}")
            return ModuleAnalysisResult(
                module_name="inventory",
                commodity=commodity,
                analysis_date=analysis_date,
                status=AnalysisStatus.FAILED,
                error_message=error_msg,
                execution_time=execution_time,
                diagnostic_info={
                    "error_type": type(e).__name__,
                    "traceback": traceback.format_exc()
                }
            )

    async def _run_real_time_positioning_analysis(self, commodity: str, analysis_date: str) -> ModuleAnalysisResult:
        """运行实时持仓分析（改进版 - 支持5大策略）"""
        start_time = datetime.now()

        try:
            # 导入改进版适配器
            from src.ui.components.streamlit_improved_positioning_adapter import \
                analyze_improved_positioning_for_streamlit

            # 调用分析（同步函数，在线程池中运行以避免阻塞）
            import asyncio
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            result_data = await loop.run_in_executor(
                None,
                lambda: analyze_improved_positioning_for_streamlit(commodity, analysis_date, use_reasoner=True)
            )

            # 计算执行时间
            execution_time = (datetime.now() - start_time).total_seconds()

            # 构建结果
            if result_data.get("success", False):
                return ModuleAnalysisResult(
                    module_name="positioning",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.COMPLETED,
                    result_data=result_data,
                    confidence_score=result_data.get("overall_confidence", 0.75),
                    execution_time=execution_time
                )
            else:
                return ModuleAnalysisResult(
                    module_name="positioning",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.FAILED,
                    error_message=result_data.get("error", "未知错误"),
                    execution_time=execution_time
                )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return ModuleAnalysisResult(
                module_name="positioning",
                commodity=commodity,
                analysis_date=analysis_date,
                status=AnalysisStatus.FAILED,
                error_message=str(e),
                execution_time=execution_time
            )

    async def _run_real_time_term_structure_analysis(self, commodity: str, analysis_date: str) -> ModuleAnalysisResult:
        """运行实时期限结构分析"""
        start_time = datetime.now()

        try:
            # 导入适配器
            from src.ui.components.streamlit_ultimate_term_structure_adapter import \
                StreamlitUltimateTermStructureAdapter

            # 调用分析（非异步函数）
            adapter = StreamlitUltimateTermStructureAdapter()
            result_data = adapter.analyze_variety_for_streamlit(commodity, analysis_date)

            # 计算执行时间
            execution_time = (datetime.now() - start_time).total_seconds()

            # 构建结果
            if result_data.get("success", False):
                return ModuleAnalysisResult(
                    module_name="term_structure",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.COMPLETED,
                    result_data=result_data,
                    confidence_score=result_data.get("confidence_score", 0.85),
                    execution_time=execution_time
                )
            else:
                return ModuleAnalysisResult(
                    module_name="term_structure",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.FAILED,
                    error_message=result_data.get("error", "未知错误"),
                    execution_time=execution_time
                )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return ModuleAnalysisResult(
                module_name="term_structure",
                commodity=commodity,
                analysis_date=analysis_date,
                status=AnalysisStatus.FAILED,
                error_message=str(e),
                execution_time=execution_time
            )

    async def _run_real_time_technical_analysis(self, commodity: str, analysis_date: str) -> ModuleAnalysisResult:
        """运行实时技术分析"""
        start_time = datetime.now()

        try:
            # 导入适配器
            from src.ui.components.streamlit_enhanced_technical_adapter import analyze_technical_for_streamlit

            # 调用分析
            result_data = await analyze_technical_for_streamlit(commodity, analysis_date)

            # 计算执行时间
            execution_time = (datetime.now() - start_time).total_seconds()

            # 构建结果
            if result_data.get("success", False):
                return ModuleAnalysisResult(
                    module_name="technical",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.COMPLETED,
                    result_data=result_data,
                    confidence_score=result_data.get("confidence_score", 0.7),
                    execution_time=execution_time
                )
            else:
                return ModuleAnalysisResult(
                    module_name="technical",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.FAILED,
                    error_message=result_data.get("error", "未知错误"),
                    execution_time=execution_time
                )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return ModuleAnalysisResult(
                module_name="technical",
                commodity=commodity,
                analysis_date=analysis_date,
                status=AnalysisStatus.FAILED,
                error_message=str(e),
                execution_time=execution_time
            )

    async def _run_real_time_basis_analysis(self, commodity: str, analysis_date: str) -> ModuleAnalysisResult:
        """运行实时基差分析"""
        start_time = datetime.now()

        try:
            # 导入适配器
            # 导入适配器
            from src.ui.components.streamlit_basis_analysis_adapter import analyze_basis_for_streamlit

            # 调用分析
            result_data = await analyze_basis_for_streamlit(commodity, analysis_date)

            # 计算执行时间
            execution_time = (datetime.now() - start_time).total_seconds()

            # 构建结果
            if result_data.get("success", False):
                return ModuleAnalysisResult(
                    module_name="basis",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.COMPLETED,
                    result_data=result_data,
                    confidence_score=result_data.get("confidence_score", 0.75),
                    execution_time=execution_time
                )
            else:
                return ModuleAnalysisResult(
                    module_name="basis",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.FAILED,
                    error_message=result_data.get("error", "未知错误"),
                    execution_time=execution_time
                )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return ModuleAnalysisResult(
                module_name="basis",
                commodity=commodity,
                analysis_date=analysis_date,
                status=AnalysisStatus.FAILED,
                error_message=str(e),
                execution_time=execution_time
            )

    async def _run_real_time_news_analysis(self, commodity: str, analysis_date: str) -> ModuleAnalysisResult:
        """运行实时新闻分析"""
        start_time = datetime.now()

        try:
            # 导入适配器
            from src.ui.components.streamlit_improved_news_adapter import analyze_improved_news_for_streamlit

            # 获取API密钥（使用self.config而不是config）
            api_key = self.config.get("api_settings", {}).get("deepseek", {}).get("api_key", "YOUR_API_KEY")

            # 调用分析
            result_data = analyze_improved_news_for_streamlit(commodity, api_key, analysis_date)

            # 计算执行时间
            execution_time = (datetime.now() - start_time).total_seconds()

            # 构建结果
            if result_data.get("success", False):
                return ModuleAnalysisResult(
                    module_name="news",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.COMPLETED,
                    result_data=result_data,
                    confidence_score=result_data.get("confidence_score", 0.65),
                    execution_time=execution_time
                )
            else:
                return ModuleAnalysisResult(
                    module_name="news",
                    commodity=commodity,
                    analysis_date=analysis_date,
                    status=AnalysisStatus.FAILED,
                    error_message=result_data.get("error", "未知错误"),
                    execution_time=execution_time
                )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return ModuleAnalysisResult(
                module_name="news",
                commodity=commodity,
                analysis_date=analysis_date,
                status=AnalysisStatus.FAILED,
                error_message=str(e),
                execution_time=execution_time
            )

    async def run_complete_analysis_flow(self, analysis_state: FuturesAnalysisState) -> Dict[str, Any]:
        """运行完整的分析流程：基础分析 + 辩论风控决策"""
        # 这里的 analysis_state 必须是对象
        commodity = analysis_state.commodity
        analysis_date = analysis_state.analysis_date

        self.logger.info(f"开始{commodity}完整分析流程")

        try:
            # 第2阶段：辩论风控决策
            self.logger.info("第2阶段：执行辩论风控决策分析")
            debate_result = await self.run_optimized_debate_risk_decision(analysis_state)

            final_result = {
                "commodity": commodity,
                "analysis_date": analysis_date,
                "process_timestamp": datetime.now().isoformat(),
                "inventory_analysis": analysis_state.inventory_analysis,
                "positioning_analysis": analysis_state.positioning_analysis,
                "technical_analysis": analysis_state.technical_analysis,
                "debate_result": debate_result.get("debate_result"),
                "risk_assessment": debate_result.get("risk_assessment"),
                "trading_decision": debate_result.get("trading_decision"),
                "executive_decision": debate_result.get("executive_decision"),
                "success": True
            }
            return final_result

        except Exception as e:
            self.logger.error(f"{commodity}完整分析流程失败: {e}")
            traceback.print_exc()
            return {
                "commodity": commodity,
                "success": False,
                "error": str(e)
            }

    async def run_professional_debate_risk_decision(self, analysis_state: FuturesAnalysisState,
                                                debate_rounds: int = 3) -> Dict[str, Any]:
        """运行专业版辩论风控决策分析（调用真正的专业模块）"""
        try:
            commodity = analysis_state.commodity
            analysis_date = analysis_state.analysis_date

            self.logger.info(f"开始 {commodity} 专业版辩论风控决策分析...")

            # 延迟导入专业模块
            if not _import_professional_modules():
                self.logger.warning("专业模块不可用，使用简化版本")
                return await self._run_simplified_debate_risk_decision(analysis_state, debate_rounds)

            # 1. 创建看涨和看跌研究员
            bull_researcher = FuturesBullResearcher(self.config.to_dict())
            bear_researcher = FuturesBearResearcher(self.config.to_dict())

            # 2. 让研究员分析数据
            self.logger.info("步骤1: 看涨研究员分析...")
            bull_result = await bull_researcher.analyze_market(analysis_state)

            self.logger.info("步骤2: 看跌研究员分析...")
            bear_result = await bear_researcher.analyze_market(analysis_state)

            # 3. 研究经理主持辩论
            self.logger.info("步骤3: 研究经理主持辩论...")
            research_manager = FuturesResearchManager(self.config.to_dict())
            debate_result = await research_manager.manage_research_debate(
                analysis_state, bull_result, bear_result
            )

            # 4. 交易员制定交易决策
            self.logger.info("步骤4: 专业交易员制定交易决策...")
            trader = FuturesTrader(self.config.to_dict())
            trading_decision = await trader.make_trading_decision(
                analysis_state,
                debate_result.final_consensus,
                debate_result
            )

            # 5. 风控团队评估风险
            self.logger.info("步骤5: 风控团队评估风险...")
            risk_manager = FuturesRiskManager(self.config.to_dict())
            risk_assessment = await risk_manager.conduct_risk_assessment(
                trading_decision,
                analysis_state
            )

            # 6. 构建完整的CIO决策数据
            executive_decision = self._build_professional_executive_decision(
                commodity,
                debate_result,
                trading_decision,
                risk_assessment
            )

            result = {
                "debate_result": {
                    "success": True,
                    "bullish_analysis": asdict(bull_result) if hasattr(bull_result, '__dict__') else str(bull_result),
                    "bearish_analysis": asdict(bear_result) if hasattr(bear_result, '__dict__') else str(bear_result),
                    "debate_rounds": [asdict(round_data) for round_data in debate_result.debate_rounds] if debate_result.debate_rounds else [],
                    "consensus": asdict(debate_result.final_consensus) if debate_result.final_consensus else {}
                },
                "trading_decision": asdict(trading_decision) if hasattr(trading_decision, '__dict__') else str(trading_decision),
                "risk_assessment": asdict(risk_assessment) if hasattr(risk_assessment, '__dict__') else str(risk_assessment),
                "decision_section": executive_decision,
                "success": True,
                "is_professional_version": True
            }

            self.logger.info(f"{commodity} 专业版辩论风控决策分析完成")
            return result

        except Exception as e:
            self.logger.error(f"专业版辩论风控决策分析失败: {e}")
            import traceback
            traceback.print_exc()

            # 回退到简化版本
            self.logger.info("回退到简化版本")
            return await self.run_optimized_debate_risk_decision(analysis_state, debate_rounds)

    def _build_professional_executive_decision(self, commodity: str, debate_result: Any,
                                              trading_decision: Any, risk_assessment: Any) -> Dict[str, Any]:
        """构建专业版执行决策"""
        try:
            # 从交易决策中提取关键信息
            if hasattr(trading_decision, 'trading_signal'):
                signal = trading_decision.trading_signal
                final_decision = signal.direction.value if hasattr(signal, 'direction') else "观望"
                confidence = signal.confidence if hasattr(signal, 'confidence') else 0.5
            else:
                final_decision = "观望"
                confidence = 0.5

            # 从风控评估中提取风险信息
            if hasattr(risk_assessment, 'final_risk_level'):
                risk_level = risk_assessment.final_risk_level.value if hasattr(risk_assessment.final_risk_level, 'value') else str(risk_assessment.final_risk_level)
            else:
                risk_level = "中等"

            # 构建完整的执行决策
            return {
                "final_decision": final_decision,
                "position_size": getattr(trading_decision, 'position_sizing', {}).get('position_percentage', 0.2) if hasattr(trading_decision, 'position_sizing') else 0.2,
                "confidence": confidence,
                "rationale": getattr(trading_decision, 'trader_reasoning', "基于专业分析") if hasattr(trading_decision, 'trader_reasoning') else "基于专业分析",
                "execution_plan": getattr(trading_decision, 'execution_plan', {}).get('detailed_plan', "标准执行计划") if hasattr(trading_decision, 'execution_plan') else "标准执行计划",
                "monitoring_points": getattr(trading_decision, 'monitoring_indicators', []) if hasattr(trading_decision, 'monitoring_indicators') else [],
                "cio_statement": f"基于{len(debate_result.debate_rounds) if hasattr(debate_result, 'debate_rounds') else 0}轮专业辩论，{final_decision}策略，风险等级{risk_level}",
                "directional_view": final_decision,
                "directional_confidence": confidence,
                "operational_confidence": confidence * 0.9,
                "risk_level": risk_level,
                "is_professional_version": True
            }
        except Exception as e:
            self.logger.error(f"构建专业版执行决策失败: {e}")
            # 返回基础版本
            return {
                "final_decision": "观望",
                "position_size": 0.1,
                "confidence": 0.3,
                "rationale": "专业分析回退到基础版本",
                "execution_plan": "谨慎执行",
                "monitoring_points": [],
                "cio_statement": "由于专业分析失败，采用保守策略",
                "is_professional_version": False
            }

    async def run_optimized_debate_risk_decision(self, analysis_state: FuturesAnalysisState,
                                                 debate_rounds: int = 3) -> Dict[str, Any]:
        """运行优化版辩论风控决策分析（优先使用专业模块）"""
        # 优先使用专业版本
        if _PROFESSIONAL_MODULES_AVAILABLE:
            self.logger.info("使用专业版辩论风控决策分析")
            return await self.run_professional_debate_risk_decision(analysis_state, debate_rounds)
        else:
            self.logger.info("使用简化版辩论风控决策分析")
            return await self._run_simplified_debate_risk_decision(analysis_state, debate_rounds)

    async def _run_simplified_debate_risk_decision(self, analysis_state: FuturesAnalysisState,
                                                   debate_rounds: int = 3) -> Dict[str, Any]:
        """运行简化版辩论风控决策分析（原有逻辑）"""
        try:
            commodity = analysis_state.commodity
            analysis_date = analysis_state.analysis_date

            self.logger.info(f"开始 {commodity} 辩论风控决策分析...")

            # 获取各项分析结果
            inventory = analysis_state.inventory_analysis or {}
            positioning = analysis_state.positioning_analysis or {}
            technical = analysis_state.technical_analysis or {}
            basis = analysis_state.basis_analysis or {}
            news = analysis_state.news_analysis or {}

            # 1. 生成辩论结果
            debate_result = self._generate_debate_result(commodity, inventory, positioning, technical, basis, news)

            # 2. 生成风险评估
            risk_assessment = self._generate_risk_assessment(commodity, inventory, positioning, technical, debate_result)

            # 3. 生成交易决策
            trading_decision = self._generate_trading_decision(commodity, debate_result, risk_assessment)

            # 4. 生成执行决策（CIO决策）
            decision_section = self._generate_executive_decision(commodity, trading_decision, risk_assessment)

            result = {
                "debate_result": debate_result,
                "risk_assessment": risk_assessment,
                "trading_decision": trading_decision,
                "decision_section": decision_section,
                # 添加debate_section供Streamlit使用（激烈辩论）
                "debate_section": debate_result,
                # 添加trading_section供Streamlit使用（专业交易员）
                "trading_section": trading_decision,
                # 添加risk_section供Streamlit使用（专业风控）
                "risk_section": risk_assessment,
                # 添加executive_decision兼容旧代码
                "executive_decision": decision_section,
                "success": True
            }

            self.logger.info(f"{commodity} 辩论风控决策分析完成")
            return result

        except Exception as e:
            self.logger.error(f"辩论风控决策分析失败: {e}")
            traceback.print_exc()
            return {
                "debate_result": {"error": str(e)},
                "risk_assessment": {"error": str(e)},
                "trading_decision": {"error": str(e)},
                "decision_section": {"error": str(e)},
                "success": False
            }

    def _generate_debate_result(self, commodity: str, inventory: ModuleAnalysisResult, positioning: ModuleAnalysisResult,
                               technical: ModuleAnalysisResult, basis: ModuleAnalysisResult, news: ModuleAnalysisResult) -> Dict[str, Any]:
        """生成辩论结果"""
        # 看涨观点
        bullish_score = 0
        bullish_points = []

        # 看跌观点
        bearish_score = 0
        bearish_points = []

        # 库存分析
        if inventory and inventory.result_data:
            inv_data = inventory.result_data
            inv_trend = inv_data.get('trend', inv_data.get('analysis_content', ''))
            if '去库' in inv_trend or '下降' in inv_trend:
                bullish_score += 2
                bullish_points.append(f"库存下降，供应偏紧")
            elif '累库' in inv_trend or '上升' in inv_trend:
                bearish_score += 2
                bearish_points.append(f"库存上升，供应充足")

        # 持仓分析
        if positioning and positioning.result_data:
            pos_data = positioning.result_data
            bias = pos_data.get('bias', pos_data.get('structured_analysis', {}).get('spider_web_summary', {}).get('signal', ''))
            if '偏多' in bias or '多' in bias:
                bullish_score += 2
                bullish_points.append(f"持仓偏多，资金做多意愿强")
            elif '偏空' in bias or '空' in bias:
                bearish_score += 2
                bearish_points.append(f"持仓偏空，资金做空意愿强")

        # 技术分析
        if technical and technical.result_data:
            tech_data = technical.result_data
            trend = tech_data.get('trend', tech_data.get('report', ''))
            if '上涨' in trend or '看涨' in trend:
                bullish_score += 2
                bullish_points.append(f"技术面上涨趋势")
            elif '下跌' in trend or '看跌' in trend:
                bearish_score += 2
                bearish_points.append(f"技术面下跌趋势")

        # 基差分析
        if basis and basis.result_data:
            basis_data = basis.result_data
            basis_status = basis_data.get('status', basis_data.get('analysis_content', ''))
            if '现货升水' in basis_status or 'back' in basis_status.lower():
                bullish_score += 1
                bullish_points.append(f"现货升水，近月合约偏强")
            elif '现货贴水' in basis_status or 'contango' in basis_status.lower():
                bearish_score += 1
                bearish_points.append(f"现货贴水，近月合约偏弱")

        # 新闻分析
        if news and news.result_data:
            news_data = news.result_data
            sentiment = news_data.get('sentiment', news_data.get('structured_analysis', {}).get('overall_sentiment', ''))
            if '积极' in sentiment or '利多' in sentiment or 'positive' in sentiment.lower():
                bullish_score += 1
                bullish_points.append(f"新闻情绪偏多")
            elif '消极' in sentiment or '利空' in sentiment or 'negative' in sentiment.lower():
                bearish_score += 1
                bearish_points.append(f"新闻情绪偏空")

        # 确定胜者
        if bullish_score > bearish_score:
            winner = "看涨"
            winner_score = bullish_score
            loser_score = bearish_score
        elif bearish_score > bullish_score:
            winner = "看跌"
            winner_score = bearish_score
            loser_score = bullish_score
        else:
            winner = "中性"
            winner_score = bullish_score
            loser_score = bearish_score

        return {
            "winner": winner,
            "scores": {
                "bull": bullish_score,
                "bear": bearish_score
            },
            "bullish_points": bullish_points,
            "bearish_points": bearish_points,
            "summary": f"辩论结果：{winner}方获胜（{winner_score} vs {loser_score}分）",
            "rounds": [
                {
                    "bull_arg": "、".join(bullish_points) if bullish_points else "无明显看涨因素",
                    "bear_arg": "、".join(bearish_points) if bearish_points else "无明显看跌因素",
                    "winner": winner
                }
            ]
        }

    def _generate_risk_assessment(self, commodity: str, inventory: Dict, positioning: Dict,
                                  technical: Dict, debate_result: Dict) -> Dict[str, Any]:
        """生成风险评估"""
        winner = debate_result.get('winner', '中性')
        bull_score = debate_result.get('scores', {}).get('bull', 0)
        bear_score = debate_result.get('scores', {}).get('bear', 0)

        # 计算信心度
        total_score = bull_score + bear_score
        if total_score > 0:
            confidence = abs(bull_score - bear_score) / total_score
        else:
            confidence = 0

        # 风险等级
        if confidence >= 0.6:
            risk_level = "低风险"
        elif confidence >= 0.3:
            risk_level = "中等风险"
        else:
            risk_level = "高风险"

        # 持仓限制
        if confidence >= 0.6:
            position_limit = 0.3  # 30%
        elif confidence >= 0.3:
            position_limit = 0.2  # 20%
        else:
            position_limit = 0.1  # 10%

        # 止损设置
        if winner == "看涨":
            stop_loss = "下方2%"
        elif winner == "看跌":
            stop_loss = "上方2%"
        else:
            stop_loss = "双向1%"

        return {
            "overall_risk": risk_level,
            "confidence": confidence,
            "position_limit": position_limit,
            "stop_loss": stop_loss,
            "manager_opinion": f"基于多维度分析，当前{risk_level}。{winner}趋势信心度{confidence*100:.1f}%，建议仓位控制在{position_limit*100:.0f}%以内，止损设置为{stop_loss}。"
        }

    def _generate_trading_decision(self, commodity: str, debate_result: Dict,
                                  risk_assessment: Dict) -> Dict[str, Any]:
        """生成交易决策"""
        winner = debate_result.get('winner', '中性')
        confidence = risk_assessment.get('confidence', 0)

        # 策略类型
        if winner == "看涨" and confidence >= 0.5:
            strategy_type = "逢低做多"
        elif winner == "看跌" and confidence >= 0.5:
            strategy_type = "逢高做空"
        else:
            strategy_type = "观望"

        # 仓位大小
        if confidence >= 0.6:
            position_size = 0.3
        elif confidence >= 0.3:
            position_size = 0.2
        else:
            position_size = 0.1

        # 风险收益比
        if confidence >= 0.6:
            risk_reward = "1:3"
        elif confidence >= 0.3:
            risk_reward = "1:2"
        else:
            risk_reward = "1:1"

        # 时间周期
        time_horizon = "中期"

        # 推理
        reasoning = debate_result.get('summary', '综合分析')

        # 入场点
        if winner == "看涨":
            entry_points = ["回调至支撑位", "突破关键阻力位"]
        elif winner == "看跌":
            entry_points = ["反弹至阻力位", "跌破关键支撑位"]
        else:
            entry_points = ["等待明确信号"]

        # 出场点
        if winner == "看涨":
            exit_points = ["达到目标位", "趋势反转信号"]
        elif winner == "看跌":
            exit_points = ["达到目标位", "趋势反转信号"]
        else:
            exit_points = ["观望为主"]

        # 具体合约
        specific_contracts = [f"{commodity}主力合约"]

        # 执行计划
        execution_plan = f"采取{strategy_type}策略，仓位{position_size*100:.0f}%，风险收益比{risk_reward}，{time_horizon}持有"

        # 市场条件
        market_conditions = f"当前{winner}趋势，信心度{confidence*100:.1f}%"

        return {
            "strategy_type": strategy_type,
            "position_size": position_size,
            "risk_reward_ratio": risk_reward,
            "time_horizon": time_horizon,
            "reasoning": reasoning,
            "entry_points": entry_points,
            "exit_points": exit_points,
            "specific_contracts": specific_contracts,
            "execution_plan": execution_plan,
            "market_conditions": market_conditions
        }

    def _generate_executive_decision(self, commodity: str, trading_decision: Dict,
                                    risk_assessment: Dict) -> Dict[str, Any]:
        """生成执行决策"""
        strategy = trading_decision.get('strategy_type', '观望')
        position_size = trading_decision.get('position_size', 0)
        confidence = risk_assessment.get('confidence', 0)

        # 最终决策
        if strategy == "逢低做多":
            final_decision = "做多"
        elif strategy == "逢高做空":
            final_decision = "做空"
        else:
            final_decision = "持有观望"

        # 信心度
        if confidence >= 0.7:
            confidence_text = "高"
        elif confidence >= 0.5:
            confidence_text = "中"
        else:
            confidence_text = "低"

        # 理由
        rationale = [
            f"策略: {strategy}",
            f"信心度: {confidence_text}",
            f"仓位: {position_size*100:.0f}%"
        ]

        # 执行计划
        execution_plan = trading_decision.get('execution_plan', '观望为主')

        # 监控点
        monitoring_points = [
            "价格走势监控",
            "成交量变化",
            "持仓变化",
            "新闻动态"
        ]

        # CIO声明
        cio_statement = f"基于综合分析，建议{final_decision}。当前{strategy}策略，信心度{confidence_text}，严格执行风险管理，{execution_plan}。"

        return {
            "final_decision": final_decision,
            "position_size": position_size,
            "confidence": confidence_text,
            "rationale": rationale,
            "execution_plan": execution_plan,
            "monitoring_points": monitoring_points,
            "cio_statement": cio_statement
        }

    def convert_numeric_to_text_confidence(self, confidence_value) -> str:
        """将数值信心度转换为文字格式"""
        if isinstance(confidence_value, (int, float)):
            if confidence_value >= 0.7:
                return "高"
            elif confidence_value >= 0.5:
                return "中"
            else:
                return "低"
        else:
            return str(confidence_value)  # 如果已经是文字，直接返回

    def _convert_result_for_streamlit(self, result) -> Dict:
        """将OptimizedTradingAgentsSystem的结果转换为Streamlit界面期望的格式"""
        try:
            # 转换辩论结果
            debate_result = result.get("debate_result", {})
            debate_section = {
                "winner": str(debate_result.get("final_winner", "未知")),
                "scores": {
                    "bull": debate_result.get("bull_score", 0.0),
                    "bear": debate_result.get("bear_score", 0.0)
                },
                "summary": debate_result.get("debate_summary", "暂无总结"),
                "rounds": debate_result.get("detailed_rounds", [])
            }

            # 转换交易员决策
            trading_decision = result.get("trading_decision", {})
            trading_section = {
                "strategy_type": trading_decision.get("strategy_type", "未知"),
                "position_size": trading_decision.get("position_size", "未知"),
                "risk_reward_ratio": trading_decision.get("risk_reward_ratio", "未知"),
                "time_horizon": trading_decision.get("time_horizon", "未知"),
                "reasoning": trading_decision.get("reasoning", "暂无逻辑"),
                "entry_points": trading_decision.get("entry_points", []),
                "exit_points": trading_decision.get("exit_points", []),
                "specific_contracts": trading_decision.get("specific_contracts", []),
                "execution_plan": trading_decision.get("execution_plan", "暂无执行计划"),
                "market_conditions": trading_decision.get("market_conditions", "暂无市场条件分析")
            }

            # 转换风险评估 - 修复：从正确位置提取风控经理意见
            risk_assessment = result.get("risk_assessment", {})

            # 获取风控经理的推理意见
            risk_manager_decision = risk_assessment.get("risk_manager_decision", {})
            manager_reasoning = risk_manager_decision.get("reasoning", "暂无意见")

            # 构建风险评估结果 - 修复：正确提取风险等级和仓位限制
            overall_risk_level = risk_assessment.get("overall_risk_level")
            if hasattr(overall_risk_level, 'value'):
                # 枚举对象，获取其值
                overall_risk_text = overall_risk_level.value
            else:
                overall_risk_text = str(overall_risk_level) if overall_risk_level else "未知"

            # ✅ 修复：键名应该是position_limit而不是position_size_limit
            position_size_limit = risk_assessment.get("position_limit", "未设定")  # 从字典获取
            if isinstance(position_size_limit, (int, float)):
                # 处理数值型（如0.05 = 5%），确保不会为0
                if position_size_limit <= 0:
                    position_size_limit = 0.03  # 风控最低限制3%
                position_limit_text = f"{position_size_limit * 100:.1f}%"
            elif isinstance(position_size_limit, str) and position_size_limit not in ["", "0", "0.0", "待评估"]:
                # 处理字符串型（如"5-8%"）
                position_limit_text = position_size_limit
            else:
                # 🔥 风控绝不允许"待评估"，必须给出具体限制
                position_limit_text = "3.0%"  # 保守的风控标准

            # 🔥 修复：正确访问RiskAssessment对象的属性
            if hasattr(risk_assessment, '__dict__'):
                # RiskAssessment对象，通过属性访问
                stop_loss_advice = getattr(risk_assessment, 'stop_loss_level', 0.02)
                manager_opinion = getattr(risk_assessment, 'risk_manager_opinion', '暂无意见')
                key_factors = getattr(risk_assessment, 'key_risk_factors', ["市场波动风险", "流动性风险", "杠杆风险"])
                mitigation_measures = getattr(risk_assessment, 'risk_mitigation', [
                    "严格执行三级风控体系",
                    "实时监控仓位和止损",
                    "定期评估市场变化",
                    "及时调整风控参数"
                ])
            else:
                # 字典类型，通过键访问
                stop_loss_advice = risk_assessment.get("stop_loss_level", 0.02)
                manager_opinion = risk_assessment.get("risk_manager_opinion", "暂无意见")
                key_factors = risk_assessment.get("key_risk_factors", ["市场波动风险", "流动性风险", "杠杆风险"])
                mitigation_measures = risk_assessment.get("risk_mitigation", [
                    "严格执行三级风控体系",
                    "实时监控仓位和止损",
                    "定期评估市场变化",
                    "及时调整风控参数"
                ])

            # 格式化止损建议
            if isinstance(stop_loss_advice, (int, float)):
                stop_loss_text = f"建议止损位: {stop_loss_advice:.1%}"
            else:
                stop_loss_text = str(stop_loss_advice)

            risk_section = {
                "overall_risk": overall_risk_text,
                "position_limit": position_limit_text,
                "stop_loss": stop_loss_text,
                "manager_opinion": manager_opinion,
                "key_factors": key_factors,
                "mitigation_measures": mitigation_measures
            }

            # 转换CIO决策
            executive_decision = result.get("executive_decision", {})

            # 🔥 修复：正确处理ExecutiveDecision对象的属性访问，统一使用高/中/低格式
            if hasattr(executive_decision, '__dict__'):
                # 对象类型，通过属性访问
                operational_decision = getattr(executive_decision, 'operational_decision', '中性策略')
                directional_view = getattr(executive_decision, 'directional_view', '中性')

                # ✅ 🔥 关键修复：直接获取字符串格式的信心度，不再进行任何转换
                # operational_confidence和directional_confidence应该已经是字符串格式（低/中/高）
                operational_confidence = getattr(executive_decision, 'operational_confidence', '中')
                directional_confidence = getattr(executive_decision, 'directional_confidence', '中')

                print(
                    f"🐛 DEBUG [数据转换]: operational_confidence原始值 = {operational_confidence} (type: {type(operational_confidence)})")
                print(
                    f"🐛 DEBUG [数据转换]: directional_confidence原始值 = {directional_confidence} (type: {type(directional_confidence)})")

                # 🔥 关键修复：如果不是标准格式，不要使用confidence_level进行转换
                # 因为confidence_level是整体决策信心度，不等于operational_confidence（操作信心度）
                # operational_confidence应该来自风控评估，必须直接使用，不能被其他值覆盖
                if operational_confidence not in ['高', '中', '低']:
                    print(
                        f"⚠️ WARNING [数据转换]: operational_confidence格式异常='{operational_confidence}'，使用默认值'低'")
                    operational_confidence = '低'  # 🔥 修复：默认为保守的"低"

                if directional_confidence not in ['高', '中', '低']:
                    print(
                        f"⚠️ WARNING [数据转换]: directional_confidence格式异常='{directional_confidence}'，使用默认值'中'")
                    directional_confidence = '中'

                final_decision = getattr(executive_decision, 'final_decision', '未知')
                position_size = getattr(executive_decision, 'position_size', 0.0)
                cio_statement = getattr(executive_decision, 'cio_statement', '暂无声明')
                execution_plan = getattr(executive_decision, 'execution_plan', '暂无执行计划')
                monitoring_points = getattr(executive_decision, 'monitoring_points', [])
            else:
                # 字典类型，通过键访问
                operational_decision = executive_decision.get("operational_decision", "中性策略")
                directional_view = executive_decision.get("directional_view", "中性")

                # 🔥 修复：直接获取字符串格式的信心度，不进行转换
                operational_confidence = executive_decision.get("operational_confidence", "中")
                directional_confidence = executive_decision.get("directional_confidence", "中")

                print(
                    f"🐛 DEBUG [数据转换-字典分支]: operational_confidence = {operational_confidence} (type: {type(operational_confidence)})")
                print(
                    f"🐛 DEBUG [数据转换-字典分支]: directional_confidence = {directional_confidence} (type: {type(directional_confidence)})")

                # 验证格式
                if operational_confidence not in ['高', '中', '低']:
                    print(
                        f"⚠️ WARNING [数据转换-字典分支]: operational_confidence格式异常='{operational_confidence}'，使用默认值'低'")
                    operational_confidence = '低'

                if directional_confidence not in ['高', '中', '低']:
                    print(
                        f"⚠️ WARNING [数据转换-字典分支]: directional_confidence格式异常='{directional_confidence}'，使用默认值'中'")
                    directional_confidence = '中'

                final_decision = executive_decision.get("final_decision", "未知")
                position_size = executive_decision.get("position_size", 0.0)
                cio_statement = executive_decision.get("cio_statement", "暂无声明")
                execution_plan = executive_decision.get("execution_plan", "暂无执行计划")
                monitoring_points = executive_decision.get("monitoring_points", [])

            # 格式化显示值
            if isinstance(position_size, (int, float)) and position_size > 0:
                position_size_text = f"{position_size * 100:.1f}%"
            else:
                position_size_text = "待确定"

            decision_section = {
                "operational_decision": operational_decision,  # 🔥 操作决策
                "directional_view": directional_view,  # 🔥 方向判断
                "operational_confidence": operational_confidence,  # 🔥 操作信心度
                "directional_confidence": directional_confidence,  # 🔥 方向信心度
                "final_decision": final_decision,
                "position_size": position_size_text,
                "confidence": operational_confidence,
                "rationale": [],  # 🔥 删除决策理由显示
                "execution_plan": execution_plan,
                "monitoring_points": monitoring_points,
                "cio_statement": cio_statement,
                "stop_loss": None  # 🔥 删除止损标准显示
            }

            # 返回转换后的结果
            return {
                "success": True,
                "commodity": result.get("commodity", "未知"),
                "analysis_date": result.get("analysis_date", "未知"),
                "debate_section": debate_section,
                "trading_section": trading_section,
                "risk_section": risk_section,
                "decision_section": decision_section,
                "process_timestamp": result.get("process_timestamp", datetime.now().isoformat())
            }

        except Exception as e:
            self.logger.error(f"数据转换失败: {e}")
            # 返回默认结构
            return {
                "success": False,
                "error": f"数据转换失败: {str(e)}",
                "commodity": result.get("commodity", "未知"),
                "analysis_date": result.get("analysis_date", "未知"),
                "debate_section": {"winner": "未知", "scores": {"bull": 0.0, "bear": 0.0}, "summary": "数据转换失败",
                                   "rounds": []},
                "trading_section": {"strategy_type": "暂停交易", "position_size": "0%", "risk_reward_ratio": "N/A",
                                    "time_horizon": "短期", "reasoning": "数据转换失败"},
                "risk_section": {"overall_risk": "高风险", "position_limit": "0%", "stop_loss": "立即止损",
                                 "manager_opinion": "数据转换失败"},
                "decision_section": {
                    "final_decision": "持有观望",
                    "position_size": "0%",
                    "confidence": "0%",
                    "rationale": ["数据转换失败"],
                    "execution_plan": "暂停交易，等待系统恢复",
                    "monitoring_points": ["系统状态监控"],
                    "cio_statement": "数据转换失败"
                },
                "process_timestamp": datetime.now().isoformat()
            }


# ============================================================================
# 5. 测试函数
# ============================================================================

def test_infrastructure():
    """测试基础架构功能"""
    print("🧪 测试基础架构功能...")

    # 测试配置管理
    config = FuturesTradingAgentsConfig()
    print(f"✅ 配置加载成功，数据目录: {config.get('data_root_dir')}")

    # 测试分析状态
    analysis_state = FuturesAnalysisState(
        commodity="RB",
        analysis_date="2025-01-09"
    )

    # 添加模块结果
    inventory_result = ModuleAnalysisResult(
        module_name="inventory",
        commodity="RB",
        analysis_date="2025-01-09",
        status=AnalysisStatus.COMPLETED,
        result_data={"test": "data"},
        confidence_score=0.85
    )

    analysis_state.set_module_result("inventory", inventory_result)
    print(f"✅ 分析进度: {analysis_state.get_analysis_progress():.1%}")
    print(f"✅ 完成模块: {analysis_state.get_completed_modules()}")

    # 测试分析整合器
    integrator = FuturesAnalysisIntegrator()
    print("✅ 分析整合器创建成功")

    print("✅ 基础架构测试完成")


if __name__ == "__main__":
    test_infrastructure()
