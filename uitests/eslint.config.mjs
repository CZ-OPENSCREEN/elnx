import eslint from '@eslint/js'
import { defineConfig } from 'eslint/config'
import tseslint from 'typescript-eslint'

export default defineConfig({
  rules: {
    "@typescript-eslint/no-floating-promises": "error",
    "prefer-const": "warn",
    "@typescript-eslint/no-explicit-any": "off",
    "@typescript-eslint/no-unsafe-return": "off",
    "@typescript-eslint/no-deprecated": "error",
  },
  ignores: [  "playwright-report/**", "test-results/**", "eslint.config.mjs" ],
  languageOptions: {
    parserOptions: {
      projectService: true,
    },
  },
  extends: [eslint.configs.recommended, tseslint.configs.recommendedTypeChecked]
});
