# Antigravity 向け Yahoo! テキスト解析 MCP プロキシ

Google Antigravity から LINEヤフーの「[テキスト解析 MCP サーバ](https://developer.yahoo.co.jp/webapi/jlp/mcp-guide.html)」（`https://jlp.yahooapis.jp/mcp`）を利用するための、Python 3 標準ライブラリのみ（追加パッケージ不要）のローカル stdio MCP プロキシです。

## なぜプロキシが必要か

Antigravity の `mcp_config.json` に `https://jlp.yahooapis.jp/mcp` を直接設定すると、以下の 2 つの仕様差により利用できません。`server.py` ではこの 2 点を吸収して中継します。

1. **【対応1】ツール名のドット（`.`）を変換**: Antigravity はドットを含むツール名（`jlp.maservice.parse` 等）の登録を弾くため、`_` 区切り（`jlp_maservice_parse`）として公開し、`tools/call` 時に元の名前へ戻して転送
2. **【対応2】`content` の補完**: Yahoo MCP の `tools/call` は `structuredContent` のみを返し、そのままでは Antigravity 側で出力が空になるため、JSON テキストを `content` に補完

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

新しい会話を開き、[公式ガイド](https://developer.yahoo.co.jp/webapi/jlp/mcp-guide.html)の実行例を試してみます。

- **利用可能なツールを確認する**

```text
yahoo-jlp の MCP サーバで利用できるツールを一覧で教えてください
```

- **形態素解析を行う（`jlp_maservice_parse`）**

```text
次の文を形態素解析してください。
単語ごとに区切り、品詞と読みも分かるように整理してください。

私は昨日、東京駅で友人と会いました。
```

- **固有表現を抽出する（`jlp_nerservice_extract`）**

```text
次の文章から固有表現を抽出し、種類ごとの件数を集計してください。
人名、組織名、地名、時刻ごとに整理してください。

総務省の加藤花子さんは、午前10時に東京駅に到着しました。
東京国際フォーラムでは、観光庁の山田一郎さんと合流し、防災施策に関する説明を受けました。
その後、新宿区役所を訪問しました。
```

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
- テキスト解析 MCP サーバの利用にあたっては、LINEヤフーの[公式ガイド](https://developer.yahoo.co.jp/webapi/jlp/mcp-guide.html)および[ガイドライン](https://developer.yahoo.co.jp/guideline/)に従ってください。
