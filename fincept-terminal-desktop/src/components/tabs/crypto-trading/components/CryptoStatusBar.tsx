// CryptoStatusBar.tsx - Bottom Status Bar for Crypto Trading
import React from 'react';
import { useTranslation } from 'react-i18next';
import { FINCEPT } from '../constants';
import { APP_VERSION } from '@/constants/version';

interface CryptoStatusBarProps {
  activeBroker: string | null;
  tradingMode: 'paper' | 'live';
  isConnected: boolean;
}

export function CryptoStatusBar({
  activeBroker,
  tradingMode,
  isConnected,
}: CryptoStatusBarProps) {
  const { t } = useTranslation('trading');
  return (
    <div style={{
      borderTop: `1px solid ${FINCEPT.BORDER}`,
      backgroundColor: FINCEPT.HEADER_BG,
      padding: '4px 12px',
      fontSize: '9px',
      color: FINCEPT.GRAY,
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      flexShrink: 0
    }}>
      <span>Fincept Terminal v{APP_VERSION} | {t('statusBar.professionalPlatform')}</span>
      <span>
        {t('statusBar.broker')}: <span style={{ color: FINCEPT.ORANGE }}>{activeBroker?.toUpperCase() || t('statusBar.none')}</span> |
        {t('statusBar.mode')}: <span style={{ color: tradingMode === 'paper' ? FINCEPT.GREEN : FINCEPT.RED }}>
          {tradingMode === 'paper' ? t('statusBar.paper') : t('statusBar.live')}
        </span> |
        {t('statusBar.status')}: <span style={{ color: isConnected ? FINCEPT.GREEN : FINCEPT.RED }}>
          {isConnected ? t('statusBar.connected') : t('statusBar.disconnected')}
        </span>
      </span>
    </div>
  );
}

export default CryptoStatusBar;
