import { expect, Page, Locator } from '@playwright/test'
import { openQSelect, screenxLogin } from '../core/utils'

// unique template name so parallel tests never collide in the shared DB
export function tplName(title: string) {
  return `UITest ${title.slice(0, 40)} ${Date.now().toString(36)}`
}

export async function openAddDialog(page: Page) {
  await screenxLogin(page, { next: '/metadata/', check: true })
  // hide the left filter drawer, it overlaps the top navigation
  await page.getByRole('button', { name: 'Hide filters' }).click()
  await page.getByRole('button', { name: 'Add new', exact: true }).click()
  const form = page.locator('#template-edit-form')
  await expect(form).toBeVisible({ timeout: 10_000 })
  return form
}

export async function fillTemplateDetails(form: Locator, page: Page, name: string) {
  await form.getByLabel('Name').fill(name)
  // object type has a single choice (notebook record version) in the test DB
  await openQSelect(page, form, 'Object Type')
  await page.getByRole('option', { name: /record version/ }).click()
  await openQSelect(page, form, 'User groups')
  await page.getByRole('option', { name: 'Group1' }).click()
  // multi-select popups stay open after picking
  await page.keyboard.press('Escape')
}

export function row(form: Locator, i: number) {
  return form.locator('.metadata-field').nth(i)
}

export async function selectType(row: Locator, page: Page, type: string) {
  await openQSelect(page, row, 'Type')
  await page.getByRole('option', { name: type, exact: true }).click()
}

export async function addField(form: Locator) {
  await form.getByRole('button', { name: 'Add metadata field' }).click()
}

export async function saveAndVerify(page: Page, form: Locator, name: string) {
  await form.getByRole('button', { name: 'Save' }).click()
  await expect(form).toBeHidden()
  await expect(page.locator("tr", {hasText: name})).toBeVisible()
}

export async function openEditDialog(page: Page, name: string) {
  await page.locator('tr', { hasText: name }).getByRole('button', { name: 'Edit', exact: true }).click()
  const form = page.locator('#template-edit-form')
  await expect(form).toBeVisible({ timeout: 10_000 })
  return form
}
