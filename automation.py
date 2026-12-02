import asyncio
import json
import os
import random
import re
import threading
import time
from playwright.async_api import async_playwright

DM_SELECTORS = [
    'div[aria-label="Message"][contenteditable="true"]',
    'div[aria-placeholder*="Message" i][contenteditable="true"]',
    'div[role="textbox"][contenteditable="true"][data-lexical-editor="true"]',
    'div[contenteditable="true"][role="textbox"]',
    '[contenteditable="true"][role="textbox"]',
    'textarea[placeholder*="Message" i]',
]

SEND_BTN_SELECTORS = [
    'div[role="button"]:has-text("Send")',
    'button:has-text("Send")',
    '[aria-label="Send"]',
]

INFO_BTN_SELECTORS = [
    '[aria-label="Conversation information"]',
    'svg[aria-label="Conversation information"]',
    '[aria-label="Thread details"]',
    '[aria-label="View thread details"]',
    '[aria-label="Details"]',
    '[aria-label="Options"]',
    'header [role="button"]',
    'header button',
]

CHANGE_NAME_BTN_SELECTORS = [
    '[role="button"]:has-text("Change group name")',
    'button:has-text("Change group name")',
    'text="Change group name"',
    '[role="button"]:has-text("Change name")',
    'button:has-text("Change name")',
    'text="Change name"',
    'text="Edit name"',
]

NAME_INPUT_SELECTORS = [
    'div[role="dialog"] input[name="name"]',
    'div[role="dialog"] input[aria-label*="name" i]',
    'div[role="dialog"] input[placeholder*="name" i]',
    'div[role="dialog"] input[type="text"]',
    'div[role="dialog"] input',
    'input[name="name"]',
    'input[placeholder*="name" i]',
    'input[maxlength]',
]

SAVE_NAME_SELECTORS = [
    'div[role="dialog"] button:has-text("Save")',
    'div[role="dialog"] [role="button"]:has-text("Save")',
    'button:has-text("Save")',
    '[role="button"]:has-text("Save")',
    'div[role="dialog"] button:has-text("Done")',
    'button:has-text("Done")',
]

POPUP_DISMISS_SELECTORS = [
    'button:has-text("Not Now")',
    'button:has-text("Not now")',
    '[role="dialog"] button:has-text("Not Now")',
    'button:has-text("Decline optional cookies")',
    'button:has-text("Allow all cookies")',
    'div[role="dialog"] [aria-label="Close"]',
]

EMOJI_POOL = ["😆", "😂", "🤣", "🤩", "🥳", "🤪", "😡", "🥶", "🥸"]
HEART_POOL = ["💗", "❤️", "🩷", "💖", "💕", "💞", "💓", "💘", "💝", "❣️", "😍", "🥰"]

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def resolve_template(template, target=None):
    """Expand dynamic placeholders ({emoji}, {heart}, {random}, {target}) in a template."""
    result = template
    result = re.sub(r"\{emoji\}", lambda m: random.choice(EMOJI_POOL), result)
    result = re.sub(r"\{heart\}", lambda m: random.choice(HEART_POOL), result)
    result = re.sub(r"\{random\}", lambda m: str(random.randint(1, 9999)), result)
    if target:
        result = result.replace("{target}", target)
    return result


def _merge_selectors(custom_selector, defaults):
    """Prepend an optional custom CSS selector before default fallback selectors."""
    if custom_selector and custom_selector.strip():
        return [custom_selector.strip()] + [s for s in defaults if s != custom_selector.strip()]
    return list(defaults)


class IGAutomation:
    """Manages local Playwright-based Instagram DM attack and group name changer loops."""

    def __init__(self, log_func, state_path, session_name):
        self.log_func = log_func
        self.state_path = state_path
        self.session_name = session_name
        self.loop = None
        self._loop_lock = threading.Lock()
        self.attack_running = False
        self.namechange_running = False
        self.sent_count = 0
        self.name_count = 0
        self.logs = []

    def _log(self, msg):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.logs.append(line)
        if len(self.logs) > 100:
            self.logs = self.logs[-100:]
        self.log_func(self.session_name, line)

    def _ensure_loop(self):
        with self._loop_lock:
            if self.loop is None or not self.loop.is_running():
                self.loop = asyncio.new_event_loop()
                threading.Thread(
                    target=lambda: (asyncio.set_event_loop(self.loop), self.loop.run_forever()),
                    daemon=True,
                ).start()

    def _submit(self, coro):
        self._ensure_loop()
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def has_session(self):
        return os.path.exists(self.state_path)

    def save_sessionid(self, sessionid):
        sessionid = sessionid.strip()
        if not sessionid:
            return False, "Session ID खाली है!"
        if len(sessionid) < 20:
            return False, "Session ID बहुत छोटी है।"
        if " " in sessionid:
            return False, "Session ID में स्पेस नहीं होना चाहिए!"

        state = {
            "cookies": [
                {
                    "name": "sessionid",
                    "value": sessionid,
                    "domain": ".instagram.com",
                    "path": "/",
                    "expires": int(time.time()) + 31536000,
                    "httpOnly": True,
                    "secure": True,
                    "sameSite": "None",
                }
            ],
            "origins": [],
        }
        try:
            with open(self.state_path, "w") as f:
                json.dump(state, f)
            return True, "Saved"
        except Exception as e:
            return False, str(e)

    async def _launch_context(self, playwright):
        """Launch local Chromium with stealth settings and load saved IG cookies."""
        headless = os.environ.get("IG_HEADLESS", "true").lower() != "false"
        browser = await playwright.chromium.launch(
            headless=headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
                "--disable-gpu",
            ],
        )
        context = await browser.new_context(
            user_agent=DEFAULT_USER_AGENT,
            viewport={"width": 1280, "height": 800},
            locale="en-US",
        )
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )
        if os.path.exists(self.state_path):
            with open(self.state_path, "r") as f:
                state = json.load(f)
            if state.get("cookies"):
                await context.add_cookies(state["cookies"])
        page = context.pages[0] if context.pages else await context.new_page()
        return browser, context, page

    async def _dismiss_popups(self, page):
        """Dismiss Instagram notification, cookie, or info overlays that intercept clicks."""
        for sel in POPUP_DISMISS_SELECTORS:
            try:
                loc = page.locator(sel).first
                if await loc.is_visible():
                    await loc.click(timeout=1500)
                    await asyncio.sleep(0.3)
            except Exception:
                pass

    async def _find_visible(self, page, selectors):
        """Return the first visible locator matching any selector, or None."""
        for sel in selectors:
            try:
                loc = page.locator(sel).first
                if await loc.is_visible():
                    return loc, sel
            except Exception:
                pass
        return None, None

    async def _wait_for_any(self, page, selectors, timeout_sec=30):
        """Poll until any selector becomes visible within timeout_sec."""
        deadline = time.time() + timeout_sec
        while time.time() < deadline:
            await self._dismiss_popups(page)
            loc, sel = await self._find_visible(page, selectors)
            if loc is not None:
                return loc, sel
            if "/accounts/login" in page.url or "/challenge" in page.url:
                raise RuntimeError("Instagram Session ID expired or login/challenge required!")
            await asyncio.sleep(0.5)
        raise TimeoutError(f"Timed out waiting for selectors: {selectors[0]}")

    async def _open_chat_page(self, page, url, wait_selectors):
        """Load Instagram cookies on root domain then open the target DM thread."""
        await page.goto("https://www.instagram.com/", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(1.0)
        await self._dismiss_popups(page)
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        return await self._wait_for_any(page, wait_selectors, timeout_sec=35)

    async def _send_dm_message(self, page, msg, dm_selectors):
        """Focus the DM textbox safely and send a single or multiline message."""
        box, _ = await self._find_visible(page, dm_selectors)
        if box is None:
            await self._dismiss_popups(page)
            box, _ = await self._wait_for_any(page, dm_selectors, timeout_sec=10)

        try:
            await box.click(timeout=3000)
        except Exception:
            await self._dismiss_popups(page)
            try:
                await box.click(force=True, timeout=2000)
            except Exception:
                await box.evaluate("el => el.focus()")

        lines = msg.split("\n")
        for idx, line in enumerate(lines):
            if line:
                await page.keyboard.insert_text(line)
            if idx < len(lines) - 1:
                await page.keyboard.press("Shift+Enter")

        await page.keyboard.press("Enter")

        # Fallback to clicking the Send button if the editor did not clear on Enter
        try:
            remaining = (await box.inner_text()).strip()
            if remaining:
                send_btn, _ = await self._find_visible(page, SEND_BTN_SELECTORS)
                if send_btn is not None:
                    await send_btn.click(timeout=2000)
        except Exception:
            pass

    async def _change_group_name(self, page, new_name, info_selectors, input_selectors):
        """Open thread details if needed and update the Instagram group name."""
        await self._dismiss_popups(page)

        change_btn, _ = await self._find_visible(page, CHANGE_NAME_BTN_SELECTORS)
        if change_btn is None:
            info_btn, _ = await self._find_visible(page, info_selectors)
            if info_btn is None:
                return False, "Thread details / info button not found"
            await info_btn.click(force=True, timeout=4000)
            await asyncio.sleep(1.0)
            change_btn, _ = await self._find_visible(page, CHANGE_NAME_BTN_SELECTORS)

        if change_btn is None:
            return False, "'Change group name' button not found (ensure this is a group chat)"

        await change_btn.click(force=True, timeout=4000)
        await asyncio.sleep(0.8)

        name_input, _ = await self._find_visible(page, input_selectors)
        if name_input is None:
            return False, "Group name input box not found"

        await name_input.click(force=True, timeout=3000)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await name_input.fill(new_name)
        await asyncio.sleep(0.4)

        save_btn, _ = await self._find_visible(page, SAVE_NAME_SELECTORS)
        if save_btn is not None:
            try:
                if await save_btn.is_disabled():
                    await page.keyboard.press("Escape")
                    return False, "Save disabled (new name matches current name)"
            except Exception:
                pass
            await save_btn.click(force=True, timeout=4000)
            await asyncio.sleep(0.6)
            return True, "Changed"

        await page.keyboard.press("Enter")
        await asyncio.sleep(0.6)
        return True, "Changed (Enter)"

    async def _attack_loop(self, url, template, target, delay, custom_dm_selector=None):
        dm_selectors = _merge_selectors(custom_dm_selector, DM_SELECTORS)
        while self.attack_running:
            browser = None
            try:
                async with async_playwright() as p:
                    browser, _context, page = await self._launch_context(p)
                    self._log("🌐 Local browser started")
                    _, matched_sel = await self._open_chat_page(page, url, dm_selectors)
                    self._log(f"✅ Attack ready ({delay}s delay) | Selector: {matched_sel}")

                    while self.attack_running:
                        msg = resolve_template(template, target)
                        try:
                            await self._send_dm_message(page, msg, dm_selectors)
                            self.sent_count += 1
                            self._log(f"📤 #{self.sent_count}: Sent")
                        except Exception as e:
                            self._log(f"❌ Send error: {e}")
                            await self._dismiss_popups(page)
                            if "/accounts/login" in page.url or "/challenge" in page.url:
                                raise RuntimeError("Session expired — please update Session ID")
                            await asyncio.sleep(1.5)
                        await asyncio.sleep(max(0.05, delay + random.uniform(-0.03, 0.05)))
            except Exception as e:
                self._log(f"❌ Error: {e}")
                if self.attack_running:
                    await asyncio.sleep(4)
            finally:
                if browser is not None:
                    try:
                        await browser.close()
                    except Exception:
                        pass

    def start_attack(self, url, template, target, delay=0.5, custom_dm_selector=None):
        if self.attack_running:
            return False, "Attack already running!"
        self.attack_running = True
        self._submit(self._attack_loop(url, template, target, delay, custom_dm_selector))
        return True, "Attack Started!"

    async def _name_loop(self, url, template, target, interval, custom_info_selector=None, custom_input_selector=None):
        dm_selectors = DM_SELECTORS
        info_selectors = _merge_selectors(custom_info_selector, INFO_BTN_SELECTORS)
        input_selectors = _merge_selectors(custom_input_selector, NAME_INPUT_SELECTORS)

        while self.namechange_running:
            browser = None
            try:
                async with async_playwright() as p:
                    browser, _context, page = await self._launch_context(p)
                    self._log("🌐 NameChanger browser started")
                    await self._open_chat_page(page, url, dm_selectors)
                    self._log(f"✅ NameChanger ready | every {interval}s")

                    while self.namechange_running:
                        new_name = resolve_template(template, target)[:75]
                        try:
                            ok, reason = await self._change_group_name(
                                page, new_name, info_selectors, input_selectors
                            )
                            if ok:
                                self.name_count += 1
                                self._log(f"✏️ #{self.name_count}: {new_name}")
                            else:
                                self._log(f"⚠️ Name skip: {reason}")
                                try:
                                    await page.keyboard.press("Escape")
                                except Exception:
                                    pass
                        except Exception as e:
                            self._log(f"❌ Name err: {e}")

                        wait_ticks = max(1, int(round(interval)))
                        for _ in range(wait_ticks):
                            if not self.namechange_running:
                                break
                            await asyncio.sleep(1)
            except Exception as e:
                self._log(f"❌ Error: {e}")
                if self.namechange_running:
                    await asyncio.sleep(4)
            finally:
                if browser is not None:
                    try:
                        await browser.close()
                    except Exception:
                        pass

    def start_namechange(
        self,
        url,
        template,
        target,
        interval=15,
        custom_info_selector=None,
        custom_input_selector=None,
    ):
        if self.namechange_running:
            return False, "Name Changer already running!"
        self.namechange_running = True
        self._submit(
            self._name_loop(
                url,
                template,
                target,
                interval,
                custom_info_selector,
                custom_input_selector,
            )
        )
        return True, "Name Changer Started!"

    def stop_attack(self):
        self.attack_running = False

    def stop_namechange(self):
        self.namechange_running = False

    def stop_all(self):
        self.attack_running = False
        self.namechange_running = False
