#!/usr/bin/env python
"""
简单测试脚本，验证重定向摘要功能。
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("测试1: 导入验证")
print("=" * 80)

try:
    import httpx
    print(f"✅ 成功导入 httpx")
    print(f"   httpx 版本: {httpx.__version__}")
except Exception as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

print("\n检查顶层导出...")
if hasattr(httpx, 'RedirectHop'):
    print(f"✅ httpx.RedirectHop 已导出")
else:
    print(f"❌ httpx.RedirectHop 未导出")

if hasattr(httpx, 'RedirectSummary'):
    print(f"✅ httpx.RedirectSummary 已导出")
else:
    print(f"❌ httpx.RedirectSummary 未导出")

if hasattr(httpx.Response, 'redirect_summary'):
    print(f"✅ Response.redirect_summary 已定义")
else:
    print(f"❌ Response.redirect_summary 未定义")

print("\n" + "=" * 80)
print("测试2: 直接实例化 RedirectHop")
print("=" * 80)

try:
    hop = httpx.RedirectHop(
        method="GET",
        url=httpx.URL("https://example.com/redirect"),
        status_code=301
    )
    print(f"✅ RedirectHop 实例化成功")
    print(f"   method: {hop.method}")
    print(f"   url: {hop.url}")
    print(f"   status_code: {hop.status_code}")
    
    hop_dict = hop.to_dict()
    print(f"\n✅ hop.to_dict() 结果:")
    print(f"   {hop_dict}")
except Exception as e:
    print(f"❌ RedirectHop 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("测试3: 直接实例化 RedirectSummary")
print("=" * 80)

try:
    summary = httpx.RedirectSummary(
        hops=[hop],
        final_url=httpx.URL("https://example.com/final"),
        final_status_code=200
    )
    print(f"✅ RedirectSummary 实例化成功")
    print(f"   redirect_count: {summary.redirect_count}")
    print(f"   has_redirects: {summary.has_redirects}")
    print(f"   final_url: {summary.final_url}")
    print(f"   final_status_code: {summary.final_status_code}")
    
    summary_dict = summary.to_dict()
    print(f"\n✅ summary.to_dict() 结果:")
    import json
    print(json.dumps(summary_dict, indent=4))
except Exception as e:
    print(f"❌ RedirectSummary 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("测试4: 同步客户端重定向摘要")
print("=" * 80)

def mock_handler(request):
    path = request.url.path
    if path == "/start":
        return httpx.Response(301, headers={"Location": "/step1"})
    elif path == "/step1":
        return httpx.Response(302, headers={"Location": "/final"})
    elif path == "/final":
        return httpx.Response(200, json={"status": "ok"})
    else:
        return httpx.Response(200)

try:
    client = httpx.Client(transport=httpx.MockTransport(mock_handler))
    print(f"✅ 创建同步客户端成功")
    
    # 测试无重定向
    print("\n4.1 测试无重定向场景...")
    response = client.get("https://example.com/no-redirect", follow_redirects=True)
    summary = response.redirect_summary
    print(f"   状态码: {response.status_code}")
    print(f"   URL: {response.url}")
    print(f"   summary.has_redirects: {summary.has_redirects}")
    print(f"   summary.redirect_count: {summary.redirect_count}")
    
    # 测试重定向
    print("\n4.2 测试重定向场景 (301 -> 302 -> 200)...")
    response = client.get("https://example.com/start", follow_redirects=True)
    summary = response.redirect_summary
    print(f"   状态码: {response.status_code}")
    print(f"   URL: {response.url}")
    print(f"   history 长度: {len(response.history)}")
    print(f"   summary.has_redirects: {summary.has_redirects}")
    print(f"   summary.redirect_count: {summary.redirect_count}")
    
    print("\n4.3 遍历 summary.hops...")
    for i, hop in enumerate(summary.hops):
        print(f"   [{i}] {hop.method} {hop.url} -> {hop.status_code}")
    
    print("\n4.4 完整 to_dict() 输出...")
    import json
    print(json.dumps(summary.to_dict(), indent=4))
    
except Exception as e:
    print(f"❌ 同步客户端测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("✅ 所有测试完成!")
print("=" * 80)
