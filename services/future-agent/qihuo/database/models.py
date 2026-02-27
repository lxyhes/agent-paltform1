# 定义结构表
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Index, UniqueConstraint
from sqlalchemy.sql import func
from qihuo.database.manager import Base


# 1. 库存数据表
class FuturesInventory(Base):
    __tablename__ = "futures_inventory"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)  # 品种代码, e.g., ZN
    inventory = Column(Float)  # 库存值
    inventory_chg = Column(Float)  # 增减
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (UniqueConstraint('date', 'symbol', name='uix_inv_date_sym'),)


# 2. 仓单数据表
class FuturesReceipt(Base):
    __tablename__ = "futures_receipt"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    receipt = Column(Float)  # 仓单值
    receipt_chg = Column(Float)  # 增减
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (UniqueConstraint('date', 'symbol', name='uix_rec_date_sym'),)


# 3. 持仓席位表 (龙虎榜)
class FuturesPositioning(Base):
    __tablename__ = "futures_positioning"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    contract = Column(String(20))  # 具体合约, e.g., zn2505
    rank = Column(Integer)  # 排名
    broker = Column(String(50))  # 会员简称/机构
    volume = Column(Float)  # 数值 (持仓量或成交量)
    change = Column(Float)  # 增减
    rank_type = Column(String(20))  # 类型: long(多头), short(空头), vol(成交)

    # 联合索引加速查询
    __table_args__ = (Index('idx_pos_date_sym_type', 'date', 'symbol', 'rank_type'),
                      Index('idx_pos_symbol_date', 'symbol', 'date'),
                      )


# 4. 期限结构/行情表 (Term Structure)
class FuturesTermStructure(Base):
    __tablename__ = "futures_term_structure"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)  # 品种, e.g. ZN
    contract = Column(String(20), nullable=False)  # 合约, e.g. ZN2509
    close = Column(Float)
    volume = Column(Float)
    open_interest = Column(Float)
    roll_yield = Column(Float)  # 展期收益率

    __table_args__ = (UniqueConstraint('date', 'contract', name='uix_ts_date_cont'),)


# 5. 基差数据表
class FuturesBasis(Base):
    __tablename__ = "futures_basis"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    spot_price = Column(Float)
    near_contract = Column(String(20))
    near_price = Column(Float)
    dom_contract = Column(String(20))  # 主力合约
    dom_price = Column(Float)
    near_basis = Column(Float)
    dom_basis = Column(Float)
    near_basis_rate = Column(Float)
    dom_basis_rate = Column(Float)

    __table_args__ = (UniqueConstraint('date', 'symbol', name='uix_basis_date_sym'),)


# 6. 技术指标表 (整合OHLC与主要指标)
class FuturesTechnical(Base):
    __tablename__ = "futures_technical"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)

    # OHLCV
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)
    open_interest = Column(Float)

    # 常用指标 (根据提供的CSV列名)
    ma5 = Column(Float)
    ma10 = Column(Float)
    ma20 = Column(Float)
    ma60 = Column(Float)
    macd = Column(Float)
    macd_signal = Column(Float)
    macd_hist = Column(Float)
    rsi14 = Column(Float)
    atr14 = Column(Float)
    cci20 = Column(Float)
    obv = Column(Float)

    __table_args__ = (UniqueConstraint('date', 'symbol', name='uix_tech_date_sym'),)