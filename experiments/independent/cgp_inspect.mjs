// Compatibility entry point for existing scripts and imports.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { main } from './cmsp_inspect.mjs';
export * from './cmsp_inspect.mjs';

if (import.meta.url === pathToFileURL(resolve(process.argv[1] ?? '')).href) await main();
