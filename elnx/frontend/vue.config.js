const { defineConfig } = require('@vue/cli-service')
const webpack = require('webpack');

const BundleTracker = require("webpack-bundle-tracker");
const pages = {
    app: {
        entry: "./app",
        chunks: ["chunk-vendors"],
    },
};
module.exports = defineConfig({
    pages,
    productionSourceMap: false,
    publicPath: process.env.NODE_ENV === 'production'
        ? '/static/vue'
        : process.env.NODE_PUBLIC_PATH || 'http://127.0.0.1:8080/',

    outputDir: '../static/vue/',

    configureWebpack: {
        plugins: [
            new webpack.ProvidePlugin({
                $: 'jquery',
                jQuery: 'jquery',
            }),
            new webpack.ProvidePlugin({
                Konva: 'konva',
            }),
            new webpack.ProvidePlugin({
                SmilesDrawer: 'smiles-drawer',
            }),
        ],
        devServer: {
            client: {
                overlay: false,
                // runtimeErrors(err){
                //     console.log(err)
                //     return true;
                // }
                // webSocketURL: "auto://10.0.2.2:8080",
            }
        },
    },

    chainWebpack: config => {

        config.optimization.splitChunks({
            chunks: "all",
            cacheGroups: {
                vendor: {
                    test: /[\\/]node_modules[\\/]/,
                    name: "chunk-vendors",
                    chunks: "all",
                    priority: -10,
                },
            },
        });

        config.module.rule("yaml").test(/\.ya?ml$/).use("js-yaml-loader").loader("js-yaml-loader");
        // config.module.rule("css").test(/\.css$/).use("style-loader");  // .loader("js-yaml-loader");

        for(const page of Object.keys(pages)){
            config.plugins.delete(`html-${page}`);
            config.plugins.delete(`preload-${page}`);
            config.plugins.delete(`prefetch-${page}`);
        }

        config.plugin('BundleTracker').use(
            BundleTracker, [{filename: './../webpack-stats.json'}]
        );

        // Uncomment below to analyze bundle sizes
        // config.plugin("BundleAnalyzerPlugin").use(BundleAnalyzerPlugin);
        
        config.resolve.alias.set('__STATIC__', 'static');

        config.devServer.host('127.0.0.1').port(8080).https(false).headers({"Access-Control-Allow-Origin": ["*"]})

    },

    transpileDependencies: [
        'quasar', '@maddogcz'
    ],

    pluginOptions: {
        quasar: {
            importStrategy: 'kebab',
            rtlSupport: false
        }
    }
});
