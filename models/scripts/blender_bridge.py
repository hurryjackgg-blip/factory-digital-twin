# -*- coding: utf-8 -*-
"""blender-mcp 裸 TCP 桥（绕过 MCP 注册）。

用法:
    python blender_bridge.py ping
    python blender_bridge.py scene
    python blender_bridge.py code "<python>"
    python blender_bridge.py codefile path.py
"""
import json
import socket
import sys

HOST, PORT = "127.0.0.1", 9876


def send(obj, timeout=900.0):
    s = socket.create_connection((HOST, PORT), timeout=timeout)
    s.settimeout(timeout)
    s.sendall(json.dumps(obj, ensure_ascii=False).encode("utf-8"))
    buf = bytearray()
    while True:
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            break
        if not chunk:
            break
        buf.extend(chunk)
        try:
            json.loads(buf.decode("utf-8", "replace"))
            break
        except Exception:
            continue
    s.close()
    return buf.decode("utf-8", "replace")


def main():
    args = sys.argv[1:]
    if not args:
        print(send({"type": "get_scene_info"}))
        return
    cmd = args[0]
    if cmd == "ping":
        try:
            print(send({"type": "get_scene_info"}, timeout=10))
        except Exception as e:
            print("PING_FAIL", repr(e))
        return
    if cmd == "scene":
        print(send({"type": "get_scene_info"}))
        return
    if cmd == "code":
        code = args[1]
    elif cmd == "codefile":
        with open(args[1], "r", encoding="utf-8") as f:
            code = f.read()
    else:
        print("unknown cmd", cmd)
        return
    out = send({"type": "execute_code", "params": {"code": code}})
    try:
        j = json.loads(out)
        res = j.get("result", j)
        if isinstance(res, dict) and "result" in res:
            res = res["result"]
        print(res)
    except Exception:
        print(out)


if __name__ == "__main__":
    main()
