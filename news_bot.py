#!/usr/bin/env python3
"""
スタートアップ・資金調達ニュースボット
Web検索で最新ニュースを取得し、日本語で要約してSlackに投稿する
"""

import json
import os
import sys
from datetime import datetime, timezone, timedelta

import anthropic
import urllib.request


def get_startup_news() -> str:
    """Anthropic web_search ツールを使ってスタートアップ・資金調達ニュースを取得・要約する"""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y年%m月%d日")

    messages = [
        {
            "role": "user",
            "content": (
                f"今日は{today}です。"
                "以下のトピックについて最新ニュースをWeb検索して、日本語で詳しく要約してください。\n\n"
                "検索トピック:\n"
                "1. 国内スタートアップの資金調達（直近1週間）\n"
                "2. グローバルなスタートアップ・VC投資動向（直近1週間）\n"
                "3. 注目のスタートアップ企業の動向\n\n"
                "回答フォーマット:\n"
                "各トピックについて3〜5件のニュースを箇条書きで紹介し、"
                "それぞれ企業名・調達額・ラウンド・事業内容を含めてください。"
                "最後に今週のトレンドまとめを2〜3文で追加してください。"
            ),
        }
    ]

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        tools=[{"type": "web_search_20260209", "name": "web_search"}],
        messages=messages,
    )

    # テキストブロックを抽出
    result_text = ""
    for block in response.content:
        if block.type == "text":
            result_text += block.text

    return result_text


def format_slack_message(news_text: str) -> dict:
    """Slackメッセージをフォーマットする"""
    today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y年%m月%d日")

    return {
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📰 スタートアップ・資金調達ニュース ({today})",
                    "emoji": True,
                },
            },
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": news_text,
                },
            },
            {"type": "divider"},
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"🤖 Claude Opus 4.6 + Web Search | {today} 17:00 JST",
                    }
                ],
            },
        ]
    }


def post_to_slack(message: dict) -> None:
    """Slack Webhookにメッセージを投稿する"""
    webhook_url = os.environ["SLACK_WEBHOOK_URL"]
    payload = json.dumps(message).encode("utf-8")

    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(req) as response:
        status = response.status
        if status != 200:
            raise RuntimeError(f"Slack webhook failed: HTTP {status}")

    print("✅ Slackへの投稿が完了しました")


def main() -> None:
    # 環境変数チェック
    missing = [v for v in ("ANTHROPIC_API_KEY", "SLACK_WEBHOOK_URL") if not os.environ.get(v)]
    if missing:
        print(f"❌ 環境変数が設定されていません: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

    print("🔍 最新ニュースを検索・要約中...")
    news_text = get_startup_news()

    print("📤 Slackに投稿中...")
    slack_message = format_slack_message(news_text)
    post_to_slack(slack_message)


if __name__ == "__main__":
    main()
