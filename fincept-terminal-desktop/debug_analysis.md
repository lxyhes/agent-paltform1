## AI聊天无法使用的深度分析

### 🔍 问题现象
用户已经配置了DeepSeek大模型，但AI聊天无法使用，提示：
```
[ERROR]Missing credentials.Please pass an apikey,or set the opENAI_API_KEY environment variable.
```

### 📊 调用链路分析

#### 1. 前端配置流程
```
用户填写API Key 
  → updateLLMConfig更新llmConfigs状态
  → 用户点击保存
  → handleSaveLLMConfig保存到数据库
```

#### 2. 聊天调用流程
```
用户发送消息
  → handleSendMessage
  → llmApiService.chat()
  → invoke('db_get_llm_configs')
  → 找到is_active=true的配置
  → 提取apiKey: activeConfig.api_key
  → callDeepSeek()
  → callOpenAI(config)
  → ChatOpenAI({openAIApiKey: config.apiKey})
```

### 🐛 潜在问题点

#### 问题1：API Key字段名不匹配
- Rust数据库表：`api_key`（蛇形命名）
- sqliteService.ts LLMConfig：`api_key`（蛇形命名）
- llmApi.ts LLMConfig：`apiKey`（驼峰命名）

在llmApi.ts第606行：
```typescript
apiKey: activeConfig.api_key,  // ✅ 正确转换
```

这个转换应该是正确的。

#### 问题2：配置没有保存到数据库
之前的bug：`getVisibleProviderConfigs()`创建临时配置，但保存时使用`llmConfigs`过滤，导致新配置被过滤掉。

✅ 已修复：保存时使用`getVisibleProviderConfigs()`

#### 问题3：加载时配置丢失
如果数据库中没有DeepSeek配置，`loadLLMConfigs`只会加载数据库中的配置，DeepSeek的临时配置会丢失。

#### 问题4：is_active设置不正确
保存时需要调用`setActiveLLMProvider`来设置active provider。

### 🎯 关键问题

**最可能的原因：DeepSeek配置没有被设置为active！**

在handleSaveLLMConfig中：
```typescript
// 设置当前选中的Provider为active
if (activeProvider && (activeProvider === 'fincept' || activeProvider === 'ollama' || 
    configsToSave.some(c => c.provider === activeProvider))) {
  await sqliteService.setActiveLLMProvider(activeProvider);
}
```

这个逻辑的问题是：如果`activeProvider`是'deepseek'，但`configsToSave`中没有deepseek（因为API Key为空被过滤掉），那么deepseek不会被设置为active！

### 💡 解决方案

修改保存逻辑，确保用户选择的Provider总是被设置为active，即使它没有API Key（除了fincept和ollama）。

或者，更简单的方法：在保存时，总是将当前选中的Provider设置为active。