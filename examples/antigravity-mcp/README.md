# Antigravity 向け Yahoo! テキスト解析 MCP プロキシ

Google Antigravity から LINEヤフーの「[テキスト解析 MCP サーバ](https://developer.yahoo.co.jp/webapi/jlp/mcp-guide.html)」（`https://jlp.yahooapis.jp/mcp`）を利用するための、Python 3 標準ライブラリのみ（追加パッケージ不要）のローカル stdio MCP プロキシです。

## なぜプロキシが必要か

Antigravity の `mcp_config.json` に `https://jlp.yahooapis.jp/mcp` を直接設定すると、以下の仕様差により全ツールが無効化されるケースがあります。`server.py` では次の 3 点を吸収して中継します。

1. **【対応1】`inputSchema` / ツール定義の非対応項目を除外**: `examples`・`patternProperties`・`outputSchema`・`title` 等を落とし、Antigravity で扱える標準的な JSON Schema に正規化
2. **【対応2】ツール名のドット（`.`）を変換**: `jlp.maservice.parse` を `jlp_maservice_parse` として公開し、`tools/call` 時に元の名前へ戻して転送
3. **【対応3】`content` の補完**: `tools/call` の応答が `structuredContent` のみの場合、JSON テキストを `content` に補完

## 動作環境

- Google Antigravity
- Python 3（標準ライブラリのみで動作するため `pip install` は不要）
- [Yahoo!デベロッパーネットワーク](https://developer.yahoo.co.jp/) の Client ID（アプリケーション ID）

## 動かす手順

### 1. リポジトリを `git clone` する

```bash
git clone https://github.com/t-ina17/ly-textwebapi-lab.git
cd ly-textwebapi-lab/examples/antigravity-mcp
```

`mcp_config.json` には `server.py` の絶対パスを指定するため、ここでパスを確認しておきます。

```bash
pwd
# 例: /Users/<ユーザー名>/work/ly-textwebapi-lab/examples/antigravity-mcp
```

### 2. Client ID を取得する

[Yahoo!デベロッパーネットワーク](https://developer.yahoo.co.jp/) にログインし、Client ID（アプリケーション ID）を発行します。

### 3. Antigravity の `mcp_config.json` を設定する

Antigravity の MCP 設定ファイル（`~/.gemini/antigravity/mcp_config.json`、環境によっては `~/.gemini/config/mcp_config.json`）に、`mcp_config.example.json` を参考にして以下を追記します。

- `args`: 手順 1 で確認した `server.py` の絶対パス
- `env.YAHOO_APP_ID`: 手順 2 で取得した Client ID
- `command`: 環境に合わせて変更（`which python3` で確認できます）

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

### 4. Antigravity を再起動する

`mcp_config.json` の変更を反映させるため、**Antigravity を再起動**します。

### 5. 動作確認する

#### Antigravity のチャットから試す

新しい会話を開き、次のように指示します。

```text
『すもももももももものうち』を yahoo-jlp MCP（jlp_maservice_parse）で形態素解析して
```

`jlp_maservice_parse` が呼び出され、形態素解析の結果（`tokens`）が返ってくれば成功です。

#### （任意）ターミナルからプロキシ単体で疎通確認する

Antigravity 側でうまく認識されない場合は、ターミナルから直接 `tools/list` を送ってプロキシ単体の動作を確認できます。

```bash
YAHOO_APP_ID="<あなたのClient ID>" python3 server.py <<'EOF'
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
EOF
```

12 個のツール一覧（`jlp_maservice_parse` 等）が JSON で返れば、プロキシと Client ID の設定は正常です。

## 注意事項

- `mcp_config.json` に記載した Client ID は第三者に公開しないよう管理してください（`.gitignore` ではローカルの `mcp_config.json` や `.env` を除外しています）。
- テキスト解析 MCP サーバの利用にあたっては、LINEヤフーの[公式ガイド](https://developer.yahoo.co.jp/webapi/jlp/mcp-guide.html)および[利用規約・ガイドライン](https://developer.yahoo.co.jp/terms/)に従ってください。
