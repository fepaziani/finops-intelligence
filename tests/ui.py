"""Run against an exported file or pass the URL of the local server."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as pl:
    b = pl.chromium.launch(
        executable_path=os.environ.get("CHROME"), args=["--no-sandbox"]
    )
    page = b.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    for width in (1420, 390):
        page.set_viewport_size({"width": width, "height": 950})
        page.goto(
            sys.argv[1]
            if len(sys.argv) > 1
            else Path("out/FinOps-Intelligence.html").resolve().as_uri()
        )
        page.wait_for_selector(".kpis", timeout=6000)
        page.screenshot(path=f"/tmp/fdash{width}.png")
        assert "103.121,71" in page.inner_text("#view")
        page.select_option("#provider", "AWS")
        assert "31.144,93" in page.inner_text("#view")
        page.select_option("#service", "Amazon Elastic Compute Cloud")
        page.click("#reset")
        for i in range(6):
            page.locator("nav button").nth(i).click()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                i,
                width,
            )
            if i == 1:
                page.locator("#rate").press("End")
                assert "77.476,33" in page.inner_text("#saving")
            if i == 2:
                page.select_option("#rule", "exposure")
                page.locator("[data-id]").first.click()
                page.fill("#actor", "Teste local")
                page.fill("#note", "Conferir em ambiente de teste")
                page.select_option("#choice", "investigar")
                page.click("#decision button")
                page.wait_for_selector("dialog", state="hidden", timeout=5000)
                page.reload()
                page.wait_for_selector(".kpis")
                page.locator("nav button").nth(2).click()
                page.select_option("#state", "investigar")
                assert page.locator("[data-id]").count() >= 1
            if i == 3:
                page.select_option("#severity", "Alta")
                assert "3.945,82" in page.inner_text("#anomalies")
            if i == 4:
                page.locator("#suggest button").first.click()
                page.wait_for_selector("article small", timeout=30000)
                assert "EC2" in page.inner_text(
                    "article"
                ) or "Elastic Compute Cloud" in page.inner_text("article"), (
                    page.inner_text("article")
                )
            if i == 5:
                with page.expect_download() as dl:
                    page.click("#csv")
                assert dl.value.path().stat().st_size > 1000
        print("Passed", width)
    assert not errors, errors
    b.close()
