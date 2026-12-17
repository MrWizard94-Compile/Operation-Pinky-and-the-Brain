// Compatibility entry point for existing scripts and imports.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { main } from '../cmsp/host.mjs';
export * from '../cmsp/host.mjs';

if (import.meta.url === pathToFileURL(resolve(process.argv[1] ?? '')).href) await main();
