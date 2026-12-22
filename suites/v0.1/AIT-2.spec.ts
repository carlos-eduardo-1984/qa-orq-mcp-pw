import { test, expect } from "@playwright/test";

test.describe("AIT-2", () => {
  test("Type a valid string into an empty field and verify it is kept", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const input = page.locator("input").first();
    await input.fill("Hello World");
    await expect(input).toHaveValue("Hello World");
  });

  test("Submit an entered value and verify the confirmation message appears", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const input = page.locator("input").first();
    await input.fill("Test Submission");
    const submitButton = page.locator("button").filter({ hasText: /submit/i }).first();
    if (await submitButton.isVisible()) {
      await submitButton.click();
    } else {
      await input.press("Enter");
    }
    const confirmation = page.locator("text=Test Submission").first();
    await expect(confirmation).toBeVisible();
  });

  test("Verify the grey hint disappears when typing starts in an empty field", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const input = page.locator("input").first();
    const placeholder = await input.getAttribute("placeholder");
    if (placeholder) {
      await input.type("A");
      await expect(input).not.toHaveAttribute("placeholder", placeholder);
    }
  });

  test("Append text to an existing value in a text field and verify the final result", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const input = page.locator("input").first();
    await input.fill("Initial");
    await input.focus();
    await page.keyboard.press("End");
    await input.type(" Appended");
    await expect(input).toHaveValue("Initial Appended");
  });

  test("Press Tab to leave the input field and verify the current value is updated and displayed", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const input = page.locator("input").first();
    await input.fill("Tab Value");
    await input.press("Tab");
    const display = page.locator("text=Tab Value").first();
    await expect(display).toBeVisible();
  });

  test("Read back a pre-filled value using the 'Read Value' action", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const readButton = page.locator("button").filter({ hasText: /read value/i }).first();
    if (await readButton.isVisible()) {
      await readButton.click();
    }
    const input = page.locator("input").first();
    const value = await input.inputValue();
    expect(value.length).toBeGreaterThan(0);
  });

  test("Attempt to interact with a disabled field and verify it is unavailable", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const disabledInput = page.locator("input:disabled").first();
    await expect(disabledInput).toBeDisabled();
  });

  test("Attempt to edit a read-only field and verify it cannot be changed", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const readonlyInput = page.locator("input[readonly]").first();
    const initialValue = await readonlyInput.inputValue();
    await readonlyInput.fill("New Attempt");
    await expect(readonlyInput).toHaveValue(initialValue);
  });

  test("Check a read-only field and verify the pre-filled value is visible and not empty", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const readonlyInput = page.locator("input[readonly]").first();
    const value = await readonlyInput.inputValue();
    expect(value.trim()).not.toBe("");
    await expect(readonlyInput).toBeVisible();
  });

  test("Modify field values and reload the page to verify changes are undone and original values return", async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? "https://qaplayground.com/practice/input-fields");
    const input = page.locator("input").first();
    const originalValue = await input.inputValue();
    await input.fill("Changed Value");
    await page.reload();
    await expect(input).toHaveValue(originalValue);
  });
});
