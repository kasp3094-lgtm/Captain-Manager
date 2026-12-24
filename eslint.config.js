// Lint rules. Besides the recommended sets: the rules and story (src/sim), the ship as people move
// through it (src/ship) and the crew's day (src/crew) stay free of rendering, React and browser
// globals, so they run headless in Node.
import js from '@eslint/js';
import prettier from 'eslint-config-prettier';
import reactHooks from 'eslint-plugin-react-hooks';
import { defineConfig, globalIgnores } from 'eslint/config';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default defineConfig([
  globalIgnores([
    'dist',
    'artifacts',
    'coverage',
    'playwright-report',
    'test-results',
    'public', // third-party code and built files
  ]),
  js.configs.recommended,
  tseslint.configs.recommended,
  reactHooks.configs.flat.recommended,
  {
    languageOptions: { globals: { ...globals.browser, ...globals.node } },
    rules: {
      '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
    },
  },
  {
    files: ['src/sim/**', 'src/ship/**', 'src/crew/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            {
              group: ['three', 'three/*', 'react', 'react-dom', 'react-dom/*'],
              message: 'This must run in Node: no rendering or interface code.',
            },
            {
              group: ['**/render/**', '**/play/**', '**/ui/**'],
              message: 'This must not depend on how the game is drawn or played.',
            },
          ],
        },
      ],
      'no-restricted-globals': [
        'error',
        'window',
        'document',
        'navigator',
        'localStorage',
        'requestAnimationFrame',
      ],
    },
  },
  prettier,
]);
