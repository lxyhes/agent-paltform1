# 国际化 (i18n) 使用指南

## 概述

Fincept Terminal 支持多语言国际化，目前主要支持中文 (zh)。

## 已完成的国际化工作

### 翻译文件统计
- **37 个翻译文件**
- **约 1,200+ 个翻译键**
- **覆盖 90+ 个组件**

### 主要模块
- ✅ AI Quant Lab (122 个键)
- ✅ Portfolio (141 个键)
- ✅ Forum (53 个键)
- ✅ Trading (65 个键)
- ✅ Dashboard (105 个键)
- ✅ Settings (124 个键)
- ✅ Watchlist (80 个键)
- ✅ Markets (28 个键)
- ✅ Chat (25 个键)
- ✅ News (37 个键)
- ✅ Notes (14 个键)
- ✅ Alpha Arena (67 个键)
- ✅ 其他模块...

## 使用 i18next-parser 自动提取翻译

### 安装
```bash
npm install -D i18next-parser
```

### 提取翻译键
```bash
# 一次性提取
npm run i18n:extract

# 监视模式（开发时使用）
npm run i18n:extract:watch
```

### 配置
配置文件: `i18next-parser.config.cjs`

主要配置项:
- `locales: ['zh']` - 支持的语言
- `input: ['src/**/*.{js,jsx,ts,tsx}']` - 扫描的文件
- `output: 'public/locales/$LOCALE/$NAMESPACE.json'` - 输出路径

## 在代码中使用翻译

### 基本用法
```tsx
import { useTranslation } from 'react-i18next';

function MyComponent() {
  const { t } = useTranslation('namespace');
  
  return (
    <div>
      <h1>{t('title')}</h1>
      <p>{t('description')}</p>
    </div>
  );
}
```

### 带参数的翻译
```tsx
// 翻译文件
{
  "welcome": "欢迎, {name}!",
  "items": "共有 {count} 个项目"
}

// 使用
t('welcome', { name: '张三' })
t('items', { count: 5 })
```

### 嵌套键
```tsx
// 翻译文件
{
  "buttons": {
    "save": "保存",
    "cancel": "取消"
  }
}

// 使用
t('buttons.save')
t('buttons.cancel')
```

## 翻译文件结构

```
public/locales/
├── zh/
│   ├── about.json          # 关于页面
│   ├── aiQuantLab.json     # AI 量化实验室
│   ├── alphaArena.json     # Alpha 竞技场
│   ├── chat.json           # 聊天
│   ├── dashboard.json      # 仪表盘
│   ├── forum.json          # 论坛
│   ├── markets.json        # 市场
│   ├── news.json           # 新闻
│   ├── notes.json          # 笔记
│   ├── portfolio.json      # 投资组合
│   ├── settings.json       # 设置
│   ├── trading.json        # 交易
│   ├── watchlist.json      # 自选股
│   └── ...                 # 其他模块
```

## 添加新翻译

### 1. 在代码中使用翻译函数
```tsx
const { t } = useTranslation('myModule');

// 使用新的翻译键
<h1>{t('myNewKey')}</h1>
```

### 2. 运行提取命令
```bash
npm run i18n:extract
```

### 3. 编辑翻译文件
在 `public/locales/zh/myModule.json` 中添加翻译:
```json
{
  "myNewKey": "我的新翻译文本"
}
```

### 4. 验证翻译
```bash
python scripts/verify-translations.py
```

## 最佳实践

### 1. 命名空间组织
- 按功能模块组织翻译文件
- 使用有意义的键名
- 避免过深的嵌套（最多3层）

### 2. 键名规范
```json
// ✅ 好的示例
{
  "buttons": {
    "save": "保存",
    "cancel": "取消"
  },
  "messages": {
    "success": "操作成功",
    "error": "操作失败"
  }
}

// ❌ 避免的示例
{
  "btnSave": "保存",
  "msgSuccess": "操作成功"
}
```

### 3. 复用翻译
```tsx
// 在多个地方使用相同的键
<button>{t('buttons.save')}</button>
<tooltip>{t('buttons.save')}</tooltip>
```

### 4. 处理动态内容
```tsx
// 使用插值
t('welcomeMessage', { username: user.name })

// 使用复数形式
t('itemCount', { count: items.length })
```

## 故障排除

### 翻译不显示
1. 检查是否正确导入 `useTranslation`
2. 检查命名空间是否正确
3. 检查翻译文件是否存在
4. 检查 JSON 格式是否有效

### 提取失败
1. 确保 i18next-parser 已安装
2. 检查配置文件路径
3. 检查文件编码（应为 UTF-8）

### 验证失败
```bash
# 验证所有翻译文件
python scripts/verify-translations.py

# 验证单个文件
python -c "import json; json.load(open('public/locales/zh/myFile.json', encoding='utf-8'))"
```

## 自动化脚本

### 批量处理未国际化文件
```bash
python scripts/batch-i18n-processor.py
```

### 生成翻译
```bash
npm run i18n:generate
```

### 验证翻译
```bash
python scripts/verify-translations.py
```

## 贡献指南

1. 添加新功能时，使用翻译键而非硬编码文本
2. 运行 `npm run i18n:extract` 提取新键
3. 在 `public/locales/zh/` 下添加中文翻译
4. 运行 `python scripts/verify-translations.py` 验证
5. 提交前确保所有 JSON 文件格式正确

## 相关链接

- [i18next 文档](https://www.i18next.com/)
- [react-i18next 文档](https://react.i18next.com/)
- [i18next-parser 文档](https://github.com/i18next/i18next-parser)
