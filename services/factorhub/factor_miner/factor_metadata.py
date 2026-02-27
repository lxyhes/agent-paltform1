"""因子元数据定义：存储因子组成、计算方式、类型等信息"""
from dataclasses import dataclass
from typing import List, Optional, Dict

@dataclass
class FactorMetadata:
    """因子元数据类"""
    # 基础信息
    factor_name: str          # 因子名称
    factor_type: str          # 因子类型（简单因子/组合因子/遗传算法因子/截面因子）
    calculation_logic: str    # 计算逻辑（表达式/文字描述）
    component_factors: List[str]  # 组成因子（如close、volume等基础因子）
    operator_chain: List[str]     # 操作符链（如ma_5、add、rank等）
    complexity: int           # 复杂度（基础因子=1，组合因子按操作数累加）
    # 可选扩展信息
    data_source: Optional[str] = None  # 数据源
    valid_ratio: Optional[float] = None # 有效数据占比
    fitness_score: Optional[float] = None # 遗传算法适应度（仅遗传因子）

    def to_dict(self) -> Dict:
        """转换为字典，用于UI展示"""
        return {
            "因子名称": self.factor_name,
            "因子类型": self.factor_type,
            "计算逻辑": self.calculation_logic,
            "组成因子": ", ".join(self.component_factors),
            "操作符链": ", ".join(self.operator_chain),
            "复杂度": self.complexity,
            "有效数据占比": f"{self.valid_ratio:.2%}" if self.valid_ratio else "-",
            "适应度得分": f"{self.fitness_score:.4f}" if self.fitness_score else "-"
        }