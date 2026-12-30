import { expect, test, type Page } from "@playwright/test";
async function shot(page: Page, name: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBe(true);
  await page.screenshot({ path: "../docs/" + name + ".png", fullPage: true });
}
test("worker, evidence, recovery, export and review", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(r.url());
  });
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  for (const [width, height] of [
    [390, 844],
    [768, 1024],
    [1920, 1080],
    [1366, 768],
  ]) {
    await page.setViewportSize({ width, height });
    await shot(page, "landing-" + width);
  }
  await page.getByRole("link", { name: "Start inspection" }).click();
  await button("Continue as demo worker").click();
  await page.getByText("WO-1024 · Lotus Heights, Pune").click();
  await button("Use sample evidence").click();
  await button("Insert Hinglish note").click();
  await button("Send observation").click();
  await expect(button("4580 · note")).toBeVisible();
  await page.reload();
  await expect(button("4580 · note")).toBeVisible();
  const photo = page.getByLabel("Photo", { exact: true });
  await photo.setInputFiles("../sample_data/images/blur.png");
  await expect(page.getByText(/Photo is blurred/).first()).toBeVisible();
  await expect(button("Submit for review")).toBeDisabled();
  await button("Use sample evidence").click();
  await button("Conflicting display").click();
  await expect(button("Image · 4850")).toBeVisible();
  await shot(page, "conflict");
  await button("Note · 4580").click();
  await page
    .getByRole("textbox", { name: "Field note" })
    .fill("Meter WM1024 reading 4580 nahi, 4850 hai.");
  await button("Save correction").click();
  await expect(page.getByText("Consumption · 400 m³")).toBeVisible();
  await page
    .getByLabel("Document", { exact: true })
    .setInputFiles("../sample_data/documents/order.pdf");
  await expect(page.getByText("order.pdf", { exact: true })).toBeVisible();
  await button("Preview report").click();
  for (const name of ["PDF", "JSON"]) {
    const download = page.waitForEvent("download");
    await page.getByRole("dialog").getByText(name, { exact: true }).click();
    const d = await download;
    expect(await d.failure()).toBeNull();
    await d.saveAs("../.runtime/browser." + name.toLowerCase());
  }
  await button("Close").click();
  for (const [width, height] of [
    [390, 844],
    [768, 1024],
    [1920, 1080],
    [1366, 768],
  ]) {
    await page.setViewportSize({ width, height });
    await shot(page, "inspection-" + width);
  }
  await button("Submit for review").click();
  await expect(page.getByText("Submitted for expert review.")).toBeVisible();
  await button("Sign out").click();
  await page.getByText("Reviewer access").click();
  await button("Continue as demo reviewer").click();
  await page.getByText("WO-1024 · Lotus Heights, Pune").click();
  await page
    .getByLabel("Reviewer feedback")
    .fill("Compared the corrected note to the register.");
  await button("Comment").click();
  await expect(page.getByText(/Reviewer · Compared/)).toBeVisible();
  await page.getByLabel("Reviewer feedback").fill("Evidence reviewed.");
  await button("Mark reviewed").click();
  await expect(page.getByText("Documentation reviewed.")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByText("Analytics").click();
  await expect(page.getByText("Reviews completed")).toBeVisible();
  await page.getByText("Settings").click();
  await button("Toggle theme").first().click();
  await page.reload();
  await expect(page.locator("html")).toHaveClass("dark");
  expect(errors).toEqual([]);
});
test("record controls and safe failure", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Sign in").click();
  await page.getByText("Continue as demo worker").click();
  await page.getByText(/WO-1025 ·/).click();
  await page.getByText("Record voice").click();
  await page.getByText("Pause").click();
  await page.getByText("Resume").click();
  await page.waitForTimeout(1200);
  await page.getByText("Stop").click();
  await expect(
    page.getByText(/Transcription unavailable/).last(),
  ).toBeVisible();
  await page.getByRole("textbox", { name: "Transcript" }).fill("Reading 4712");
  await page.getByText("Confirm transcript").click();
  await expect(page.getByText("4712 · note")).toBeVisible();
});
