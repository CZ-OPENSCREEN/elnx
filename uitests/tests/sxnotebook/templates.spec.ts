import { test, expect } from '@playwright/test'
import {
  tplName, openAddDialog, openEditDialog, fillTemplateDetails, row, selectType, addField, saveAndVerify,
} from './metadataHelpers'

test.describe('Metadata templates', () => {

  test('create template with select options and required field', async ({ page }, testInfo) => {
    const form = await openAddDialog(page)
    const name = tplName(testInfo.title)
    await fillTemplateDetails(form, page, name)

    // first field: select with custom options
    await row(form, 0).getByLabel('Key', { exact: true }).fill('Instrument')
    await selectType(row(form, 0), page, 'Select')

    const valueSelect = row(form, 0).locator('.val-input')
    await valueSelect.click()
    await page.getByRole('option', { name: 'Add new option' }).click()
    const newOption = row(form, 0).getByLabel('Enter new option')
    await newOption.fill('UV-Vis')
    await newOption.press('Enter')
    await newOption.fill('LC-MS')
    await newOption.press('Enter')
    // close the "add option" input, then pick an option as default value
    await row(form, 0).getByRole('button', { name: 'Cancel new option' }).click()
    await expect(row(form, 0).getByLabel('Enter new option')).toBeHidden()
    await valueSelect.click()
    await page.getByRole('option', { name: 'UV-Vis' }).click()
    await expect(valueSelect).toContainText('UV-Vis')

    // second field: required string field
    await addField(form)
    await row(form, 1).getByLabel('Key', { exact: true }).fill('Buffer')
    await row(form, 1).getByRole('button', { name: 'Value options' }).click()
    await page.locator('.q-menu:visible').getByText('Required').click()

    await saveAndVerify(page, form, name)
  })

  test('edit template: clone row, change type, remove row', async ({ page }, testInfo) => {
    // create a minimal template first
    const form = await openAddDialog(page)
    const name = tplName(testInfo.title)
    await fillTemplateDetails(form, page, name)
    await row(form, 0).getByLabel('Key', { exact: true }).fill('Field one')
    await saveAndVerify(page, form, name)

    // reopen and edit it; persisted rows start collapsed, expand the first one
    const editForm = await openEditDialog(page, name)
    await expect(editForm.locator('.metadata-field')).toHaveCount(1)
    await row(editForm, 0).getByRole('button').first().click()
    await expect(row(editForm, 0).getByLabel('Key', { exact: true })).toBeVisible()

    // clone the row -> two identical rows
    await row(editForm, 0).getByRole('button', { name: 'Clone row' }).click()
    await expect(editForm.locator('.metadata-field')).toHaveCount(2)
    await expect(row(editForm, 1).getByLabel('Key', { exact: true })).toHaveValue('Field one')

    // change cloned row: rename key, switch to Integer, add unit
    await row(editForm, 1).getByLabel('Key', { exact: true }).fill('Volume')
    await selectType(row(editForm, 1), page, 'Integer')
    await expect(row(editForm, 1).locator('.val-input input')).toHaveAttribute('type', 'number')
    await row(editForm, 1).getByRole('button', { name: 'Add unit' }).click()
    await row(editForm, 1).getByLabel('Unit', { exact: true }).fill('mL')

    // remove the first row
    await row(editForm, 0).getByRole('button', { name: 'Remove row' }).click()
    await expect(editForm.locator('.metadata-field')).toHaveCount(1)

    await saveAndVerify(page, editForm, name)

    // verify persistence
    const editForm2 = await openEditDialog(page, name)
    await expect(editForm2.locator('.metadata-field')).toHaveCount(1)
    await expect(row(editForm2, 0).getByLabel('Key', { exact: true })).toHaveValue('Volume')
    await expect(row(editForm2, 0).getByLabel('Unit', { exact: true })).toHaveValue('mL')
  })

  test('ontology key and value', async ({ page }, testInfo) => {
    // OLS service terms are remote; mock them so no internet is needed.
    // The ontology list itself (ols-ontology-search) is served from the seeded OntologyCache table.
    await page.route('**/ontology/ols-search*', route => route.fulfill({
      json: {
        results: [
          {
            iri: 'http://mock.local/EFO_0000001',
            label: 'mock assay term',
            ontology_name: 'efo',
            obo_id: 'EFO:1',
            short_form: 'EFO_1',
            synonym: [],
          },
        ],
      },
    }))

    const form = await openAddDialog(page)
    const name = tplName(testInfo.title)
    await fillTemplateDetails(form, page, name)

    async function pickOntologyInMenu() {
      await page.locator('.q-menu:visible').getByLabel('Select ontologies').fill('efo')
      await page.getByRole('option', { name: /Experimental Factor Ontology/ }).click()
      // close the autocomplete popup and the options menu behind it
      await page.keyboard.press('Escape')
      await page.keyboard.press('Escape')
    }

    // ontology key: enable via key options, pick ontology and a term
    await row(form, 0).getByRole('button', { name: 'Key options' }).click()
    await page.locator('.q-menu:visible').getByText('Use ontology').click()
    await pickOntologyInMenu()

    const keySelect = row(form, 0).locator('.key-field .ontology-select')
    await keySelect.getByRole('combobox', { name: /Key/ }).click()
    await page.keyboard.type('mock')
    await page.getByRole('option', { name: /mock assay term/ }).click()
    await expect(keySelect).toContainText('mock assay term')

    // ontology typed value: select ontology via value options, then a term
    await selectType(row(form, 0), page, 'Ontology')
    await row(form, 0).getByRole('button', { name: 'Value options' }).click()
    await pickOntologyInMenu()

    const valueSelect = row(form, 0).locator('.val-input .ontology-select')
    await valueSelect.getByRole('combobox', { name: /Value/ }).click()
    await page.keyboard.type('mock')
    await page.getByRole('option', { name: /mock assay term/ }).click()
    await expect(valueSelect).toContainText('mock assay term')

    await saveAndVerify(page, form, name)

    // key should render as the ontology term label on reopen
    const editForm = await openEditDialog(page, name)
    await expect(editForm.locator('.metadata-field .q-btn').first()).toContainText('mock assay term')
  })
})
