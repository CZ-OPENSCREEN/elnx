import { expect, Locator, Page } from "@playwright/test";

export async function ensureLoggedIn(page: Page, username: string) {
  await expect(page).toHaveURL(url => !url.pathname.startsWith("/login"), { timeout: 10_000 })

  const accountInfo = 'button[aria-label="Account info"]'

  // try to reopen menu - we can try it earlier than JS loads
  await expect(async () => {
    await page.click(accountInfo)
    await expect(page.getByTitle("Your username")).toContainText(`[${username}]`, { timeout: 500 })
    await page.click(accountInfo) // close
  }).toPass({ timeout: 20_000 })
}

export async function screenxLogin(
  page: Page,
  { next = "/", username = "uitest", password = "sx-uitest", check = false } = {})
{
  await page.goto(`/login?next=${encodeURIComponent(next)}`)

  await page.fill('input[name="username"]', username)
  await page.fill('input[name="password"]', password)
  await page.click('button[type="submit"]')

  if (check) {
    await ensureLoggedIn(page, username)
  }
}


// Quasar QSelect puts the combobox role on a tiny invisible [readonly] focus-target
// input that is overlaid by the field content; click the field box instead.
// (the `has:` locator must be rooted at page level, a scoped one never matches)
export async function openQSelect(page: Page, scope: Locator, name: string | RegExp) {
  await scope.locator('.q-field', { has: page.getByRole('combobox', { name, exact: true }) }).click()
}


// create a throwaway project via the same form endpoint the UI posts to;
// a fresh project per test attempt keeps retries independent of leftovers (drafts)
export async function createProject(page: Page, name: string): Promise<number> {
  const csrf = (await page.context().cookies()).find(c => c.name === "csrftoken")?.value
  const response = await page.request.post("/projects/add", {
    // type/status/financing_model pk 1 come from the base fixtures (same as "Project 1");
    // the *-set entries are the management form of the inline formsets the view validates too
    form: {
      name, description: "", access: "internal", user_groups: "1",
      type: "1", status: "1", financing_model: "1",
      // user "1" (uitest) as supervisor — without a role the user isn't a notebook contributor
      "projectrole_set-TOTAL_FORMS": "1", "projectrole_set-INITIAL_FORMS": "0", "projectrole_set-MAX_NUM_FORMS": "1000",
      "projectrole_set-0-id": "", "projectrole_set-0-project": "", "projectrole_set-0-role": "supervisor", "projectrole_set-0-user": "1",
      "externalid_set-TOTAL_FORMS": "1", "externalid_set-INITIAL_FORMS": "0", "externalid_set-MAX_NUM_FORMS": "1000",
    },
    headers: csrf ? { "X-CSRFToken": csrf } : {},
  })
  const body = await response.json() as { status?: boolean; object?: { id: number } }
  expect(body.status, `create project: ${JSON.stringify(body)}`).toBe(true)
  return body.object!.id
}
