"""Isolated synthetic viewport screenshot regression; no external sites."""
import argparse
import hashlib
import json
import os
import socket
from pathlib import Path

VIEWS = [(1440, 900), (390, 844)]
FIXTURE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>html{background:#f4f0e6}body{margin:0;font:20px sans-serif;color:#202020}
main{max-width:1000px;margin:auto;padding:24px;box-sizing:border-box}
section{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
article{min-width:0;padding:16px;background:white;border:1px solid #888}
@media(max-width:600px){section{grid-template-columns:1fr}}
</style><main><h1>Visual fixture</h1><section><article>One</article>
<article>Two</article><article>Three</article></section></main></html>"""


def run(output):
    # sysfs can reflect the host namespace when its mount is inherited.
    # Socket ioctl enumerates interfaces in the actual process namespace.
    interfaces = {name for _, name in socket.if_nameindex()}
    host_namespace = os.environ.get("HOST_NET_NAMESPACE")
    current_namespace = os.readlink("/proc/self/ns/net")
    if (interfaces != {"lo"} or not host_namespace or current_namespace == host_namespace
            or os.geteuid() == 0):
        raise RuntimeError("Visual test requires a distinct unprivileged loopback-only namespace")
    print("Verified loopback-only isolated namespace and non-root UID", flush=True)
    from playwright.sync_api import sync_playwright
    output.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome",
                                    chromium_sandbox=True)
        try:
            for w, h in VIEWS:
                context = browser.new_context(viewport={"width": w, "height": h},
                    device_scale_factor=1, java_script_enabled=False,
                    accept_downloads=False, service_workers="block", reduced_motion="reduce")
                context.route("**/*", lambda route: route.abort())
                context.route_web_socket("**/*", lambda ws: ws.close())
                try:
                    page = context.new_page()
                    def snapshot(html):
                        page.set_content(html, wait_until="load", timeout=10000)
                        return page.screenshot(animations="disabled", timeout=10000)
                    first = snapshot(FIXTURE)
                    second = snapshot(FIXTURE)
                    changed = snapshot(FIXTURE.replace("#f4f0e6", "#111111"))
                    if first != second or first == changed:
                        raise AssertionError("Repeat/change screenshot detection failed")
                    page.set_content(FIXTURE)
                    normal = page.locator("main").bounding_box()
                    if normal["width"] > w:
                        raise AssertionError("Unexpected fixture overflow")
                    seen = []
                    page.on("requestfailed", lambda r: seen.append(r.url))
                    page.set_content(FIXTURE + '<img src="https://example.com/probe.png">',
                                     wait_until="load", timeout=10000)
                    if "https://example.com/probe.png" not in seen:
                        raise AssertionError("Blocked resource was not observed")
                    (output / f"fixture-{w}.png").write_bytes(first)
                    results.append({"viewport": [w, h], "sha256": hashlib.sha256(first).hexdigest(),
                                    "repeat_identical": True, "change_detected": True,
                                    "external_request_blocked": True})
                finally:
                    context.close()
        finally:
            browser.close()
    (output / "report.json").write_text(json.dumps({"scope": "synthetic-only", "results": results}, indent=2))
    print("Synthetic viewport screenshot acceptance:", len(results), "of", len(VIEWS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
