/** The public checker, as a person who lost money would use it. */
import { expect, test } from "@playwright/test";

test("the example gives Rs 25,000 with every step and paragraph", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Fill in the example" }).click();
  await page.getByRole("button", { name: "Check my case" }).click();
  await expect(page.getByText("Your estimate")).toBeVisible();
  await expect(page.getByText("You may be owed compensation")).toBeVisible();
  const total = page.getByRole("row", { name: /^Compensation/ });
  await expect(total).toContainText("25,000");
  await expect(total.getByRole("link")).toHaveAttribute("href", /rbi\.org\.in/);
  await expect(page.getByText("The bank has established the loss as genuine")).toBeVisible();
  await expect(page.getByText("Assumed", { exact: true })).toBeVisible();
  await expect(page.getByText("20 Mar 2027")).toBeVisible();
});

test("a late report explains which condition failed", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("I was tricked").check();
  await page.getByLabel("Amount lost, in rupees").fill("40000");
  await page.getByLabel("Date of the fraud").fill("2027-02-01");
  await page.getByLabel("Told the bank").fill("2027-02-07");
  await page.getByLabel("Reported to 1930").fill("2027-02-03");
  await page.getByRole("button", { name: "Check my case" }).click();
  await expect(page.getByText("Compensation is unlikely")).toBeVisible();
  await expect(page.getByText("Not met", { exact: true })).toHaveCount(1);
  await expect(page.getByText("Reported to the bank on day 6")).toBeVisible();
});

test("impossible amounts get a plain message", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Fill in the example" }).click();
  await page.getByLabel("Amount already returned to you").fill("90000");
  await page.getByRole("button", { name: "Check my case" }).click();
  await expect(page.getByRole("alert")).toContainText("cannot be more than the amount lost");
});

test("the form works with the keyboard alone", async ({ page, isMobile }) => {
  test.skip(isMobile, "phones have no Tab key");
  await page.goto("/");
  await page.getByLabel("I was tricked").focus();
  await page.keyboard.press("Space");
  await page.keyboard.press("Tab");
  await page.keyboard.type("10000");
  await expect(page.getByLabel("Amount lost, in rupees")).toHaveValue("10000");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Date of the fraud")).toBeFocused();
  await page.keyboard.type("02012027");
  await page.getByLabel("Told the bank").focus();
  await page.keyboard.type("02022027");
  await page.getByLabel("Reported to 1930").focus();
  await page.keyboard.type("02022027");
  await page.getByRole("button", { name: "Check my case" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("row", { name: /^Compensation/ })).toContainText("8,500");
});
