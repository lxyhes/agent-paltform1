/**
 * Agent Configuration UI
 *
 * Complete control panel for creating and configuring AI trading agents.
 * Includes all Alpha Arena features: auto-trading, TP/SL, confidence, safety limits.
 */

import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Bot, Brain, Shield, Target, Zap, Settings, AlertTriangle,
  Clock, TrendingUp, Activity, BarChart3, Sliders, Play, Pause,
  Power, Info, ChevronDown, ChevronUp, Save
} from 'lucide-react';
import agnoTradingService, { type AgentConfig } from '../../../../services/trading/agnoTradingService';

const FINCEPT = {
  ORANGE: '#FF8800',
  WHITE: '#FFFFFF',
  RED: '#FF3B3B',
  GREEN: '#00D66F',
  GRAY: '#787878',
  DARK_BG: '#000000',
  PANEL_BG: '#0F0F0F',
  HEADER_BG: '#1A1A1A',
  CYAN: '#00E5FF',
  YELLOW: '#FFD700',
  BLUE: '#0088FF',
  BORDER: '#2A2A2A',
  HOVER: '#1F1F1F',
};

interface AgentConfigUIProps {
  onAgentCreated: (agent: any) => void;
}

export function AgentConfigurationUI({ onAgentCreated }: AgentConfigUIProps) {
  const { t } = useTranslation('aiAgents');
  // Basic Config
  const [agentName, setAgentName] = useState('');
  const [agentType, setAgentType] = useState('trading_strategy');
  const [description, setDescription] = useState('');

  // LLM Config
  const [provider, setProvider] = useState('openai');
  const [model, setModel] = useState('gpt-4o-mini');
  const [temperature, setTemperature] = useState(0.7);

  // Trading Config
  const [symbols, setSymbols] = useState(['BTC/USD']);
  const [autoTrading, setAutoTrading] = useState(false);
  const [executionInterval, setExecutionInterval] = useState(180); // 3 minutes like Alpha Arena

  // Safety Limits
  const [maxPositionSize, setMaxPositionSize] = useState(0.1); // 10%
  const [maxLeverage, setMaxLeverage] = useState(1.0);
  const [maxDrawdown, setMaxDrawdown] = useState(0.15); // 15%
  const [maxDailyLoss, setMaxDailyLoss] = useState(0.05); // 5%
  const [minConfidence, setMinConfidence] = useState(0.6);
  const [maxOpenPositions, setMaxOpenPositions] = useState(5);

  // TP/SL Config
  const [useDynamicTPSL, setUseDynamicTPSL] = useState(true);
  const [riskRewardRatio, setRiskRewardRatio] = useState(2.0);
  const [stopLossPercent, setStopLossPercent] = useState(2.0);
  const [takeProfitPercent, setTakeProfitPercent] = useState(5.0);
  const [useTrailingStop, setUseTrailingStop] = useState(false);
  const [trailingPercent, setTrailingPercent] = useState(1.0);

  // Advanced Config
  const [enableMemory, setEnableMemory] = useState(true);
  const [enableKnowledge, setEnableKnowledge] = useState(false);
  const [customInstructions, setCustomInstructions] = useState('');

  // UI State
  const [expandedSections, setExpandedSections] = useState<Set<string>>(
    new Set(['basic', 'llm', 'trading'])
  );
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleSection = (section: string) => {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(section)) {
      newExpanded.delete(section);
    } else {
      newExpanded.add(section);
    }
    setExpandedSections(newExpanded);
  };

  const handleCreateAgent = async () => {
    setIsCreating(true);
    setError(null);

    try {
      const config: AgentConfig = {
        name: agentName || 'Trading Agent',
        role: agentTypeToRole(agentType),
        description: description || getDefaultDescription(agentType),
        agent_model: `${provider}:${model}`,
        temperature,
        tools: getToolsForAgentType(agentType),
        symbols,
        enable_memory: enableMemory,
        risk_tolerance: getRiskTolerance(),
        instructions: customInstructions.split('\n').filter(i => i.trim())
      };

      const response = await agnoTradingService.createAgent(config);

      if (response.success && response.data) {
        onAgentCreated({
          ...response.data,
          autoTrading: {
            enabled: autoTrading,
            interval: executionInterval,
            safety: {
              maxPositionSize,
              maxLeverage,
              maxDrawdown,
              maxDailyLoss,
              minConfidence,
              maxOpenPositions
            },
            tpsl: {
              dynamic: useDynamicTPSL,
              riskReward: riskRewardRatio,
              slPercent: stopLossPercent,
              tpPercent: takeProfitPercent,
              trailing: useTrailingStop,
              trailingPercent
            }
          }
        });
      } else {
        setError(response.error || 'Failed to create agent');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsCreating(false);
    }
  };

  const agentTypeToRole = (type: string): string => {
    const roles: Record<string, string> = {
      'market_analyst': t('config.agentTypes.market_analyst'),
      'trading_strategy': t('config.agentTypes.trading_strategy'),
      'risk_manager': t('config.agentTypes.risk_manager'),
      'portfolio_manager': t('config.agentTypes.portfolio_manager'),
      'sentiment_analyst': t('config.agentTypes.sentiment_analyst')
    };
    return roles[type] || t('title');
  };

  const getDefaultDescription = (type: string): string => {
    const descriptions: Record<string, string> = {
      'market_analyst': 'Analyzes market data, technical indicators, and trends to provide insights',
      'trading_strategy': 'Generates trade signals with entry/exit points and risk management',
      'risk_manager': 'Monitors portfolio risk and ensures compliance with safety limits',
      'portfolio_manager': 'Manages asset allocation and portfolio optimization',
      'sentiment_analyst': 'Analyzes market sentiment from news and social media'
    };
    return descriptions[type] || 'AI-powered trading agent';
  };

  const getToolsForAgentType = (type: string): string[] => {
    const toolMap: Record<string, string[]> = {
      'market_analyst': ['market_data', 'technical_analysis'],
      'trading_strategy': ['market_data', 'technical_analysis', 'order_execution'],
      'risk_manager': ['portfolio', 'market_data'],
      'portfolio_manager': ['portfolio', 'market_data'],
      'sentiment_analyst': ['news_sentiment', 'market_data']
    };
    return toolMap[type] || ['market_data'];
  };

  const getRiskTolerance = (): string => {
    if (maxDrawdown <= 0.10) return 'conservative';
    if (maxDrawdown >= 0.20) return 'aggressive';
    return 'moderate';
  };

  return (
    <div style={{ padding: '8px', height: '100%', overflow: 'auto' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>

      {/* Basic Configuration */}
      <ConfigSection
        title={t('config.basicConfiguration')}
        icon={<Bot size={14} />}
        expanded={expandedSections.has('basic')}
        onToggle={() => toggleSection('basic')}
      >
        <div style={{ display: 'grid', gap: '12px' }}>
          <InputField label={t('config.agentName')} value={agentName} onChange={setAgentName} placeholder={t('config.agentNamePlaceholder')} />

          <SelectField
            label={t('config.agentType')}
            value={agentType}
            onChange={setAgentType}
            options={[
              { value: 'market_analyst', label: t('config.agentTypes.market_analyst') },
              { value: 'trading_strategy', label: t('config.agentTypes.trading_strategy') },
              { value: 'risk_manager', label: t('config.agentTypes.risk_manager') },
              { value: 'portfolio_manager', label: t('config.agentTypes.portfolio_manager') },
              { value: 'sentiment_analyst', label: t('config.agentTypes.sentiment_analyst') }
            ]}
          />

          <TextArea label={t('config.description')} value={description} onChange={setDescription} rows={2} />
        </div>
      </ConfigSection>

      {/* LLM Configuration */}
      <ConfigSection
        title={t('config.llmConfiguration')}
        icon={<Brain size={14} />}
        expanded={expandedSections.has('llm')}
        onToggle={() => toggleSection('llm')}
      >
        <div style={{ display: 'grid', gap: '12px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <SelectField
              label={t('config.provider')}
              value={provider}
              onChange={setProvider}
              options={[
                { value: 'openai', label: t('config.providers.openai') },
                { value: 'anthropic', label: t('config.providers.anthropic') },
                { value: 'google', label: t('config.providers.google') },
                { value: 'groq', label: t('config.providers.groq') },
                { value: 'deepseek', label: t('config.providers.deepseek') },
                { value: 'xai', label: t('config.providers.xai') },
                { value: 'ollama', label: t('config.providers.ollama') }
              ]}
            />

            <InputField label={t('config.model')} value={model} onChange={setModel} placeholder="gpt-4o-mini" />
          </div>

          <SliderField
            label={t('config.temperature')}
            value={temperature}
            onChange={setTemperature}
            min={0}
            max={1}
            step={0.1}
            showValue
          />
        </div>
      </ConfigSection>

      {/* Trading Configuration */}
      <ConfigSection
        title={t('config.tradingConfiguration')}
        icon={<TrendingUp size={14} />}
        expanded={expandedSections.has('trading')}
        onToggle={() => toggleSection('trading')}
      >
        <div style={{ display: 'grid', gap: '12px' }}>
          <InputField
            label={t('config.tradingSymbols')}
            value={symbols.join(', ')}
            onChange={(val: string) => setSymbols(val.split(',').map((s: string) => s.trim()))}
            placeholder={t('config.tradingSymbolsPlaceholder')}
          />

          <CheckboxField
            label={t('config.enableAutoTrading')}
            checked={autoTrading}
            onChange={setAutoTrading}
            description={t('config.autoTradingDescription')}
          />

          {autoTrading && (
            <SliderField
              label={t('config.executionInterval')}
              value={executionInterval}
              onChange={setExecutionInterval}
              min={60}
              max={600}
              step={30}
              showValue
              description={t('config.executionIntervalDescription')}
            />
          )}
        </div>
      </ConfigSection>

      {/* Safety Limits */}
      <ConfigSection
        title={t('config.safetyLimits')}
        icon={<Shield size={14} />}
        expanded={expandedSections.has('safety')}
        onToggle={() => toggleSection('safety')}
      >
        <div style={{ display: 'grid', gap: '12px' }}>
          <SliderField
            label={t('config.maxPositionSize')}
            value={maxPositionSize * 100}
            onChange={(val: number) => setMaxPositionSize(val / 100)}
            min={1}
            max={50}
            step={1}
            showValue
            suffix="%"
          />

          <SliderField
            label={t('config.maxLeverage')}
            value={maxLeverage}
            onChange={setMaxLeverage}
            min={1}
            max={10}
            step={0.5}
            showValue
            suffix="x"
          />

          <SliderField
            label={t('config.maxDrawdown')}
            value={maxDrawdown * 100}
            onChange={(val: number) => setMaxDrawdown(val / 100)}
            min={5}
            max={50}
            step={5}
            showValue
            suffix="%"
            description={t('config.maxDrawdownDescription')}
          />

          <SliderField
            label={t('config.maxDailyLoss')}
            value={maxDailyLoss * 100}
            onChange={(val: number) => setMaxDailyLoss(val / 100)}
            min={1}
            max={20}
            step={1}
            showValue
            suffix="%"
          />

          <SliderField
            label={t('config.minConfidence')}
            value={minConfidence * 100}
            onChange={(val: number) => setMinConfidence(val / 100)}
            min={30}
            max={90}
            step={5}
            showValue
            suffix="%"
            description={t('config.minConfidenceDescription')}
          />

          <SliderField
            label={t('config.maxOpenPositions')}
            onChange={setMaxOpenPositions}
            min={1}
            max={20}
            step={1}
            showValue
          />
        </div>
      </ConfigSection>

      {/* TP/SL Configuration */}
      <ConfigSection
        title={t('config.takeProfitStopLoss')}
        icon={<Target size={14} />}
        expanded={expandedSections.has('tpsl')}
        onToggle={() => toggleSection('tpsl')}
      >
        <div style={{ display: 'grid', gap: '12px' }}>
          <CheckboxField
            label={t('config.dynamicTPSL')}
            checked={useDynamicTPSL}
            onChange={setUseDynamicTPSL}
            description={t('config.dynamicTPSLDescription')}
          />

          {useDynamicTPSL ? (
            <SliderField
              label={t('config.riskRewardRatio')}
              value={riskRewardRatio}
              onChange={setRiskRewardRatio}
              min={1}
              max={5}
              step={0.5}
              showValue
              suffix=":1"
            />
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <SliderField
                label={t('config.stopLossPercent')}
                value={stopLossPercent}
                onChange={setStopLossPercent}
                min={0.5}
                max={10}
                step={0.5}
                showValue
                suffix="%"
              />

              <SliderField
                label={t('config.takeProfitPercent')}
                value={takeProfitPercent}
                onChange={setTakeProfitPercent}
                min={1}
                max={20}
                step={0.5}
                showValue
                suffix="%"
              />
            </div>
          )}

          <CheckboxField
            label={t('config.useTrailingStop')}
            checked={useTrailingStop}
            onChange={setUseTrailingStop}
            description={t('config.useTrailingStopDescription')}
          />

          {useTrailingStop && (
            <SliderField
              label={t('config.trailingPercent')}
              value={trailingPercent}
              onChange={setTrailingPercent}
              min={0.5}
              max={5}
              step={0.5}
              showValue
              suffix="%"
            />
          )}
        </div>
      </ConfigSection>

      {/* Advanced Configuration */}
      <ConfigSection
        title={t('config.advancedOptions')}
        icon={<Settings size={14} />}
        expanded={expandedSections.has('advanced')}
        onToggle={() => toggleSection('advanced')}
      >
        <div style={{ display: 'grid', gap: '12px' }}>
          <CheckboxField
            label={t('config.enableMemory')}
            checked={enableMemory}
            onChange={setEnableMemory}
            description={t('config.enableMemoryDescription')}
          />

          <CheckboxField
            label={t('config.enableKnowledgeBase')}
            checked={enableKnowledge}
            onChange={setEnableKnowledge}
            description={t('config.enableKnowledgeBaseDescription')}
          />

          <TextArea
            label={t('config.customInstructions')}
            value={customInstructions}
            onChange={setCustomInstructions}
            rows={4}
            placeholder={t('config.customInstructionsPlaceholder')}
          />
        </div>
      </ConfigSection>

      {/* Error Display */}
      {error && (
        <div style={{
          background: `${FINCEPT.RED}15`,
          border: `1px solid ${FINCEPT.RED}`,
          borderRadius: '4px',
          padding: '12px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <AlertTriangle size={16} color={FINCEPT.RED} />
          <span style={{ color: FINCEPT.RED, fontSize: '11px' }}>{error}</span>
        </div>
      )}

      {/* Create Button */}
      <button
        onClick={handleCreateAgent}
        disabled={isCreating || !agentName}
        style={{
          background: `linear-gradient(135deg, ${FINCEPT.GREEN} 0%, #00B359 100%)`,
          border: 'none',
          color: FINCEPT.DARK_BG,
          padding: '14px',
          borderRadius: '4px',
          fontSize: '12px',
          fontWeight: '700',
          cursor: isCreating || !agentName ? 'not-allowed' : 'pointer',
          opacity: isCreating || !agentName ? 0.5 : 1,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '8px',
          marginTop: '8px'
        }}
      >
        <Save size={16} />
        {isCreating ? t('config.creatingAgent') : t('config.createAgent')}
      </button>
      </div>
    </div>
  );
}

// Helper Components

function ConfigSection({ title, icon, expanded, onToggle, children }: any) {
  return (
    <div style={{
      background: FINCEPT.PANEL_BG,
      border: `1px solid ${FINCEPT.BORDER}`,
      borderRadius: '4px',
      overflow: 'hidden'
    }}>
      <div
        onClick={onToggle}
        style={{
          background: FINCEPT.HEADER_BG,
          padding: '10px 12px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          cursor: 'pointer',
          borderBottom: expanded ? `1px solid ${FINCEPT.BORDER}` : 'none'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ color: FINCEPT.ORANGE }}>{icon}</span>
          <span style={{ color: FINCEPT.WHITE, fontSize: '11px', fontWeight: '700' }}>{title}</span>
        </div>
        {expanded ? <ChevronUp size={14} color={FINCEPT.GRAY} /> : <ChevronDown size={14} color={FINCEPT.GRAY} />}
      </div>
      {expanded && (
        <div style={{ padding: '12px' }}>
          {children}
        </div>
      )}
    </div>
  );
}

function InputField({ label, value, onChange, placeholder = '', type = 'text' }: any) {
  return (
    <div>
      <label style={{ color: FINCEPT.GRAY, fontSize: '10px', fontWeight: '600', display: 'block', marginBottom: '4px' }}>
        {label}
      </label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        style={{
          width: '100%',
          background: FINCEPT.DARK_BG,
          border: `1px solid ${FINCEPT.BORDER}`,
          color: FINCEPT.WHITE,
          padding: '8px',
          borderRadius: '3px',
          fontSize: '11px'
        }}
      />
    </div>
  );
}

function SelectField({ label, value, onChange, options }: any) {
  return (
    <div>
      <label style={{ color: FINCEPT.GRAY, fontSize: '10px', fontWeight: '600', display: 'block', marginBottom: '4px' }}>
        {label}
      </label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        style={{
          width: '100%',
          background: FINCEPT.DARK_BG,
          border: `1px solid ${FINCEPT.BORDER}`,
          color: FINCEPT.WHITE,
          padding: '8px',
          borderRadius: '3px',
          fontSize: '11px',
          cursor: 'pointer'
        }}
      >
        {options.map((opt: any) => (
          <option key={opt.value} value={opt.value}>{opt.label}</option>
        ))}
      </select>
    </div>
  );
}

function TextArea({ label, value, onChange, rows = 3, placeholder = '' }: any) {
  return (
    <div>
      <label style={{ color: FINCEPT.GRAY, fontSize: '10px', fontWeight: '600', display: 'block', marginBottom: '4px' }}>
        {label}
      </label>
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        rows={rows}
        placeholder={placeholder}
        style={{
          width: '100%',
          background: FINCEPT.DARK_BG,
          border: `1px solid ${FINCEPT.BORDER}`,
          color: FINCEPT.WHITE,
          padding: '8px',
          borderRadius: '3px',
          fontSize: '11px',
          resize: 'vertical',
          fontFamily: 'inherit'
        }}
      />
    </div>
  );
}

function CheckboxField({ label, checked, onChange, description = '' }: any) {
  return (
    <div>
      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
        <input
          type="checkbox"
          checked={checked}
          onChange={(e) => onChange(e.target.checked)}
          style={{ cursor: 'pointer' }}
        />
        <span style={{ color: FINCEPT.WHITE, fontSize: '11px', fontWeight: '600' }}>{label}</span>
      </label>
      {description && (
        <p style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '4px', marginLeft: '24px' }}>
          {description}
        </p>
      )}
    </div>
  );
}

function SliderField({ label, value, onChange, min, max, step, showValue, suffix = '', description = '' }: any) {
  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
        <label style={{ color: FINCEPT.GRAY, fontSize: '10px', fontWeight: '600' }}>
          {label}
        </label>
        {showValue && (
          <span style={{ color: FINCEPT.CYAN, fontSize: '10px', fontWeight: '700' }}>
            {value}{suffix}
          </span>
        )}
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        style={{
          width: '100%',
          cursor: 'pointer',
          accentColor: FINCEPT.ORANGE
        }}
      />
      {description && (
        <p style={{ color: FINCEPT.GRAY, fontSize: '9px', marginTop: '4px' }}>
          {description}
        </p>
      )}
    </div>
  );
}
