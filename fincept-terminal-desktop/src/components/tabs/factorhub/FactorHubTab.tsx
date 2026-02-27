// File: src/components/tabs/FactorHubTab.tsx
// FactorHub A股量化因子分析平台嵌入界面

import React from 'react';
import { TabHeader } from '@/components/common/TabHeader';
import { TabFooter } from '@/components/common/TabFooter';

const FINCEPT = {
  DARK_BG: '#000000',
  PANEL_BG: '#0F0F0F',
};

const FactorHubTab: React.FC = () => {
  return (
    <div style={{ 
      height: '100%', 
      display: 'flex', 
      flexDirection: 'column', 
      backgroundColor: FINCEPT.DARK_BG 
    }}>
      <TabHeader
        title="📊 A股因子分析"
        subtitle="FactorHub - 量化因子分析平台 | localhost:8501"
      />

      {/* iframe 直接占据剩余空间 */}
      <div style={{ 
        flex: 1, 
        overflow: 'hidden',
        backgroundColor: FINCEPT.PANEL_BG,
      }}>
        <iframe
          src="http://localhost:8501"
          style={{
            width: '100%',
            height: '100%',
            border: 'none',
            backgroundColor: FINCEPT.DARK_BG,
          }}
          title="FactorHub"
          allow="clipboard-read; clipboard-write"
        />
      </div>

      <TabFooter tabName="FactorHub" />
    </div>
  );
};

export default FactorHubTab;
