import { test, expect } from "@playwright/test";

test.describe("AIT-3", () => {
  const getApiUrl = () => {
    return process.env.API_URL ?? "https://jsonplaceholder.typicode.com";
  };

  test("TC-01: Send GET request to /comments and verify response status is 200 and Content-Type contains application/json", async ({ request }) => {
    const response = await request.get(`${getApiUrl()}/comments`);
    expect(response.status()).toBe(200);
    const contentType = response.headers()["content-type"] ?? "";
    expect(contentType).toContain("application/json");
  });

  test("TC-02: Send GET request to /comments and verify each comment object contains keys postId, id, name, email, and body", async ({ request }) => {
    const response = await request.get(`${getApiUrl()}/comments`);
    expect(response.status()).toBe(200);
    const comments = await response.json();
    expect(Array.isArray(comments)).toBe(true);
    for (const comment of comments) {
      expect(comment).toHaveProperty("postId");
      expect(comment).toHaveProperty("id");
      expect(comment).toHaveProperty("name");
      expect(comment).toHaveProperty("email");
      expect(comment).toHaveProperty("body");
    }
  });

  test("TC-03: Send GET request to /comments, confirm the list is not empty, and verify that \"Nikita@garfield.biz\" is present in the email fields", async ({ request }) => {
    const response = await request.get(`${getApiUrl()}/comments`);
    expect(response.status()).toBe(200);
    const comments = await response.json();
    expect(comments.length).toBeGreaterThan(0);
    const emails = comments.map((c: any) => c.email);
    expect(emails).toContain("Nikita@garfield.biz");
  });

  test("TC-04: Send GET request to /comments and verify the total count of returned comments is exactly 500", async ({ request }) => {
    const response = await request.get(`${getApiUrl()}/comments`);
    expect(response.status()).toBe(200);
    const comments = await response.json();
    expect(comments.length).toBe(500);
  });

  test("TC-05: Send GET request to /comments, confirm the list is not empty, and verify that \"naoexiste@teste.com\" is absent from the email fields", async ({ request }) => {
    const response = await request.get(`${getApiUrl()}/comments`);
    expect(response.status()).toBe(200);
    const comments = await response.json();
    expect(comments.length).toBeGreaterThan(0);
    const emails = comments.map((c: any) => c.email);
    expect(emails).not.toContain("naoexiste@teste.com");
  });

  test("TC-06: Send GET request to /comments, confirm the list is not empty, and verify that lowercase \"nikita@garfield.biz\" is absent due to case-sensitive matching", async ({ request }) => {
    const response = await request.get(`${getApiUrl()}/comments`);
    expect(response.status()).toBe(200);
    const comments = await response.json();
    expect(comments.length).toBeGreaterThan(0);
    const emails = comments.map((c: any) => c.email);
    expect(emails).not.toContain("nikita@garfield.biz");
  });
});
