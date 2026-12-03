#!/usr/bin/env python3
import json
import os
import sys
from typing import Any, Dict, List, Optional
from urllib import request

APPID = os.environ.get("YAHOO_APP_ID", "").strip()
URL = os.environ.get("YAHOO_MCP_URL", "https://jlp.yahooapis.jp/mcp")

# 【対応1】inputSchema から非対応キーワード（examples, patternProperties,
# exclusiveMinimum, exclusiveMaximum, contentEncoding, contentMediaType,
# additionalProperties 等）を除外するため、Antigravity で扱える標準キーのみ許可
ALLOWED_KEYS = {
    "type",
    "description",
    "properties",
    "required",
    "items",
    "enum",
    "minimum",
    "maximum",
    "minItems",
    "maxItems",
    "format",
    "pattern",
}

# 【対応2】変換後のツール名（_）から Yahoo 側の元のツール名（.）への対応表
NAME_MAP: Dict[str, str] = {}


def post_mcp(param_dic: Dict[str, Any]) -> Dict[str, Any]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "Yahoo AppID: {}".format(APPID),
    }
    params = json.dumps(param_dic, ensure_ascii=False).encode()
    req = request.Request(URL, params, headers)
    with request.urlopen(req, timeout=30) as res:
        body = res.read()
    raw = body.decode(errors="replace").strip()

    # SSE 形式（data: {...}）で返った場合にも対応
    if not raw.startswith("{"):
        for line in raw.splitlines():
            if line.startswith("data:"):
                data = line[5:].strip()
                if data.startswith("{"):
                    return json.loads(data)
    return json.loads(raw) if raw else {}


# 【対応1】inputSchema から非対応キーワードを再帰的に除外
def sanitize_schema(schema: Any) -> Dict[str, Any]:
    if not isinstance(schema, dict):
        return {"type": "object", "properties": {}}

    clean_schema: Dict[str, Any] = {}
    for k, v in schema.items():
        if k not in ALLOWED_KEYS:
            continue
        if k == "properties" and isinstance(v, dict):
            clean_schema[k] = {pk: sanitize_schema(pv) for pk, pv in v.items()}
        elif k == "items" and isinstance(v, dict):
            clean_schema[k] = sanitize_schema(v)
        else:
            clean_schema[k] = v

    if "type" not in clean_schema:
        if "properties" in clean_schema:
            clean_schema["type"] = "object"
        elif "items" in clean_schema:
            clean_schema["type"] = "array"
        else:
            clean_schema["type"] = "string"
    return clean_schema


def fetch_tools() -> List[Dict[str, Any]]:
    # Yahoo 側のツール一覧を取得
    param_dic = {
        "id": "tools-list",
        "jsonrpc": "2.0",
        "method": "tools/list",
        "params": {},
    }
    res_tools = post_mcp(param_dic)
    if "error" in res_tools:
        raise RuntimeError(res_tools["error"])

    tools: List[Dict[str, Any]] = []
    for tool in res_tools.get("result", {}).get("tools", []):
        orig_name = tool.get("name", "")
        if not orig_name:
            continue

        # 【対応2】ツール名のドット（.）をアンダースコア（_）へ変換し、逆引き用に対応表へ登録
        safe_name = orig_name.replace(".", "_")
        NAME_MAP[safe_name] = orig_name
        NAME_MAP[orig_name] = orig_name

        # 【対応1】inputSchema の非対応キーワードを除去し、outputSchema や title も落とす
        clean_schema = sanitize_schema(tool.get("inputSchema"))
        clean_schema.setdefault("properties", {})
        tools.append({
            "name": safe_name,
            "description": tool.get("description", ""),
            "inputSchema": clean_schema,
        })
    return tools


def handle_request(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    # 通知（id なし）には応答しない
    if req_id is None:
        return None

    try:
        if method == "initialize":
            param_dic = {
                "id": req_id,
                "jsonrpc": "2.0",
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": params.get("clientInfo", {}),
                },
            }
            res_init = post_mcp(param_dic)
            server_info = res_init.get("result", {}).get("serverInfo", {})
            result: Dict[str, Any] = {
                "protocolVersion": params.get("protocolVersion", "2025-03-26"),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": server_info.get("name", "yahoo-jlp-mcp-proxy"),
                    "version": server_info.get("version", "1.0.0"),
                },
            }

        elif method == "tools/list":
            result = {"tools": fetch_tools()}

        elif method == "tools/call":
            # 【対応2】アンダースコア区切りのツール名を Yahoo 側のドット区切り名へ戻して転送
            req_name = params.get("name", "")
            if req_name not in NAME_MAP:
                fetch_tools()
            orig_name = NAME_MAP.get(req_name, req_name)

            param_dic = {
                "id": req_id,
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {
                    "name": orig_name,
                    "arguments": params.get("arguments") or {},
                },
            }
            res_call = post_mcp(param_dic)
            if "error" in res_call:
                return {"id": req_id, "jsonrpc": "2.0", "error": res_call["error"]}

            result = dict(res_call.get("result") or {})
            # 【対応3】MCP 2025-06-18 仕様の structuredContent のみ返り content が省略されている場合、
            # content を参照するクライアントでも結果が空にならないよう JSON テキストを補完
            if not result.get("content") and "structuredContent" in result:
                result["content"] = [
                    {
                        "type": "text",
                        "text": json.dumps(result["structuredContent"], ensure_ascii=False),
                    }
                ]

        elif method == "ping":
            result = {}
        elif method == "resources/list":
            result = {"resources": []}
        elif method == "prompts/list":
            result = {"prompts": []}
        else:
            return {
                "id": req_id,
                "jsonrpc": "2.0",
                "error": {"code": -32601, "message": "未対応メソッド: {}".format(method)},
            }

        return {"id": req_id, "jsonrpc": "2.0", "result": result}

    except Exception as e:
        print("[yahoo-jlp-mcp-proxy] {} エラー: {}".format(method, e), file=sys.stderr, flush=True)
        return {"id": req_id, "jsonrpc": "2.0", "error": {"code": -32603, "message": str(e)}}


def main() -> None:
    if not APPID:
        raise RuntimeError("環境変数 YAHOO_APP_ID を設定してください")

    # 日本語の文字化けを防ぐため標準入出力を UTF-8 に固定
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as e:
            print("[yahoo-jlp-mcp-proxy] JSON パースエラー: {}".format(e), file=sys.stderr, flush=True)
            continue

        res = handle_request(msg)
        if res is not None:
            print(json.dumps(res, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
