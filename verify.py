#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自检 + 演示: 解密样例 -> 取真实片单 -> 解析一个源的播放直链
运行: python verify.py
"""
import dsx_api as dsx

print("=" * 60)
print("[1] AES 密钥:  key = MD5(build_time+'^~!@#[-'+pk_id) =", dsx.aes_key().hex())

print("\n[2] 三段体离线解密样例 (samples/secret_parse_api_url_3seg.bin):")
raw = open("samples/secret_parse_api_url_3seg.bin", "rb").read()
txt, info = dsx.aes_decode_three_segment(raw)
print("    =>", txt, "|  ", info)

print("\n[3] 实时取片单 (需能连通任一节点):")
j = dsx.video_list("2", 1)
if j:
    print("    剧集 total=", j.get("total"), "第1条=", (j.get("data") or [{}])[0].get("vod_name"))
else:
    print("    节点当前不可达/被墙，换网络环境再试")

print("\n[4] 播放源解析演示 (庆余年第二季 vod_id=626773, 解析第1集):")
d = dsx.video_detail(626773)
if d:
    vup = d.get("data", {}).get("vod_info", {}).get("vod_url_with_player", [])
    print("    共 %d 个采集源:" % len(vup), [it.get("code") for it in vup])
    # 演示按已知可播的源(Ace 直出 mp4 / qsvip RSA / bytedance RSA)逐个尝试
    for code in ["Ace", "qsvip", "bytedance", "covip", "qq"]:
        item = next((x for x in vup if x.get("code") == code), None)
        if not item: continue
        try:
            r = dsx.resolve_stream(item)
        except Exception as e:
            r = {"error": str(e)}
        print(f"    - {code}: {r}")
else:
    print("    节点不可达")
