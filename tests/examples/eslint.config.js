import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['out/**', 'eslint.config.js'] },
  ...tseslint.configs.strictTypeChecked,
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
