from playwright.async_api import async_playwright, Page


class PlannerConnector:
    def __init__(self, page: Page):
        self.page = page
        print("Init da Class PlannerConnector ")

    async def login(self):
        print("Login ")
        await self.page.goto("https://planner.cloud.microsoft")
        await self.page.wait_for_load_state("domcontentloaded")

    async def get_cards(self):
        print("get cards ")
        cards_data = []
        await self.page.get_by_role("tab", name="Tarefas Privadas").click()
        await self.page.get_by_role("tab", name="Grade").click()
        await self.page.wait_for_selector("[role='grid']", timeout=60000)
        await self.page.wait_for_selector("[role='gridcell']", timeout=60000)
        cards = self.page.locator("[role='row']")

        count = await cards.count()
        print(f"🔎 Encontrados {count} cells")
        for i in range(count):
            text = await cards.nth(i).inner_text()
            cards_data.append(text)
        return cards_data


class PlannerService:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self._initialized = False

    async def _init(self):
        if self._initialized:
            return
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            channel="msedge",
            headless=False
        )
        self.context = await self.browser.new_context(
            storage_state="planner.json"
        )
        self._initialized = True

    async def run(self):
        await self._init()
        page = await self.context.new_page()
        connector = PlannerConnector(page)
        await connector.login()
        result = await connector.get_cards()
        await page.close()
        return result

    async def close(self):
        if self.browser:
            await self.context.close()
            await self.browser.close()
            await self.playwright.stop()