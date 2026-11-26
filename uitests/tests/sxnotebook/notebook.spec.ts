import { test, expect, Page, Locator } from '@playwright/test'
import { screenxLogin, createProject } from '../core/utils'

// fresh project per test attempt, so retries never meet leftovers (draft records)
async function setupRecordWithTemplate(page: Page) {
  await screenxLogin(page, { check: true })
  const projectId = await createProject(page, `UITest NB ${Date.now().toString(36)}`)
  await page.goto(`/notebook/${projectId}`)
  await page.getByRole('button', { name: 'Add record', exact: true }).click()
  const recordForm = page.locator('.q-dialog:visible').filter({ hasText: 'New record' })
  await recordForm.getByLabel('Label').fill('UITest record')
  await recordForm.getByRole('button', { name: 'Edit metadata' }).click()
  const metaDialog = page.locator('.q-dialog:visible').filter({ hasText: 'General metadata' })
  await metaDialog.getByRole('button', { name: 'Use template' }).click()
  // "UITest Basic types" with one field per basic data type is seeded by init_test_db
  const pickDialog = page.locator('.q-dialog:visible').filter({ hasText: 'Select metadata template' })
  await pickDialog.locator('.q-item', { hasText: 'UITest Basic types' })
    .getByRole('button', { name: 'Use template' }).click()
  const templateBlock = metaDialog.locator('.sx-object-section', { hasText: 'UITest Basic types' })
  return { recordForm, metaDialog, templateBlock }
}

// fixture template rows: 0 String*, 1 Integer* (1-10), 2 Float, 3 Select*, 4 Date
const tplRow = (templateBlock: Locator, i: number) => templateBlock.locator('.metadata-field').nth(i)
const valInput = (row: Locator) => row.locator('.val-input input')

// template rows start collapsed
// TODO: do we even want it to be collapsed at start? Oo
async function expandTplRows(templateBlock: Locator) {
  for (let i = 0; i < 5; i++) {
    await tplRow(templateBlock, i).locator('.q-btn').first().click()
  }
}

async function fillRequiredFields(page: Page, tplBlock: Locator) {
  await valInput(tplRow(tplBlock, 0)).fill('Tris')
  await valInput(tplRow(tplBlock, 1)).fill('3')
  await tplRow(tplBlock, 3).locator('.val-input').click()
  await page.getByRole('option', { name: 'UV-Vis' }).click()
}

// the auto-created general block row is editable but must not stay empty
async function fillGeneralRow(metaDialog: Locator) {
  const general = metaDialog.locator('.sx-object-section', { hasText: 'General metadata' })
  await general.getByLabel('Key', { exact: true }).fill('Note')
  await valInput(general.locator('.metadata-field').first()).fill('uitest')
}

test.describe('Metadata in notebook records', () => {

  test('apply a template to a record, values persist after save', async ({ page }) => {
    const { recordForm, metaDialog, templateBlock } = await setupRecordWithTemplate(page)

    await fillGeneralRow(metaDialog)
    await expandTplRows(templateBlock)
    await fillRequiredFields(page, templateBlock)
    await valInput(tplRow(templateBlock, 2)).fill('1.5')

    await metaDialog.getByRole('button', { name: 'Save', exact: true }).click()
    await expect(metaDialog).toBeHidden()
    await expect(recordForm.locator('.rec-meta')).toContainText('Tris')

    await recordForm.getByRole('button', { name: 'Save', exact: true }).click()
    const entry = page.locator('.notebook-entry-right', { hasText: 'UITest record' })
    await expect(entry).toBeVisible()

    async function verifyMetadata() {
      await entry.getByRole('button', { name: 'View metadata' }).click()
      const menu = page.locator('.q-menu:visible .q-card')
      await expect(menu.locator('.sx-label', { hasText: 'Buffer' })).toBeVisible()
      await expect(menu.locator('.sx-value', { hasText: 'Tris' })).toBeVisible()
      await expect(menu.locator('.sx-value', { hasText: 'UV-Vis' })).toBeVisible()
      await page.keyboard.press('Escape')
    }
    await verifyMetadata()

    await page.reload()
    await verifyMetadata()
  })

  test('validation of basic data types', async ({ page }) => {
    const { metaDialog, templateBlock } = await setupRecordWithTemplate(page)
    const saveMeta = metaDialog.getByRole('button', { name: 'Save', exact: true })

    // expand upfront so the error-marked inputs stay visible
    await expandTplRows(templateBlock)

    // required fields left empty
    await saveMeta.click()
    await expect(metaDialog.getByText('This field is required').first()).toBeVisible()

    // integer field rejects fractions and out-of-range values
    const replicates = valInput(tplRow(templateBlock, 1))
    await replicates.fill('2.5')
    await saveMeta.click()
    await expect(metaDialog.getByText('Invalid integer')).toBeVisible()
    await replicates.fill('11')
    await saveMeta.click()
    await expect(metaDialog.getByText('Value not in range')).toBeVisible()

    await fillGeneralRow(metaDialog)
    await fillRequiredFields(page, templateBlock)
    await saveMeta.click()
    await expect(metaDialog).toBeHidden()
  })
})
