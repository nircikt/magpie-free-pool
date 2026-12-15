# free-pool

Magpie 匿名免费模型池，将 Kilo、LLM7、Pollinations 汇总到一张供应商卡片。免注册、免 API key，支持自动健康检测、模型列表刷新和限流退避。

## 安装

```sh
magpie plugin add github:nircikt/magpie-free-pool
echo anonymous | magpie plugin login free-pool
magpie provider on free-pool
```

安装后在 Magpie 中选择 `free-pool` 下的模型。模型 ID 格式为 `free-pool/<来源>/<模型>`，例如 `free-pool/kilo-free/openrouter/free`。

## 功能

- **多源合一**：默认接入 Kilo、LLM7、Pollinations，OVH 可选启用。
- **自动维护**：定期通过真实聊天请求检测可用性，更新模型列表。
- **限流退避**：按来源控制请求节奏，遇到限流自动冷却。

免费端点的可用模型和配额以各运营方为准，调用受出口 IP 限制。OVH 默认关闭，启用需自备 OAuth token。

## 选项

| 选项 | 默认值 | 说明 |
| --- | --- | --- |
| `anonymousKey` | `"anonymous"` | 匿名请求使用的占位 key |
| `autoRefresh` | `true` | 自动健康检测与模型列表刷新 |
| `enableOvh` | `false` | 启用 OVH 来源 |

## 验证与开发

```sh
magpie plugin list
magpie provider test free-pool
node --test
```

遇到连接超时或代理问题，查看 [常见问题](docs/known-issues.md)。版本记录见 [CHANGELOG](CHANGELOG.md)。

## 许可

[MIT](LICENSE)
