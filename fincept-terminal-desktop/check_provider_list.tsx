// 测试：检查SUPPORTED_PROVIDERS是否正确定义
import { SUPPORTED_PROVIDERS } from './src/components/tabs/settings-tab/sections/LLMConfigSection';

console.log('支持的Provider列表：');
SUPPORTED_PROVIDERS.forEach(p => {
  console.log(`- ${p.provider}: ${p.label} (${p.description})`);
});

console.log(`\n总计：${SUPPORTED_PROVIDERS.length}个Provider`);