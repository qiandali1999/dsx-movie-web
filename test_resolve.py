#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试播放源解析 - 诊断哪些源能工作，哪些不能"""

import sys
import json
import dsx_api as dsx

# 疾风劲草的id
VOD_ID = "1215300"

def test_sources():
    """测试所有播放源"""
    print(f"=== 测试影片: 疾风劲草 (ID: {VOD_ID}) ===\n")

    # 获取详情
    detail = dsx.video_detail(VOD_ID)
    if not detail or detail.get("code") != 1:
        print("❌ 无法获取影片详情")
        return

    vod_info = detail["data"]["vod_info"]
    sources = vod_info["vod_url_with_player"]

    print(f"影片名称: {vod_info['vod_name']}")
    print(f"共 {len(sources)} 个播放源\n")
    print("=" * 80)

    # 测试每个播放源
    results = []
    for idx, player in enumerate(sources, 1):
        name = player["name"]
        code = player["code"]
        parse_api = player.get("parse_api", "")[:60]

        print(f"\n[{idx}/{len(sources)}] 测试播放源: {name} (code: {code})")
        print(f"  parse_api: {parse_api}")

        # 提取第一集的token
        url_field = player.get("url", "")
        if not url_field:
            print(f"  ❌ 失败: 缺少url字段")
            results.append({"name": name, "code": code, "status": "failed", "reason": "缺少url字段"})
            continue

        episodes = url_field.split("#")
        if not episodes:
            print(f"  ❌ 失败: url格式错误")
            results.append({"name": name, "code": code, "status": "failed", "reason": "url格式错误"})
            continue

        ep = episodes[0]
        token = ep.split("$", 1)[1] if "$" in ep else ep
        print(f"  token前缀: {token[:60]}...")

        # 调用解析
        try:
            result = dsx.resolve_stream(player, token)
            if result and result.get("url"):
                video_url = result["url"]
                video_type = result.get("type", "unknown")
                via = result.get("via", "unknown")
                print(f"  ✅ 成功")
                print(f"     URL: {video_url[:80]}...")
                print(f"     类型: {video_type}, 解析方式: {via}")
                results.append({
                    "name": name,
                    "code": code,
                    "status": "success",
                    "url": video_url[:100],
                    "type": video_type,
                    "via": via
                })
            else:
                print(f"  ❌ 失败: 解析返回空")
                results.append({"name": name, "code": code, "status": "failed", "reason": "解析返回空"})
        except Exception as e:
            print(f"  ❌ 失败: {str(e)}")
            results.append({"name": name, "code": code, "status": "failed", "reason": str(e)})

    # 总结
    print("\n" + "=" * 80)
    print("\n=== 测试总结 ===\n")

    success_count = sum(1 for r in results if r["status"] == "success")
    failed_count = len(results) - success_count

    print(f"总共: {len(results)} 个播放源")
    print(f"✅ 成功: {success_count} 个")
    print(f"❌ 失败: {failed_count} 个")

    if success_count > 0:
        print(f"\n可用的播放源:")
        for r in results:
            if r["status"] == "success":
                print(f"  • {r['name']} ({r['code']}) - {r['type']} via {r['via']}")

    if failed_count > 0:
        print(f"\n无法使用的播放源:")
        for r in results:
            if r["status"] == "failed":
                reason = r.get("reason", "未知错误")
                print(f"  • {r['name']} ({r['code']}) - {reason}")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    test_sources()
