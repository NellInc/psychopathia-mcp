import { build } from 'esbuild';
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const root = path.dirname(fileURLToPath(import.meta.url));
const bundle = await build({ entryPoints: [path.join(root, 'app.js')], bundle: true, write: false, minify: true, legalComments: 'inline', format: 'iife', target: ['es2022'], platform: 'browser' });
const css = await readFile(path.join(root, 'style.css'), 'utf8');
const template = await readFile(path.join(root, 'index.html'), 'utf8');
const icon = await readFile(path.join(root, 'mark.svg'), 'utf8');
const licenceNames = (await readdir(path.join(root, 'licenses'))).sort();
const licences = (await Promise.all(licenceNames.map(async name => name + '\n' + await readFile(path.join(root, 'licenses', name), 'utf8')))).join('\n\n');
// Replacement callbacks preserve literal $&, $` and $' sequences in SDK code.
// A string replacement interprets them and silently corrupts the HTML/JS.
const html = template.replace('/* INLINE_CSS */', () => css).replace('/* INLINE_SCRIPT */', () => bundle.outputFiles[0].text.replace(/<\/script/gi, '<\\/script')).replace('<!-- INLINE_MARK -->', () => icon.replace('<svg ', '<svg aria-hidden="true" focusable="false" ')).replace('</body>', () => '<script type="text/plain" id="third-party-licenses">' + licences.replace(/<\/script/gi, '<\\/script') + '</script></body>');
const destination = path.join(root, '../psychopathia_mcp/ui/review.html');
if (process.argv.includes('--check')) {
  if (await readFile(destination, 'utf8') !== html) throw new Error('Generated review.html is stale. Run npm run build in research/mcp/server/ui.');
  console.log('Review HTML matches deterministic source build.');
} else {
  await mkdir(path.dirname(destination), { recursive: true });
  await writeFile(destination, html);
  console.log('Built self-contained review.html.');
}
