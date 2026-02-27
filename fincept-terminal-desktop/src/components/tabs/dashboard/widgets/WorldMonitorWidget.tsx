import React from 'react';
import { useTranslation } from 'react-i18next';
import { BaseWidget } from './BaseWidget';
import { Maximize2 } from 'lucide-react';
// 👇 仅使用 Tauri v2 最新的独立 shell 插件 👇
import { open } from '@tauri-apps/plugin-shell';

export interface WorldMonitorWidgetProps {
  id: string;
  onRemove: (id: string) => void;
}

export const WorldMonitorWidget: React.FC<WorldMonitorWidgetProps> = ({ id, onRemove }) => {
  const { t } = useTranslation('dashboard');

  const openFullScreen = async (e: React.MouseEvent) => {
    // 阻止事件穿透到背后的 iframe 或触发拖拽
    e.preventDefault();
    e.stopPropagation();

    try {
      // 100% 匹配 Tauri v2，直接调用系统默认浏览器打开（Edge/Chrome等）
      await open('https://worldmonitor.app/');
    } catch (err) {
      console.error("Failed to open with Tauri shell:", err);
      // 终极后备：如果由于系统权限导致 shell 调用失败，使用标准 Web 弹窗
      window.open('https://worldmonitor.app/', '_blank', 'noopener,noreferrer');
    }
  };

  return (
    <BaseWidget
      id={id}
      title={t('widgets.worldMonitor')}
      // @ts-ignore
      onRemove={() => onRemove(id)}
    >
      <div className="w-full h-full flex-1 rounded-md overflow-hidden bg-black p-1 relative group">

        <iframe
          src="https://worldmonitor.app/"
          className="absolute top-0 left-0 w-full h-full border-0 rounded-sm"
          title={t('widgets.worldMonitor')}
          allowFullScreen
        />

        {/* 加上 z-50 和 pointer-events-auto 保证点击绝对有效 */}
        <div className="absolute top-3 right-6 z-50 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-auto">
          <button
            onClick={openFullScreen}
            className="flex items-center gap-1.5 bg-zinc-900/95 text-zinc-200 hover:text-white hover:bg-orange-600 px-4 py-2 rounded-md border border-zinc-600 hover:border-orange-500 shadow-[0_0_15px_rgba(0,0,0,0.8)] transition-all text-xs font-bold cursor-pointer"
          >
            <Maximize2 size={14} />
            {t('widgets.fullScreen').toUpperCase()}
          </button>
        </div>

      </div>
    </BaseWidget>
  );
};