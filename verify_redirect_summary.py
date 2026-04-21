#!/usr/bin/env python
"""
HTTPX 重定向摘要功能综合验证脚本。

验证内容：
1. 顶层导出 (RedirectHop, RedirectSummary)
2. 同步客户端重定向摘要
3. 异步客户端重定向摘要
4. to_dict() 机器可读格式输出
5. 文档示例验证
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import httpx


def print_header(title):
    """打印分隔标题。"""
    print("\n" + "=" * 80)
    print(f"# {title}")
    print("=" * 80)


def mock_redirect_handler(request: httpx.Request) -> httpx.Response:
    """
    模拟重定向的处理函数。
    
    重定向链路：
    /start (301) -> /step1 (302) -> /step2 (303) -> /final (200)
    """
    path = request.url.path
    
    if path == "/start":
        return httpx.Response(
            301,
            headers={"Location": "/step1"},
            content=b"Moved Permanently to /step1"
        )
    elif path == "/step1":
        return httpx.Response(
            302,
            headers={"Location": "/step2"},
            content=b"Found, redirecting to /step2"
        )
    elif path == "/step2":
        return httpx.Response(
            303,
            headers={"Location": "/final"},
            content=b"See Other, redirecting to /final"
        )
    elif path == "/final":
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            json={"message": "Final destination reached", "method": request.method}
        )
    elif path == "/no-redirect":
        return httpx.Response(
            200,
            json={"message": "No redirect needed"}
        )
    elif path == "/post-redirect":
        return httpx.Response(
            303,
            headers={"Location": "/final"},
            content=b"POST redirecting to GET /final"
        )
    else:
        return httpx.Response(404, json={"error": "Not found"})


def test_top_level_exports():
    """
    测试1: 验证顶层导出是否可用。
    """
    print_header("测试1: 顶层导出验证")
    
    print("\n1.1 检查 httpx.RedirectHop 是否可用...")
    assert hasattr(httpx, "RedirectHop"), "httpx.RedirectHop 未导出"
    print(f"    ✅ httpx.RedirectHop = {httpx.RedirectHop}")
    
    print("\n1.2 检查 httpx.RedirectSummary 是否可用...")
    assert hasattr(httpx, "RedirectSummary"), "httpx.RedirectSummary 未导出"
    print(f"    ✅ httpx.RedirectSummary = {httpx.RedirectSummary}")
    
    print("\n1.3 检查 Response.redirect_summary 属性是否可用...")
    assert hasattr(httpx.Response, "redirect_summary"), "Response.redirect_summary 未定义"
    print(f"    ✅ Response.redirect_summary 属性已定义")
    
    print("\n1.4 验证 RedirectHop 可以直接实例化...")
    hop = httpx.RedirectHop(
        method="GET",
        url=httpx.URL("https://example.com/redirect"),
        status_code=301
    )
    print(f"    ✅ RedirectHop(method='{hop.method}', url='{hop.url}', status_code={hop.status_code})")
    
    print("\n1.5 验证 RedirectSummary 可以直接实例化...")
    summary = httpx.RedirectSummary(
        hops=[hop],
        final_url=httpx.URL("https://example.com/final"),
        final_status_code=200
    )
    print(f"    ✅ RedirectSummary(redirect_count={summary.redirect_count}, has_redirects={summary.has_redirects})")
    
    print("\n" + "-" * 80)
    print("✅ 测试1 通过: 所有顶层导出正常可用")
    return True


def test_sync_client_no_redirect():
    """
    测试2: 同步客户端 - 无重定向场景。
    """
    print_header("测试2: 同步客户端 - 无重定向场景")
    
    client = httpx.Client(transport=httpx.MockTransport(mock_redirect_handler))
    
    print("\n2.1 发送请求到无重定向路径...")
    response = client.get("https://example.com/no-redirect", follow_redirects=True)
    print(f"    响应状态码: {response.status_code}")
    print(f"    响应URL: {response.url}")
    print(f"    response.history 长度: {len(response.history)}")
    
    print("\n2.2 获取 redirect_summary...")
    summary = response.redirect_summary
    
    print(f"    summary.has_redirects: {summary.has_redirects}")
    print(f"    summary.redirect_count: {summary.redirect_count}")
    print(f"    len(summary.hops): {len(summary.hops)}")
    print(f"    summary.final_url: {summary.final_url}")
    print(f"    summary.final_status_code: {summary.final_status_code}")
    
    assert summary.has_redirects is False
    assert summary.redirect_count == 0
    assert len(summary.hops) == 0
    assert summary.final_url == "https://example.com/no-redirect"
    assert summary.final_status_code == 200
    
    print("\n2.3 验证 to_dict() 输出...")
    summary_dict = summary.to_dict()
    print(f"    to_dict() 结果:")
    print(json.dumps(summary_dict, indent=4, ensure_ascii=False))
    
    assert summary_dict["has_redirects"] is False
    assert summary_dict["redirect_count"] == 0
    assert summary_dict["hops"] == []
    
    print("\n" + "-" * 80)
    print("✅ 测试2 通过: 无重定向场景正常工作")
    return True


def test_sync_client_single_redirect():
    """
    测试3: 同步客户端 - 单次重定向。
    """
    print_header("测试3: 同步客户端 - 单次重定向")
    
    client = httpx.Client(transport=httpx.MockTransport(mock_redirect_handler))
    
    print("\n3.1 发送 POST 请求到重定向路径 (测试方法改变)...")
    response = client.post("https://example.com/post-redirect", follow_redirects=True)
    print(f"    响应状态码: {response.status_code}")
    print(f"    响应URL: {response.url}")
    print(f"    response.history 长度: {len(response.history)}")
    
    print("\n3.2 检查 history 中的每一跳...")
    for i, resp in enumerate(response.history):
        print(f"    [{i}] {resp.request.method} {resp.url} -> {resp.status_code}")
    
    print("\n3.3 获取 redirect_summary...")
    summary = response.redirect_summary
    
    print(f"    summary.has_redirects: {summary.has_redirects}")
    print(f"    summary.redirect_count: {summary.redirect_count}")
    
    print(f"\n3.4 遍历 summary.hops...")
    for i, hop in enumerate(summary.hops):
        print(f"    [{i}] RedirectHop:")
        print(f"        method: {hop.method}")
        print(f"        url: {hop.url}")
        print(f"        status_code: {hop.status_code}")
        print(f"        to_dict(): {hop.to_dict()}")
    
    print(f"\n3.5 最终落点信息...")
    print(f"    final_url: {summary.final_url}")
    print(f"    final_status_code: {summary.final_status_code}")
    
    assert summary.has_redirects is True
    assert summary.redirect_count == 1
    assert len(summary.hops) == 1
    assert summary.hops[0].method == "POST"
    assert summary.hops[0].url == "https://example.com/post-redirect"
    assert summary.hops[0].status_code == 303
    assert summary.final_url == "https://example.com/final"
    assert summary.final_status_code == 200
    
    print("\n3.6 验证完整 to_dict() 输出...")
    summary_dict = summary.to_dict()
    print(f"    to_dict() 结果:")
    print(json.dumps(summary_dict, indent=4, ensure_ascii=False))
    
    assert summary_dict["has_redirects"] is True
    assert summary_dict["redirect_count"] == 1
    assert len(summary_dict["hops"]) == 1
    assert summary_dict["hops"][0]["method"] == "POST"
    assert summary_dict["hops"][0]["url"] == "https://example.com/post-redirect"
    assert summary_dict["hops"][0]["status_code"] == 303
    
    print("\n" + "-" * 80)
    print("✅ 测试3 通过: 单次重定向场景正常工作")
    return True


def test_sync_client_multiple_redirects():
    """
    测试4: 同步客户端 - 多次重定向链路。
    """
    print_header("测试4: 同步客户端 - 多次重定向链路 (301 -> 302 -> 303 -> 200)")
    
    client = httpx.Client(transport=httpx.MockTransport(mock_redirect_handler))
    
    print("\n4.1 发送请求到多重重定向起点...")
    response = client.get("https://example.com/start", follow_redirects=True)
    print(f"    响应状态码: {response.status_code}")
    print(f"    响应URL: {response.url}")
    print(f"    response.history 长度: {len(response.history)}")
    
    print("\n4.2 检查 history 中的完整链路...")
    for i, resp in enumerate(response.history):
        print(f"    [{i}] {resp.request.method} {resp.url} -> {resp.status_code}")
    
    print("\n4.3 获取 redirect_summary...")
    summary = response.redirect_summary
    
    print(f"    summary.has_redirects: {summary.has_redirects}")
    print(f"    summary.redirect_count: {summary.redirect_count}")
    
    print(f"\n4.4 遍历 summary.hops (完整重定向链路)...")
    for i, hop in enumerate(summary.hops):
        print(f"    [{i}] {hop.method} {hop.url} -> {hop.status_code}")
    
    print(f"\n4.5 最终落点...")
    print(f"    final_url: {summary.final_url}")
    print(f"    final_status_code: {summary.final_status_code}")
    
    assert summary.has_redirects is True
    assert summary.redirect_count == 3
    assert len(summary.hops) == 3
    
    assert summary.hops[0].method == "GET"
    assert summary.hops[0].url == "https://example.com/start"
    assert summary.hops[0].status_code == 301
    
    assert summary.hops[1].method == "GET"
    assert summary.hops[1].url == "https://example.com/step1"
    assert summary.hops[1].status_code == 302
    
    assert summary.hops[2].method == "GET"
    assert summary.hops[2].url == "https://example.com/step2"
    assert summary.hops[2].status_code == 303
    
    assert summary.final_url == "https://example.com/final"
    assert summary.final_status_code == 200
    
    print("\n4.6 验证完整 to_dict() 输出 (机器可读格式)...")
    summary_dict = summary.to_dict()
    print(f"    to_dict() 结果:")
    print(json.dumps(summary_dict, indent=4, ensure_ascii=False))
    
    print("\n" + "-" * 80)
    print("✅ 测试4 通过: 多次重定向链路正常工作")
    return True


async def test_async_client():
    """
    测试5: 异步客户端 - 重定向摘要。
    """
    print_header("测试5: 异步客户端 - 重定向摘要")
    
    async with httpx.AsyncClient(transport=httpx.MockTransport(mock_redirect_handler)) as client:
        print("\n5.1 发送异步请求到多重重定向起点...")
        response = await client.get("https://example.com/start", follow_redirects=True)
        print(f"    响应状态码: {response.status_code}")
        print(f"    响应URL: {response.url}")
        print(f"    response.history 长度: {len(response.history)}")
        
        print("\n5.2 获取 redirect_summary (异步客户端)...")
        summary = response.redirect_summary
        
        print(f"    summary.has_redirects: {summary.has_redirects}")
        print(f"    summary.redirect_count: {summary.redirect_count}")
        
        print(f"\n5.3 遍历 summary.hops...")
        for i, hop in enumerate(summary.hops):
            print(f"    [{i}] {hop.method} {hop.url} -> {hop.status_code}")
        
        print(f"\n5.4 最终落点...")
        print(f"    final_url: {summary.final_url}")
        print(f"    final_status_code: {summary.final_status_code}")
        
        assert summary.has_redirects is True
        assert summary.redirect_count == 3
        assert len(summary.hops) == 3
        assert summary.final_url == "https://example.com/final"
        assert summary.final_status_code == 200
        
        print("\n5.5 验证 to_dict() 输出...")
        summary_dict = summary.to_dict()
        print(f"    to_dict() 结果:")
        print(json.dumps(summary_dict, indent=4, ensure_ascii=False))
        
        print("\n" + "-" * 80)
        print("✅ 测试5 通过: 异步客户端重定向摘要正常工作")
        return True


def test_documentation_examples():
    """
    测试6: 文档示例验证。
    """
    print_header("测试6: 文档示例验证")
    
    client = httpx.Client(transport=httpx.MockTransport(mock_redirect_handler))
    
    print("\n6.1 验证文档中的基本使用示例...")
    print("    示例代码:")
    print("    >>> r = httpx.get('http://github.com/', follow_redirects=True)")
    print("    >>> summary = r.redirect_summary")
    print("    >>> summary.has_redirects")
    
    response = client.get("https://example.com/start", follow_redirects=True)
    summary = response.redirect_summary
    
    print(f"\n    实际执行结果:")
    print(f"    summary.has_redirects = {summary.has_redirects}")
    print(f"    summary.redirect_count = {summary.redirect_count}")
    print(f"    summary.final_url = {summary.final_url}")
    print(f"    summary.final_status_code = {summary.final_status_code}")
    
    print("\n6.2 验证文档中的遍历示例...")
    print("    示例代码:")
    print("    >>> for hop in summary.hops:")
    print("    ...     print(f\"{hop.method} {hop.url} -> {hop.status_code}\")")
    
    print("\n    实际执行结果:")
    for hop in summary.hops:
        print(f"        {hop.method} {hop.url} -> {hop.status_code}")
    
    print("\n6.3 验证文档中的 to_dict() 示例...")
    print("    示例代码:")
    print("    >>> summary.to_dict()")
    
    print("\n    实际执行结果:")
    summary_dict = summary.to_dict()
    print(json.dumps(summary_dict, indent=4, ensure_ascii=False))
    
    print("\n" + "-" * 80)
    print("✅ 测试6 通过: 文档示例验证完成")
    return True


def test_redirect_hop_direct_usage():
    """
    测试7: RedirectHop 和 RedirectSummary 直接使用。
    """
    print_header("测试7: RedirectHop 和 RedirectSummary 直接使用")
    
    print("\n7.1 直接创建 RedirectHop 实例...")
    hop1 = httpx.RedirectHop(
        method="GET",
        url=httpx.URL("https://example.com/redirect1"),
        status_code=301
    )
    hop2 = httpx.RedirectHop(
        method="GET",
        url=httpx.URL("https://example.com/redirect2"),
        status_code=302
    )
    
    print(f"    hop1: {hop1}")
    print(f"    hop2: {hop2}")
    
    print("\n7.2 验证 RedirectHop.to_dict()...")
    print(f"    hop1.to_dict(): {json.dumps(hop1.to_dict(), indent=4)}")
    print(f"    hop2.to_dict(): {json.dumps(hop2.to_dict(), indent=4)}")
    
    print("\n7.3 直接创建 RedirectSummary 实例...")
    summary = httpx.RedirectSummary(
        hops=[hop1, hop2],
        final_url=httpx.URL("https://example.com/final"),
        final_status_code=200
    )
    
    print(f"    summary.redirect_count: {summary.redirect_count}")
    print(f"    summary.has_redirects: {summary.has_redirects}")
    print(f"    summary.final_url: {summary.final_url}")
    print(f"    summary.final_status_code: {summary.final_status_code}")
    
    print("\n7.4 验证 RedirectSummary.to_dict()...")
    summary_dict = summary.to_dict()
    print(json.dumps(summary_dict, indent=4, ensure_ascii=False))
    
    print("\n7.5 验证空重定向场景...")
    empty_summary = httpx.RedirectSummary(
        hops=[],
        final_url=httpx.URL("https://example.com/no-redirect"),
        final_status_code=200
    )
    print(f"    empty_summary.redirect_count: {empty_summary.redirect_count}")
    print(f"    empty_summary.has_redirects: {empty_summary.has_redirects}")
    print(f"    empty_summary.to_dict(): {json.dumps(empty_summary.to_dict(), indent=4)}")
    
    assert empty_summary.has_redirects is False
    assert empty_summary.redirect_count == 0
    
    print("\n" + "-" * 80)
    print("✅ 测试7 通过: RedirectHop 和 RedirectSummary 直接使用正常")
    return True


async def main():
    """
    运行所有验证测试。
    """
    print("#" * 80)
    print("# HTTPX 重定向摘要功能综合验证")
    print("#" * 80)
    
    all_passed = True
    tests = [
        ("顶层导出验证", test_top_level_exports),
        ("同步客户端 - 无重定向", test_sync_client_no_redirect),
        ("同步客户端 - 单次重定向", test_sync_client_single_redirect),
        ("同步客户端 - 多次重定向", test_sync_client_multiple_redirects),
        ("文档示例验证", test_documentation_examples),
        ("RedirectHop/RedirectSummary 直接使用", test_redirect_hop_direct_usage),
    ]
    
    for test_name, test_func in tests:
        try:
            if not test_func():
                all_passed = False
        except Exception as e:
            print(f"\n❌ 测试失败: {test_name}")
            print(f"   错误: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    try:
        if not await test_async_client():
            all_passed = False
    except Exception as e:
        print(f"\n❌ 测试失败: 异步客户端")
        print(f"   错误: {e}")
        import traceback
        traceback.print_exc()
        all_passed = False
    
    print("\n" + "#" * 80)
    if all_passed:
        print("# ✅ 所有验证测试通过!")
    else:
        print("# ❌ 部分测试失败!")
    print("#" * 80)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
