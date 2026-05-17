from mitmproxy import http, ctx
import os
import urllib.request
import json

VERIFY_URL = "https://xhbcs.henau.edu.cn/api/checkin/available-rules"
RECORDS_URL = "https://xhbcs.henau.edu.cn/api/checkin/records"
TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.txt")
UA_INFO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ua_info.json")


VERIFY_HEADERS = {
    "Host": "xhbcs.henau.edu.cn",
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
    "Accept": "application/json, text/plain, */*",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
    "Referer": "https://xhbcs.henau.edu.cn/",
    "Accept-Language": "zh-CN,zh-Hans;q=0.9",
    "Priority": "u=3, i",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Connection": "keep-alive"
}


def verify_token(token: str) -> bool:
    try:
        no_proxy = urllib.request.ProxyHandler({})
        opener = urllib.request.build_opener(no_proxy)
        headers = {**VERIFY_HEADERS, "Authorization": f"Bearer {token}"}
        req = urllib.request.Request(VERIFY_URL, headers=headers)
        with opener.open(req, timeout=8) as resp:
            code = resp.getcode()
            return code == 200
    except Exception as e:
        print(f"⚠️  验证异常: {e}")
        return False


def fetch_earliest_checkin_record(token: str) -> dict:
    try:
        no_proxy = urllib.request.ProxyHandler({})
        opener = urllib.request.build_opener(no_proxy)
        headers = {**VERIFY_HEADERS, "Authorization": f"Bearer {token}"}
        req = urllib.request.Request(RECORDS_URL, headers=headers)

        with opener.open(req, timeout=10) as resp:
            if resp.getcode() != 200:
                print(f"⚠️  获取签到记录失败，状态码: {resp.getcode()}")
                return {}

            data = json.loads(resp.read().decode('utf-8'))

            if data.get("code") != 200:
                print(f"⚠️  接口返回错误 (code={data.get('code')}): {data.get('message', '未知错误')}")
                print(f"⚠️  可能原因：1) 还没有签到记录 2) 接口权限不足 3) Token 无效")
                print(f"⚠️  将使用默认配置生成签到数据模板")

                # 生成默认的签到数据模板
                checkin_data = {
                    "token": token,
                    "ruleId": "1",
                    "latitude": "",
                    "longitude": "",
                    "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
                    "deviceModel": "iPhone",
                    "deviceSystem": "iOS",
                    "locationAddress": "",
                    "city": "",
                    "road": "",
                    "poi": ""
                }

                with open(UA_INFO_FILE, "w", encoding="utf-8") as f:
                    json.dump(checkin_data, f, indent=2, ensure_ascii=False)

                print(f"📱 已保存默认签到数据模板到 {UA_INFO_FILE}")
                print(f"⚠️  请手动填写经纬度等信息")
                return checkin_data

            records = data.get("data", [])
            if not records:
                print("⚠️  没有找到签到记录，将使用默认配置")
                checkin_data = {
                    "token": token,
                    "ruleId": "1",
                    "latitude": "",
                    "longitude": "",
                    "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
                    "deviceModel": "iPhone",
                    "deviceSystem": "iOS",
                    "locationAddress": "",
                    "city": "",
                    "road": "",
                    "poi": ""
                }

                with open(UA_INFO_FILE, "w", encoding="utf-8") as f:
                    json.dump(checkin_data, f, indent=2, ensure_ascii=False)

                print(f"📱 已保存默认签到数据模板到 {UA_INFO_FILE}")
                return checkin_data

            earliest = min(records, key=lambda x: x.get("createdAt", ""))

            checkin_data = {
                "token": token,
                "ruleId": str(earliest.get("ruleId", "1")),
                "latitude": str(earliest.get("latitude", "")),
                "longitude": str(earliest.get("longitude", "")),
                "userAgent": earliest.get("userAgent", ""),
                "deviceModel": earliest.get("deviceModel", "iPhone"),
                "deviceSystem": earliest.get("deviceSystem", "iOS"),
                "locationAddress": earliest.get("locationAddress", ""),
                "city": earliest.get("city", ""),
                "road": earliest.get("road", ""),
                "poi": earliest.get("poi", "")
            }

            with open(UA_INFO_FILE, "w", encoding="utf-8") as f:
                json.dump(checkin_data, f, indent=2, ensure_ascii=False)

            print(f"📱 已保存签到数据到 {UA_INFO_FILE}")
            print(f"   User-Agent: {checkin_data['userAgent'][:50]}...")
            print(f"   设备: {checkin_data['deviceModel']} ({checkin_data['deviceSystem']})")
            print(f"   位置: {checkin_data['latitude']}, {checkin_data['longitude']}")

            return checkin_data

    except Exception as e:
        print(f"⚠️  获取签到记录异常: {e}")
        print(f"⚠️  将使用默认配置生成签到数据模板")

        checkin_data = {
            "token": token,
            "ruleId": "1",
            "latitude": "",
            "longitude": "",
            "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
            "deviceModel": "iPhone",
            "deviceSystem": "iOS",
            "locationAddress": "",
            "city": "",
            "road": "",
            "poi": ""
        }

        try:
            with open(UA_INFO_FILE, "w", encoding="utf-8") as f:
                json.dump(checkin_data, f, indent=2, ensure_ascii=False)
            print(f"📱 已保存默认签到数据模板到 {UA_INFO_FILE}")
        except Exception as write_error:
            print(f"⚠️  写入文件失败: {write_error}")

        return checkin_data


class TokenCatcher:
    def request(self, flow: http.HTTPFlow):
        print(f"[请求] {flow.request.method} {flow.request.pretty_url}")

    def response(self, flow: http.HTTPFlow):
        print(f"[响应] {flow.response.status_code} {flow.request.pretty_url}")
        if flow.request.host != "xhbcs.henau.edu.cn":
            return
        auth = flow.request.headers.get("Authorization")
        if not auth or not auth.startswith("Bearer "):
            return
        token = auth[len("Bearer "):]
        print(f"\n🔍 检测到 Authorization Token，正在验证...")
        if verify_token(token):
            print(f"✅ Token 有效！")
            with open(TOKEN_FILE, "w", encoding="utf-8") as f:
                f.write(token)
            print(f"📄 已保存到 {TOKEN_FILE}")

            print(f"\n🔍 正在获取签到记录中的 UA 信息...")
            fetch_earliest_checkin_record(token)

            print("🎉 获取成功，即将退出...\n")
            ctx.master.shutdown()
        else:
            print("❌ Token 已失效！请重新登录：")
            print("   https://xhbcs.henau.edu.cn")
            print("⏳ 继续监听...\n")


addons = [TokenCatcher()]
