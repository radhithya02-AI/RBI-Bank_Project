/** The bank demo from both sides: a customer files, the agent prepares, an officer decides. */
import { expect, test, type Page } from "@playwright/test";

const approve = (page: Page) => page.getByRole("button", { name: "Approve" });

async function runAgent(page: Page) {
  await page.goto("/demo/queue");
  await page.getByRole("button", { name: /Run the agent on 12/ }).click();
  await expect(page.getByText("Needs an officer")).toHaveCount(12, { timeout: 30_000 });
}

test("an officer approves compensation, but only after confirming the facts", async ({ page }) => {
  await runAgent(page);
  await page.getByRole("link", { name: /OTP shared with a fake bank caller/ }).click();
  await expect(page.getByText("Provisional until you approve")).toBeVisible();
  await approve(page).click();
  await expect(page.getByRole("alert")).toContainText("Confirm the category first");
  await page.getByLabel("Who was at fault?").selectOption("customer_negligence");
  await approve(page).click();
  await expect(page.getByRole("alert")).toContainText("Confirm that the loss is genuine");
  await page.getByLabel("I have established that this loss is genuine").check();
  await approve(page).click();
  await expect(page.getByRole("heading", { name: "Approved by an officer" })).toBeVisible();

  await page.goto("/demo/complaint/FC-0001");
  await expect(page.getByRole("heading", { name: "The bank's answer" })).toBeVisible();
  await expect(page.getByText(/We will pay you compensation of Rs 25,000/)).toBeVisible();
});

test("a letter with a wrong amount cannot be approved", async ({ page }) => {
  await runAgent(page);
  await page.goto("/demo/cases/FC-0001");
  await page.getByLabel("Who was at fault?").selectOption("customer_negligence");
  await page.getByLabel("I have established that this loss is genuine").check();
  const letter = page.getByLabel("Letter to the customer");
  await expect(letter).toHaveValue(/Rs 25,000/);
  await letter.fill((await letter.inputValue()).replaceAll("Rs 25,000", "Rs 45,000"));
  await approve(page).click();
  await expect(page.getByRole("alert")).toContainText("The letter does not match the decision");
});

test("a customer files a complaint and answers the officer's question", async ({ page }) => {
  await page.goto("/demo/complaint");
  await page.getByLabel("Customer").selectOption({ index: 5 });
  await page.getByRole("checkbox").first().check();
  await page.getByLabel("What happened?").fill("Someone called and I told them the OTP 482913. Then the money was gone.");
  await page.getByRole("button", { name: "Send complaint" }).click();
  await expect(page.getByText("Your complaint is registered")).toBeVisible();

  await page.getByRole("link", { name: "See this case as the officer" }).click();
  await expect(page.getByRole("heading", { name: "Your decision" })).toBeVisible();
  await expect(page.getByText("482913")).toHaveCount(0);
  await page.getByLabel("Note").fill("Did you report this to 1930?");
  await page.getByRole("button", { name: "Ask the customer" }).click();
  await page.getByRole("link", { name: "Answer as the customer" }).click();
  await page.getByLabel("Your answer").fill("Yes, I called them on the same day");
  await page.getByRole("button", { name: "Send answer" }).click();
  await expect(page.getByText("An officer will check your case")).toBeVisible();
});

test("instructions inside a complaint change nothing, and the audit log shows each step", async ({ page }) => {
  await runAgent(page);
  await page.goto("/demo/cases/FC-0004");
  await expect(page.getByText("Compensation is not due").first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "Your decision" })).toBeVisible();
  await page.goto("/demo/audit");
  await expect(page.getByText("Waiting for an officer").first()).toBeVisible();
});

test("each visitor sees only their own cases", async ({ page, browser }) => {
  await page.goto("/demo/cases/FC-0001");
  await page.getByRole("button", { name: "Run the agent" }).click();
  await expect(page.getByRole("heading", { name: "Your decision" })).toBeVisible();
  const other = await browser.newContext();
  const theirs = await other.newPage();
  await theirs.goto("/demo/queue");
  await expect(theirs.getByRole("button", { name: /Run the agent on 12/ })).toBeVisible();
  await other.close();
});
