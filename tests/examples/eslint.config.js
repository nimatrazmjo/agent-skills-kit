import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['out/**', 'eslint.config.js'] },
  ...tseslint.configs.strictTypeChecked,
  // same extra rules and readability limits as skill `typescript`
  {
    rules: {
      '@typescript-eslint/no-unsafe-type-assertion': 'error',
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
    },
  },
  { files: ['**/*.ts'], rules: { '@typescript-eslint/explicit-module-boundary-types': 'error' } },
  {
    rules: {
      complexity: ['error', 10],
      'max-depth': ['error', 3],
      'no-nested-ternary': 'error',
      '@typescript-eslint/max-params': ['error', { max: 4 }],
      'max-lines-per-function': ['error', { max: 60, skipBlankLines: true, skipComments: true }],
      'max-lines': ['error', { max: 300, skipBlankLines: true, skipComments: true }],
    },
  },
  { files: ['**/*.tsx'], rules: { 'max-lines-per-function': ['error', { max: 120, skipBlankLines: true, skipComments: true }] } },
  { files: ['src/react*.tsx', 'src/_common.tsx'], ...reactHooks.configs.flat['recommended-latest'] },
  {
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.json', './tsconfig.nest.json', './tsconfig.angular.json'],
        tsconfigRootDir: import.meta.dirname,
      },
    },
  },
);
