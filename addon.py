from mitmproxy import http, ctx
import os
import urllib.request
import json

VERIFY_URL = "https://app.vocabgo.com/student/api/Student/Main?timestamp=1704182548197&version=2.6.1.231204&app_type=1"
TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.txt")


def verify_token(token: str) -> bool:
    try:
        no_proxy = urllib.request.ProxyHandler({})
        opener = urllib.request.build_opener(no_proxy)
        req = urllib.request.Request(VERIFY_URL, headers={"UserToken": token})
        with opener.open(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("code") == 1
    except Exception as e:
        print(f"⚠️  验证异常: {e}")
        return False


class TokenCatcher:
    def request(self, flow: http.HTTPFlow):
        print(f"[请求] {flow.request.method} {flow.request.pretty_url}")

    def response(self, flow: http.HTTPFlow):
        print(f"[响应] {flow.response.status_code} {flow.request.pretty_url}")
        if flow.request.host != "app.vocabgo.com":
            return
        token = flow.request.headers.get("UserToken")
        if not token:
            return
        print(f"\n🔍 检测到 UserToken，正在验证...")
        if verify_token(token):
            print(f"✅ Token 有效！")
            with open(TOKEN_FILE, "w", encoding="utf-8") as f:
                f.write(token)
            print(f"📄 已保存到 {TOKEN_FILE}")
            print("🎉 获取成功，即将退出...\n")
            ctx.master.shutdown()
        else:
            print("❌ Token 已失效！请重新在微信中打开：")
            print("   https://app.vocabgo.com/student/#/authorize")
            print("⏳ 继续监听...\n")


addons = [TokenCatcher()]
