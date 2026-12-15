from threading import Thread, Event
from socket import socket
import time
import flet as ft
from flet_web.fastapi import app
import uvicorn
from playwright.sync_api import sync_playwright

connected = Event()
async def main(page):
    page.add(ft.Text("Conda Forge Flet Web"))
    connected.set()
sock = socket()
sock.bind(("127.0.0.1", 0))
port = sock.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app(main, no_cdn=True), log_level="warning"))
thread = Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
thread.start()
try:
    for _ in range(100):
        if server.started:
            break
        time.sleep(.05)
    assert server.started
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(service_workers="block")
        page = context.new_page()
        external = []
        errors = []
        def route_handler(route):
            if route.request.url.startswith(f"http://127.0.0.1:{port}/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()
        page.route("**/*", route_handler)
        page.on("pageerror", lambda ex: errors.append(str(ex)))
        page.goto(f"http://127.0.0.1:{port}/", wait_until="load", timeout=30000)
        page.wait_for_function("!document.getElementById('loading')", timeout=60000)
        assert connected.wait(5), "Flutter frontend did not register with Python server"
        page.wait_for_timeout(1000)
        page.screenshot(path="browser-test.png")
        print("browser frontend rendered and registered; blocked external requests:", external)
        print("browser errors:",errors)
        assert not errors, errors
        browser.close()
finally:
    server.should_exit=True
    thread.join(timeout=10)
