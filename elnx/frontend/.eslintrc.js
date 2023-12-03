module.exports = {
    "root": true,
    "env": {
      "node": true
    },
    "extends": [
      "plugin:vue/vue3-essential",
      "eslint:recommended"
    ],
    "parserOptions": {
      "parser": "babel-eslint"
    },
    "rules": {
      "no-unused-vars": 1,
      "no-unreachable": 1,
      "vue/no-unused-components": 1,
      "no-useless-catch": 1,
      "vue/multi-word-component-names": 1,
    }
}