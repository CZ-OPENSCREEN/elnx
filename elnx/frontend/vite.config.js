import { defineConfig } from 'vite';
import ViteYaml from '@modyfi/vite-plugin-yaml';
import * as path from 'path'
import vue from '@vitejs/plugin-vue';
import { quasar } from '@quasar/vite-plugin';
import { nodePolyfills } from 'vite-plugin-node-polyfills';

// https://vite.dev/config/
const projectRootDir = path.resolve(import.meta.dirname);

export default defineConfig({
    root: path.resolve('.'),
    base: "/static/",
    clearScreen: false,
    build: {
        outDir: path.resolve("../../assets"),
        manifest: "manifest.json",
        // Generate license file which will be included in the Docker image
        license: { fileName: 'THIRD_PARTY.json' },
        emptyOutDir: true,
        target: 'baseline-widely-available',
        rolldownOptions: {
            input: {
                main: path.resolve('app.js'),
            },
            output: {
              // temporary workaround for TinyMCE until rolldown 1.2.13 is released
              strictExecutionOrder: true,
            },
        }
    },
    resolve: {
        preserveSymlinks: true,
        alias: [
              // we need to manually follow the symlinks for local packages
            {
                find: /@screenx\/([a-z]+)/, replacement: `${path.resolve(projectRootDir, "packages", "$1")}`
            },
        ],
    },
    plugins: [
        vue(),
        quasar(),
        ViteYaml(),
        nodePolyfills(),
    ],
})
