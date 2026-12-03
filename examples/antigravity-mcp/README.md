# Antigravity 向け Yahoo! テキスト解析 MCP プロキシ

Google Antigravity から LINEヤフーの「[テキスト解析 MCP サーバ](https://developer.yahoo.co.jp/webapi/jlp/mcp-guide.html)」（`https://jlp.yahooapis.jp/mcp`）を利用するための、Python 3 標準ライブラリのみ（追加パッケージ不要）のローカル stdio MCP プロキシです。

## なぜプロキシが必要か

Antigravity の `mcp_config.json` に `https://jlp.yahooapis.jp/mcp` を直接設定すると、以下の仕様差により全ツールが無効化されるケースがあります。`server.py` では次の 3 点を吸収して中継します。

1. **【対応1】`inputSchema` / ツール定義の非対応項目を除外**: `examples`・`patternProperties`・`outputSchema`・`title` 等を落とし、Antigravity で扱える標準的な JSON Schema に正規化
2. **【対応2】ツール名のドット（`.`）を変換**: `jlp.maservice.parse` を `jlp_maservice_parse` として公開し、`tools/call` 時に元の名前へ戻して転送
3. **【対応3】`content` の補完**: `tools/call` の応答が `structuredContent` のみの場合、JSON テキストを `content` に補完

## セットアップ

1. [Yahoo!デベロッパーネットワーク](https://developer.yahoo.co.jp/) で Client ID（アプリケーション ID）を取得します。
2. `mcp_config.example.json` を参考に、Antigravity の設定ファイル（`~/.gemini/antigravity/mcp_config.json`）へ以下を追記します。

```json
{
  "mcpServers": {
    "yahoo-jlp": {
      "command": "/usr/bin/python3",
      "args": [
        "/path/to/ly-textwebapi-lab/examples/antigravity-mcp/server.py"
      ],
      "env": {
        "YAHOO_APP_ID": "<あなたのClient ID>"
      }
    }
  }
}
```

3. Antigravity を再起動して設定を反映します。

## 動作確認例

Antigravity のチャットで次のように指示します。

```text
『すもももももももものうち』を yahoo-jlp MCP（jlp_maservice_parse）で形態素解析して
```
