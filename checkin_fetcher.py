"""
签到记录获取模块
从接口获取最早的签到记录数据（包括 UA 等信息）
"""
import urllib.request
import json
import base64
from typing import Optional, Dict, Any
from datetime import datetime


class CheckinFetcher:
    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://xhbcs.henau.edu.cn"
        self.records_url = f"{self.base_url}/api/checkin/records"

    def _make_request(self, url: str) -> Optional[Dict[str, Any]]:
        """发起 HTTP 请求"""
        headers = {
            "Host": "xhbcs.henau.edu.cn",
            "Accept": "application/json, text/plain, */*",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
            "Authorization": f"Bearer {self.token}",
            "Sec-Fetch-Dest": "empty",
            "Referer": f"{self.base_url}/",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
            "Priority": "u=3, i",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Connection": "keep-alive"
        }

        try:
            no_proxy = urllib.request.ProxyHandler({})
            opener = urllib.request.build_opener(no_proxy)
            req = urllib.request.Request(url, headers=headers)

            with opener.open(req, timeout=10) as resp:
                if resp.getcode() == 200:
                    data = resp.read()
                    return json.loads(data.decode('utf-8'))
                else:
                    print(f"请求失败，状态码: {resp.getcode()}")
                    return None
        except Exception as e:
            print(f"请求异常: {e}")
            return None

    def get_earliest_record(self) -> Optional[Dict[str, Any]]:
        """获取最早的签到记录"""
        result = self._make_request(self.records_url)

        if not result:
            return None

        if result.get("code") != 200:
            print(f"接口返回错误: {result.get('message', '未知错误')}")
            return None

        records = result.get("data", [])
        if not records:
            print("没有找到签到记录")
            return None

        earliest = min(records, key=lambda x: x.get("createdAt", ""))
        return earliest

    def get_all_records(self) -> Optional[list]:
        """获取所有签到记录"""
        result = self._make_request(self.records_url)

        if not result:
            return None

        if result.get("code") != 200:
            print(f"接口返回错误: {result.get('message', '未知错误')}")
            return None

        return result.get("data", [])

    def extract_checkin_data(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """从签到记录中提取签到所需的完整数据"""
        return {
            "token": self.token,
            "ruleId": str(record.get("ruleId", "1")),
            "latitude": str(record.get("latitude", "")),
            "longitude": str(record.get("longitude", "")),
            "userAgent": record.get("userAgent", ""),
            "deviceModel": record.get("deviceModel", "iPhone"),
            "deviceSystem": record.get("deviceSystem", "iOS"),
            "locationAddress": record.get("locationAddress", ""),
            "city": record.get("city", ""),
            "road": record.get("road", ""),
            "poi": record.get("poi", "")
        }

    def decode_jwt_expiry(self, token: str) -> Optional[Dict[str, Any]]:
        """解析 JWT token 获取过期时间"""
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return None

            payload = parts[1]
            padding = 4 - len(payload) % 4
            if padding != 4:
                payload += '=' * padding

            decoded = base64.urlsafe_b64decode(payload)
            payload_data = json.loads(decoded)

            exp_timestamp = payload_data.get('exp')
            if not exp_timestamp:
                return None

            exp_datetime = datetime.fromtimestamp(exp_timestamp)
            now = datetime.now()
            days_remaining = (exp_datetime - now).days

            return {
                "exp_timestamp": exp_timestamp,
                "exp_datetime": exp_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                "days_remaining": days_remaining,
                "is_valid": exp_datetime > now
            }
        except Exception as e:
            print(f"解析 JWT 失败: {e}")
            return None


def main():
    """测试函数"""
    import os

    token_file = os.path.join(os.path.dirname(__file__), "token.txt")

    if not os.path.exists(token_file):
        print("未找到 token.txt 文件，请先获取 Token")
        return

    with open(token_file, "r", encoding="utf-8") as f:
        token = f.read().strip()

    if not token:
        print("Token 为空")
        return

    fetcher = CheckinFetcher(token)

    print("正在获取签到记录...")
    earliest = fetcher.get_earliest_record()

    if earliest:
        print("\n最早的签到记录:")
        print(json.dumps(earliest, indent=2, ensure_ascii=False))

        print("\n提取的 UA 信息:")
        ua_info = fetcher.extract_ua_info(earliest)
        print(json.dumps(ua_info, indent=2, ensure_ascii=False))

    print("\n所有签到记录:")
    all_records = fetcher.get_all_records()
    if all_records:
        print(f"共 {len(all_records)} 条记录")
        for i, record in enumerate(all_records, 1):
            print(f"\n记录 {i}:")
            print(f"  时间: {record.get('createdAt', 'N/A')}")
            print(f"  UA: {record.get('userAgent', 'N/A')}")
            print(f"  IP: {record.get('ip', 'N/A')}")


if __name__ == "__main__":
    main()
