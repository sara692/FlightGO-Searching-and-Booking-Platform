import { spawnSync } from 'node:child_process';

const steps = [
  'uv run ruff check .',
  'uv run ruff format --check .',
  'uv run pyright',
  'uv run pytest',
  'npm run lint -w dashboard',
  'npm run format:check -w dashboard',
  'npm run typecheck -w dashboard',
  'npm run test -w dashboard',
  'uv run pytest e2e -o addopts=""',
];

for (const step of steps) {
  console.log(`\n> ${step}`);
  const { status } = spawnSync(step, { stdio: 'inherit', shell: true });
  if (status !== 0) {
    console.error(`\nFAILED: ${step}`);
    process.exit(status ?? 1);
  }
}
console.log('\nAll checks passed.');
