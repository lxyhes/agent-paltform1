// File: src/components/tabs/FutureAgentTab.tsx
// FutureAgent 期货AI交易系统嵌入界面

import React from 'react';
import { TabHeader } from '@/components/common/TabHeader';
import { TabFooter } from '@/components/common/TabFooter';

const FINCEPT = {
  DARK_BG: '#000000',
  PANEL_BG: '#0F0F0F',
};

const FutureAgentTab: React.FC = () => {
  return (
    <div style={{ 
      height: '100%', 
      display: 'flex', 
      flexDirection: 'column', 
      backgroundColor: FINCEPT.DARK_BG 
    }}>
      <TabHeader
        title="📈 期货AI交易"
        subtitle="FutureAgent - 多Agent智能决策系统 | localhost:8502"
      />

      {/* iframe 直接占据剩余空间 */}
      <div style={{ 
        flex: 1, 
        overflow: 'hidden',
        backgroundColor: FINCEPT.PANEL_BG,
      }}>
        <iframe
          src="http://localhost:8502"
          style={{
            width: '100%',
            height: '100%',
            border: 'none',
            backgroundColor: FINCEPT.DARK_BG,
          }}
          title="FutureAgent"
          allow="clipboard-read; clipboard-write"
        />
      </div>

      <TabFooter tabName="FutureAgent" />
    </div>
  );
};

export default FutureAgentTab;
