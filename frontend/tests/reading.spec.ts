import { test, expect } from "@playwright/test";
test("a bare mobile reading shows exactly what was saved and how to finish", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  await page.setViewportSize({ width: 390, height: 844 });
  // Keep the named work order empty for the review workflow. Use a fresh demo copy.
  const headers = { "X-Drishti": "1" };
  expect(
    (
      await page.request.post("/api/v1/login", {
        headers,
        data: { id: "worker" },
      })
    ).ok(),
  ).toBeTruthy();
  expect(
    (await page.request.post("/api/v1/tasks/WO-1024/start", { headers })).ok(),
  ).toBeTruthy();
  await page.goto("/");
  await page
    .getByRole("link", { name: "Workspace", includeHidden: true })
    .waitFor({ state: "attached" });
  await page.getByText("Try sample task").click();
  const input = page.getByLabel("Field observation");
  const next = page.locator(".next-step");
  await input.fill("4580");
  await input.press("Enter");
  await expect(next).toContainText("Reading 4580");
  await expect(next).toContainText("Save ho gaya");
  await expect(next).toContainText("Ab meter par likhi ID");
  await expect(next).toBeInViewport({ ratio: 1 });
  await page.screenshot({ path: "../.runtime/numeric.png" });
  await page.reload();
  await expect(next).toContainText("Reading 4580");
  await input.fill("WM1024");
  await page.getByRole("button", { name: "Send observation" }).click();
  await expect(next).toContainText("2 / 4");
  await expect(next).toContainText("clear photo");
  await expect(page.getByLabel("Photo", { exact: true })).toBeInViewport();
  await page.screenshot({ path: "../.runtime/numeric-id.png" });
  await page.getByText("Use sample evidence").click();
  await page.getByRole("button", { name: "Clear display" }).click();
  await expect(next).toContainText("4 / 4");
  await expect(next.getByText("Submit for review")).toBeEnabled();
  await page.screenshot({ path: "../.runtime/numeric-photo.png" });
  await expect(page.getByText("Consumption · 130 m³")).toBeVisible();
  expect(errors).toEqual([]);
});
test("unclear notes give the worker an edit path", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Sign in" }).click();
  await page.getByText("Continue as demo worker").click();
  await page.getByText(/WO-1026 ·/).click();
  const input = page.getByLabel("Field observation");
  await input.fill("hello");
  await input.press("Enter");
  await expect(page.locator(".next-step")).toContainText("samajh nahi aayi");
  await page.getByText("Note edit karein").click();
  await page.getByRole("textbox", { name: "Field note" }).fill("४५८०");
  await page.getByText("Save correction").click();
  await expect(page.locator(".next-step")).toContainText("Reading 4580");
  await page.screenshot({ path: "../.runtime/numeric-desktop.png" });
  await page.getByLabel("Speech language").selectOption("hi");
  await expect(page.locator(".next-step")).toContainText(
    "अब मीटर पर लिखी आईडी",
  );
});
