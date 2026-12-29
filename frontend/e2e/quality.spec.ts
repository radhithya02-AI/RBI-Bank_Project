/** Every page: no accessibility faults that axe can find, no sideways scrolling, no console errors. */
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const PAGES = ["/", "/demo/complaint", "/demo/queue", "/demo/cases/FC-0001", "/demo/complaint/FC-0001", "/demo/audit", "/about"];

for (const path of PAGES) {
  test(`${path} is clean`, async ({ page }) => {
    const problems: string[] = [];
    page.on("console", (m) => m.type() === "error" && problems.push(m.text()));
    page.on("pageerror", (e) => problems.push(e.message));

    if (path === "/demo/cases/FC-0001") {
      await page.goto(path);
      await page.getByRole("button", { name: "Run the agent" }).click();
      await expect(page.getByRole("heading", { name: "Your decision" })).toBeVisible();
    } else {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await page.waitForLoadState("networkidle");
    }
    const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(sideways).toBeLessThanOrEqual(0);
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
    expect(problems).toEqual([]);
  });
}
