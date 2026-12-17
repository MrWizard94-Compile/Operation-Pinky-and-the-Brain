// Compatibility entry point for existing scripts and imports.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { main } from '../../cmsp/trace/project.mjs';
export * from '../../cmsp/trace/project.mjs';

if (import.meta.url === pathToFileURL(resolve(process.argv[1] ?? '')).href) await main();
