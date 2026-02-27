import React from 'react';
import { useTranslation } from 'react-i18next';
// 引入系统中已有的图标库，直接取代容易报错的 raw svg
import { HelpCircle } from 'lucide-react';
import { Screen } from '../../App';

interface HeaderProps {
  onNavigate: (screen: Screen) => void;
}

const Header: React.FC<HeaderProps> = ({ onNavigate }) => {
  // 初始化翻译器，读取 common.json
  const { t } = useTranslation('common');

  return (
    <div className="relative z-10 p-8 flex justify-between items-center">

      {/* 左侧 Logo */}
      <button
        onClick={() => onNavigate('login')}
        className="text-white text-2xl font-bold hover:text-zinc-300 transition-colors"
      >
        Fincept
      </button>

      {/* 右侧帮助按钮 */}
      <div className="flex items-center gap-6">
        <button
          onClick={() => onNavigate('help')}
          className="text-zinc-400 hover:text-white transition-colors text-sm flex items-center gap-2"
        >
          {/* 👇 使用标准的 HelpCircle 图标，彻底解决 SVG 红线报错 👇 */}
          <HelpCircle className="w-4 h-4" />

          {/* 自动翻译“需要帮助？” */}
          {t('buttons.help', '需要帮助？')}
        </button>
      </div>

    </div>
  );
};

export default Header;