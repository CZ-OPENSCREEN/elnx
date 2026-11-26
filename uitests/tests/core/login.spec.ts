import { test, expect, Page } from '@playwright/test'
import { findMail } from './loadMail'
import { totp } from './totp'
import { ensureLoggedIn, screenxLogin } from './utils'

test.describe('Authentication', () => {
  test('login with username + password', async ({ page }) => {
    await page.goto('/notebooks')
    await expect(page).toHaveURL(/login\?next=\/notebooks/)

    await page.fill('input[name="username"]', 'uitest')
    await page.fill('input[name="password"]', 'sx-uitest')
    await page.click('button[type="submit"]')

    await expect(page).toHaveURL(/notebooks/)
    await ensureLoggedIn(page, 'uitest')
  })

  test('login with email + password', async ({ page }) => {
    await page.goto('/notebooks')
    await expect(page).toHaveURL(/login\?next=\/notebooks/)

    await page.fill('input[name="username"]', 'uitest@example.com')
    await page.fill('input[name="password"]', 'sx-uitest')
    await page.click('button[type="submit"]')

    await expect(page).toHaveURL(/notebooks/)
    await ensureLoggedIn(page, 'uitest')
  })

  test('login helper', async ({ page }) => {
    await screenxLogin(page, {next: "/projects", check: true})
    await expect(page).toHaveURL(/projects/)
  })
  test('login with wrong password', async ({ page }) => {
    await screenxLogin(page, {password: "wrongpassword"})

    await expect(page.locator('.q-field div[role=alert]')).toBeVisible()
    await expect(page).toHaveURL(/login/)
  })
})

async function getMailCode(address: string) {
  const mail = await findMail(address, m => /one[- ]time password.*(\d{3}-\d{3})/.exec(m.message)?.[1])
  return mail?.result?.replace('-', '')
}

test.describe('Authentication 2FA Mail', () => {
  test.describe.configure({ mode: 'serial' })
  const address = "uitest-2FA-mail@example.com"
  const username = 'uitest-2FA-mail'

  test('login successfully', async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.getByText("Enter one-time password from email")).toBeVisible()

    const code = await getMailCode(address)

    await page.getByLabel("One time password").fill(code!)
    await page.click('button[type="submit"]')

    await expect(page).toHaveURL(/notebooks/)
    await ensureLoggedIn(page, username)
  })

  test('login fail 2FA', async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.getByText("Enter one-time password from email")).toBeVisible()

    await page.getByLabel("One time password").fill('000000')
    await page.click('button[type="submit"]')

    await expect(page.locator('.q-field div[role=alert]')).toContainText("One-time password is not correct")

    await expect(page).toHaveURL(/login/)
  })
})

test.describe('Authentication 2FA TOTP', () => {
  test.describe.configure({ mode: 'serial' })
  // const address = "uitest-2FA-totp@example.com"
  const username = 'uitest-2FA-totp'
  const key = '6FO32RHU6EKTH2DGTRGJQ6FBVVSB7ORT'

  test('login successfully', async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.getByText("Enter one-time password from your authenticator")).toBeVisible()

    const otp = await totp(key)

    await page.getByLabel("One time password").fill(otp)
    //await page.click('button[type="submit"]')

    await expect(page).toHaveURL(/notebooks/)
    await ensureLoggedIn(page, username)
  })

  test('login fail 2FA', async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.getByText("Enter one-time password from your authenticator")).toBeVisible()

    await page.getByLabel("One time password").fill('000000')
    await page.click('button[type="submit"]')

    await expect(page.locator('.q-field div[role=alert]')).toContainText("One-time password is not correct")

    await expect(page).toHaveURL(/login/)
  })
})

async function getMailUnlockCode(address: string) {
  const mail = await findMail(address, m => /Please enter the following code to unlock your account: ([-\w]+)/.exec(m.message)?.[1])
  return mail?.result?.replace('-', '')
}

async function lock2FA(page: Page) {
  await page.getByLabel("One time password").fill('000000')
  await expect(
    page.locator('.q-field div[role=alert]').filter({hasText: "One-time password is not correct"})
      .or(page.getByRole("alert").filter({hasText: "too many times"}).first())
  ).toBeVisible()

  for (let i = 0; i < 24; i++) {
    const waiter = page.waitForResponse("/login", {timeout: 5000})
    await page.click('button[type="submit"]')
    await waiter

    if ((await page.getByLabel("One time password").inputValue()).includes("-____-")) {
      break
    }
  }
  await expect(page.locator(".q-notification[role=alert]")).toContainText("You have entered an invalid one-time password too many times")
  await page.getByLabel("One time password").clear()
  await expect(page.getByLabel("One time password")).toHaveValue(/-____-/)
}

test.describe('Authentication 2FA rate limit Mail', () => {
  test.describe.configure({ mode: 'serial', retries: 3 })
  const address = "uitest-2FA-mail2@example.com"
  const username = 'uitest-2FA-mail2'

  test('login lockout 2FA', async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.getByText("Enter one-time password from email")).toBeVisible()

    await lock2FA(page)

    await page.getByLabel("One time password").clear()
    await page.getByLabel("One time password").fill("00000000000000000000000000000000000")
    // await page.click('button[type="submit"]')

    await expect(page.locator('.q-field div[role=alert]')).toContainText("One-time password is not correct")
    await expect(page).toHaveURL(/login/)
  })

  test("login unlock 2FA", async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.locator(".q-notification[role=alert]")).toContainText("You have entered an invalid one-time password too many times")

    await page.waitForTimeout(100)

    const unlockCode = await getMailUnlockCode(address)
    await page.getByLabel("One time password").fill(unlockCode!)
    // await page.click('button[type="submit"]')

    await page.waitForTimeout(1000)

    // email 2FA should log in immediately without asking for normal OTP verification
    await ensureLoggedIn(page, username)
  })
})

test.describe('Authentication 2FA rate limit TOTP', () => {
  test.describe.configure({ mode: 'serial', retries: 3 })
  const address = "uitest-2FA-totp2@example.com"
  const username = 'uitest-2FA-totp2'
  const key = '6FO32RHU6EKTH2DGTRGJQ6FBVVSB7ORT'

  test('login lockout 2FA', async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(
      page.getByText("Enter one-time password from your authenticator")
          .or(page.getByText("You have entered an invalid one-time password too many times"))
    ).toBeVisible()

    await lock2FA(page)

    await page.getByLabel("One time password").clear()
    await page.getByLabel("One time password").fill("00000000000000000000000000000000000")
    //await page.click('button[type="submit"]')

    await expect(page.locator('.q-field div[role=alert]')).toContainText("One-time password is not correct")
    await expect(page).toHaveURL(/login/)
  })

  test("login unlock 2FA", async ({ page }) => {
    await screenxLogin(page, {next: "/notebooks", username})
    await expect(page.getByRole("alert").filter({hasText: "You have entered an invalid one-time password too many time"})).toBeVisible()
    await page.waitForTimeout(100)

    const unlockCode = await getMailUnlockCode(address)
    await page.getByLabel("One time password").fill(unlockCode!)

    await expect(page.locator(".q-notification.bg-positive[role=alert]")).toContainText("You have successfully unlocked your account. Now please enter the one-time password from your authenticator app.")
    await expect(page.getByText("Enter one-time password from your authenticator")).toBeVisible()
    await page.waitForTimeout(100)
    // TOTP 2FA should ask for one more TOTP code after email-based unlock
    await expect(page.getByLabel("One time password")).toHaveValue("___ ___")
    await page.getByLabel("One time password").clear()
    await page.getByLabel("One time password").fill(await totp(key))

    await expect.poll(() => page.url()).toContain("/notebooks/")
    // await page.click('button[type="submit"]')
    await ensureLoggedIn(page, username)
    await expect(page).toHaveURL(/notebooks/)
  })
})
