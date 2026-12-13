import { spawn, spawnSync } from 'node:child_process';

const commands = [
  'uv run uvicorn backend.main:app --reload --port 8000',
  'npm run dev -w dashboard',
];

const children = commands.map((command) => spawn(command, { stdio: 'inherit', shell: true }));

function stop() {
  for (const child of children) {
    if (child.pid) spawnSync(`taskkill /pid ${child.pid} /T /F`, { shell: true, stdio: 'ignore' });
  }
  process.exit(0);
}

process.on('SIGINT', stop);
process.on('SIGTERM', stop);
for (const child of children) child.on('exit', stop);
